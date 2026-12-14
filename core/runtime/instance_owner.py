"""执行实例归属生命周期，数据库会话锁由存储层独占。"""
from __future__ import annotations

from dataclasses import asdict
import logging
import os
from pathlib import Path
import threading
import time
from typing import Callable

from core.storage.instance_lock import InstanceLock, InstanceLockError
from core.runtime.owner_monitor import OwnerMonitor
from core.runtime.owner_identity import (
    OwnerError, OwnerIdentity, LockIdentity, OwnerStatus, FileLease,
    PosixFileLease, current_identity, lock_identity, _NAMESPACE,
)

logger = logging.getLogger(__name__)


class ExecutionOwner(OwnerMonitor):
    """Lifecycle ownership only; the runtime separately controls admission.

    on_pause and on_resume may only update local state or wake a reporter. can_resume
    checks whether work is idle without holding the owner state lock. on_lost
    closes admission permanently. An idle veto keeps admission paused within the
    original verification deadline. A paused session never reacquires its locks.
    close() belongs after execution components have stopped. False means the
    runtime must retain its fence and exit rather than report a clean stop.
    """
    def __init__(self, *, mode: str, instance_id: str, schema: str, stable_dir: Path,
                 connect_dedicated: Callable[[], object] | None = None, on_lost: Callable[[], None],
                 file_lock_factory: Callable[[Path], FileLease] = PosixFileLease,
                 identity_provider: Callable[[], OwnerIdentity] = current_identity,
                 monitor_interval: float = 1.0, probe_timeout: float = 5.0,
                 on_pause: Callable[[], None] | None = None,
                 can_resume: Callable[[], bool] | None = None,
                 on_resume: Callable[[], None] | None = None):
        if mode not in {'web', 'worker', 'combined'}:
            raise ValueError('invalid runtime mode')
        if not Path(stable_dir).is_absolute():
            raise ValueError('runtime instance directory must be absolute and stable')
        if not (0 < monitor_interval < probe_timeout):
            raise ValueError('owner probe timeout must exceed its positive interval')
        pause_callbacks = (on_pause, can_resume, on_resume)
        if any(callback is not None for callback in pause_callbacks) and not all(
                callable(callback) for callback in pause_callbacks):
            raise ValueError('owner pause requires all callbacks')
        self.mode = mode
        self.instance_id = instance_id
        self.schema = schema
        self.lock = lock_identity(schema, instance_id)
        self._path = Path(stable_dir).resolve() / 'execution-owner' / self.lock.filename
        self._session_lock = InstanceLock(self.lock.advisory_key, connector=connect_dedicated)
        self._logger = logger
        self._on_lost = on_lost
        self._on_pause = on_pause
        self._can_resume = can_resume
        self._on_resume = on_resume
        self._file_factory = file_lock_factory
        self._identity_provider = identity_provider
        self._interval = float(monitor_interval)
        self._timeout = float(probe_timeout)
        self._mutex = threading.RLock()
        self._lifecycle = threading.RLock()
        self._stop = threading.Event()
        self._state = 'new'
        self._identity: OwnerIdentity | None = None
        self._file: FileLease | None = None
        self._threads: list[threading.Thread] = []
        self._acquired_at: float | None = None
        self._last_verified_at: float | None = None
        self._last_verified_mono = 0.0
        self._last_idle_veto = 'none'
        self._probe_due: float | None = None
        self._probe_schedule_lag = 0.0
        self._probe_db_started: float | None = None
        self._probe_db_elapsed: float | None = None
        self._error_code = ''
        self._callback_failed = False

    @property
    def _clock(self):
        return time

    def _same_process(self) -> bool:
        return self._identity is None or self._identity.pid == os.getpid()

    def status(self) -> OwnerStatus:
        self._expire()
        with self._mutex:
            return OwnerStatus(self.mode, self.instance_id, self.schema, self._state,
                self._identity, self.lock.advisory_key, bool(self._file and self._file.held),
                self._acquired_at, self._last_verified_at, self._error_code, self._callback_failed)

    def is_owner(self) -> bool:
        self._expire()
        with self._mutex:
            return self._same_process() and self._state == 'held'

    def require_owner(self) -> None:
        if not self._same_process():
            raise OwnerError('owner_process_changed')
        self._expire()
        with self._mutex:
            if self._state != 'held':
                raise OwnerError(self._error_code or 'execution_owner_required')

    def start(self) -> OwnerStatus:
        with self._lifecycle:
            if not self._same_process():
                raise OwnerError('owner_process_changed')
            already_held = False
            with self._mutex:
                if self._state == 'held':
                    already_held = True
                elif self._state == 'disabled':
                    return self.status()
                elif self._state != 'new':
                    raise OwnerError(self._error_code or 'owner_not_restartable')
                elif self.mode == 'web':
                    self._state = 'disabled'
                    return self.status()
                else:
                    self._state = 'starting'
            if already_held:
                # 验证过期可能触发失去归属的诊断，不能在状态锁内记录日志。
                self.require_owner()
                return self.status()
            try:
                self._identity = self._identity_provider()
                if self._identity.pid != os.getpid() or not self._identity.process_start or not self._identity.nonce:
                    raise OwnerError('owner_identity_unavailable')
                self._file = self._file_factory(self._path)
                self._file.acquire()
                try:
                    self._session_lock.acquire()
                except InstanceLockError as exc:
                    raise OwnerError(exc.code) from None
                self._acquired_at = self._last_verified_at = time.time()
                self._last_verified_mono = time.monotonic()
                self._file.write_metadata({'namespace': _NAMESPACE, 'instance_id': self.instance_id,
                    'schema': self.schema, 'mode': self.mode, 'identity': asdict(self._identity),
                    'acquired_at': self._acquired_at, 'advisory_key': self.lock.advisory_key})
                with self._mutex:
                    self._state = 'held'
                # The watchdog must not share the probe's blocking database call.
                for name, target in [('execution-owner-watchdog', self._watchdog), ('execution-owner-probe', self._monitor)]:
                    thread = threading.Thread(name=name, target=target, daemon=True)
                    thread.start()
                    self._threads.append(thread)
                return self.status()
            except BaseException as cause:
                self._stop.set()
                with self._mutex:
                    self._state = 'failed'
                    self._error_code = cause.code if isinstance(cause, OwnerError) else 'owner_start_failed'
                # No execution was admitted. Release only this startup's resources;
                # a thread still in I/O keeps the local fence until exit/clean close.
                self.close(timeout=1.0)
                if not isinstance(cause, Exception):
                    raise
                raise OwnerError(self._error_code or 'owner_start_failed') from None

    def close(self, timeout: float = 2.0) -> bool:
        """Only call after execution shutdown; False retains the local fence."""
        if not self._same_process():
            raise OwnerError('owner_process_changed')
        with self._lifecycle:
            with self._mutex:
                if self._state == 'closed':
                    return True
                self._stop.set()
                self._state = 'stopping'
            deadline = time.monotonic() + max(0.0, timeout)
            for thread in self._threads:
                if thread is not threading.current_thread():
                    thread.join(max(0.0, deadline - time.monotonic()))
            if any(thread.is_alive() for thread in self._threads):
                return False
            try:
                self._session_lock.release()
            except Exception:
                with self._mutex:
                    self._error_code = self._error_code or 'owner_close_failed'
                return False
            if self._file is not None:
                try:
                    self._file.close()
                except Exception:
                    with self._mutex:
                        self._error_code = self._error_code or 'owner_close_failed'
                    return False
            with self._mutex:
                self._state = 'closed'
            return True
