"""执行归属的超时、暂停与失主监控；不持有数据库能力。"""
from core.runtime.owner_identity import _LOSS_DIAGNOSTIC_CODES


class OwnerMonitor:
    def _lose(self, code: str) -> None:
        with self._mutex:
            if not self._mark_lost_locked(code):
                return
        self._notify_lost(code)

    def _mark_lost_locked(self, code: str) -> bool:
        if self._state in ('held', 'paused'):
            self._state = 'lost'
            self._error_code = code
            self._stop.set()
            return True
        return False

    def _probe_timing_locked(self, now: float) -> tuple[int, int, str]:
        schedule_lag = self._probe_schedule_lag
        if self._probe_due is not None:
            schedule_lag = max(0, now - self._probe_due)
        elapsed = self._probe_db_elapsed
        if self._probe_db_started is not None:
            elapsed = now - self._probe_db_started
        return (int(schedule_lag * 1000),
                int(max(0, elapsed) * 1000) if elapsed is not None else -1,
                'true' if self._probe_db_started is not None else 'false')

    def _notify_lost(self, code: str, *, verified_age: float | None = None,
                     last_idle_veto: str = 'none',
                     probe_timing: tuple[int, int, str] | None = None) -> None:
        # Publish the closed state before notifying the shared admission gate.
        try:
            self._on_lost()
        except Exception:
            with self._mutex:
                self._callback_failed = True
        # 先关闭接单，再在状态锁外记录固定原因；日志故障不影响已有收口。
        safe_code = code if code in _LOSS_DIAGNOSTIC_CODES else 'owner_lost'
        if probe_timing is None:
            with self._mutex:
                probe_timing = self._probe_timing_locked(self._clock.monotonic())
        try:
            if verified_age is not None:
                self._logger.warning(
                    "执行归属已丢失：code=%s retry=deadline last_idle_veto=%s verified_age_ms=%d "
                    "probe_schedule_lag_ms=%d probe_db_ms=%d probe_db_inflight=%s",
                    safe_code, last_idle_veto, int(verified_age * 1000), *probe_timing)
            else:
                self._logger.warning(
                    "执行归属已丢失：code=%s probe_schedule_lag_ms=%d probe_db_ms=%d probe_db_inflight=%s",
                    safe_code, *probe_timing)
        except Exception:
            pass

    def _expire(self) -> None:
        lost = False
        paused = False
        reason = 'owner_probe_timeout'
        with self._mutex:
            if not self._same_process() or self._state not in ('held', 'paused'):
                return
            now = self._clock.monotonic()
            age = now - self._last_verified_mono
            if self._state == 'held' and age >= self._timeout:
                if self._on_pause is None or age >= 2 * self._timeout:
                    lost = self._mark_lost_locked('owner_probe_timeout')
                else:
                    self._state = 'paused'
                    self._error_code = 'owner_probe_paused'
                    try:
                        self._on_pause()
                    except Exception:
                        self._callback_failed = True
                        reason = 'owner_probe_callback_failed'
                        lost = self._mark_lost_locked(reason)
                    else:
                        paused = True
            elif self._state == 'paused' and age >= 2 * self._timeout:
                lost = self._mark_lost_locked('owner_probe_timeout')
            last_idle_veto = self._last_idle_veto
            if lost or paused:
                probe_timing = self._probe_timing_locked(now)
        if lost:
            self._notify_lost(reason, verified_age=age if reason == 'owner_probe_timeout' else None,
                              last_idle_veto=last_idle_veto, probe_timing=probe_timing)
        elif paused:
            try:
                self._logger.warning(
                    "执行归属验证超时，已暂停接单：code=owner_probe_paused verified_age_ms=%d "
                    "probe_schedule_lag_ms=%d probe_db_ms=%d probe_db_inflight=%s",
                    int(age * 1000), *probe_timing)
            except Exception:
                pass

    def _watchdog(self) -> None:
        while not self._stop.wait(min(self._interval, self._timeout / 4)):
            self._expire()

    def _idle_for_retry(self, phase: str) -> bool:
        try:
            idle = self._can_resume() is True
        except Exception:
            with self._mutex:
                self._callback_failed = True
            self._lose('owner_probe_callback_failed')
            return False
        if not idle:
            with self._mutex:
                if self._state == 'paused':
                    self._last_idle_veto = phase
        return idle

    def _monitor(self) -> None:
        while True:
            with self._mutex:
                due = self._probe_due = self._clock.monotonic() + self._interval
            if self._stop.wait(self._interval):
                return
            try:
                with self._mutex:
                    self._probe_schedule_lag = max(0, self._clock.monotonic() - due)
                    self._probe_due = None
                self._expire()
                with self._mutex:
                    state = self._state
                if state not in ('held', 'paused'):
                    return
                if not self._session_lock.session_valid():
                    self._lose('owner_connection_lost')
                    return
                if state == 'paused':
                    if not self._idle_for_retry('before_probe'):
                        continue
                    self._expire()
                    if self._stop.is_set():
                        return
                # A successful SELECT 1 alone does not prove this session still owns
                # the lock. Two-int advisory locks have objsubid=2 in pg_locks.
                with self._mutex:
                    started = self._probe_db_started = self._clock.monotonic()
                try:
                    reason = self._session_lock.verify()
                finally:
                    finished = self._clock.monotonic()
                    with self._mutex:
                        self._probe_db_elapsed = finished - started
                        self._probe_db_started = None
                if reason:
                    self._lose(reason)
                    return
                verified_mono, verified_at = self._clock.monotonic(), self._clock.time()
                # A late success must not erase an expired verification budget,
                # even if OS scheduling delayed the independent watchdog.
                self._expire()
                if self._stop.is_set():
                    return
                if state == 'paused' and not self._idle_for_retry('after_probe'):
                    # Work may settle in time, but a later attempt needs a new proof.
                    continue
                loss_reason = ''
                verified_age = None
                with self._mutex:
                    # A probe sent before the pause cannot clear it.
                    if self._state != state:
                        continue
                    deadline = self._last_verified_mono + (
                        2 * self._timeout if state == 'paused' else self._timeout)
                    if self._clock.monotonic() >= deadline:
                        continue
                    if state == 'paused':
                        try:
                            self._on_resume()
                        except Exception:
                            self._callback_failed = True
                            loss_reason = 'owner_probe_callback_failed'
                        else:
                            now = self._clock.monotonic()
                            if now >= min(deadline, verified_mono + self._timeout):
                                loss_reason = 'owner_probe_timeout'
                                verified_age = now - self._last_verified_mono
                            else:
                                self._state = 'held'
                                self._error_code = ''
                                self._last_idle_veto = 'none'
                    last_idle_veto = self._last_idle_veto
                    if loss_reason:
                        self._mark_lost_locked(loss_reason)
                    else:
                        self._last_verified_at = verified_at
                        self._last_verified_mono = verified_mono
                if loss_reason:
                    self._notify_lost(loss_reason, verified_age=verified_age,
                                      last_idle_veto=last_idle_veto)
                    return
                if state == 'paused':
                    try:
                        self._logger.info("执行归属复查成功，已恢复接单：code=owner_probe_resumed")
                    except Exception:
                        pass
            except Exception:
                self._lose('owner_connection_lost')
                return
