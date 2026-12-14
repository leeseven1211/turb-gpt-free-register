"""会话的事件队列、阶段与网络记录。"""
from __future__ import annotations

from typing import Any

from core.registration.debug_bindings import api


class SessionEvents:
    """会话的事件队列、阶段与网络记录。"""

    def record_email_evidence(self, evidence: Any) -> None:
        self.email_evidence = evidence if evidence is not None else {}
        event = {"kind": "email_evidence", **self._context_fields()}
        if self.capture_started:
            self.record(event)
        else:
            self._pending_events.append(event)

    def _patch_job(self, **changes: Any) -> None:
        try:
            api.patch_job(self.job_id, **changes)
        except Exception:
            api.logger.exception("[Job %s][Debug] 更新任务调试状态失败", self.job_id)

    def _writer_loop(self) -> None:
        try:
            with api.gzip.open(self.events_path, "at", encoding="utf-8", compresslevel=5) as stream:
                pending_flush = 0
                last_flush = api.time.monotonic()
                while True:
                    item = self._queue.get()
                    if item is api._SENTINEL:
                        self._queue.task_done()
                        break
                    try:
                        stream.write(api.json.dumps(item, ensure_ascii=False, separators=(",", ":"), default=str))
                        stream.write("\n")
                        pending_flush += 1
                        if pending_flush >= 10 or api.time.monotonic() - last_flush >= 0.5:
                            stream.flush()
                            pending_flush = 0
                            last_flush = api.time.monotonic()
                    finally:
                        self._queue.task_done()
                stream.flush()
        except Exception:
            api.logger.exception("[Job %s][Debug] 写入抓包文件失败", self.job_id)

    def record(self, event: dict) -> None:
        if self._closed.is_set() or not self.capture_started:
            return
        item = dict(event or {})
        item.setdefault("captured_at", api._now_iso())
        item.setdefault("event_type", self._event_type(item.get("event_type") or item.get("kind")))
        # ``kind`` remains for compatibility with existing readers; E should
        # use event_type as the frozen contract field.
        for key, value in self._context_fields().items():
            item.setdefault(key, value)
        item.setdefault("stage", self.current_stage)
        try:
            self._queue.put_nowait(item)
        except api.queue.Full:
            # 先丢正文再尝试一次非阻塞元数据写入；诊断绝不能把注册线程
            # 卡在有界队列上。
            for body_key in ("request_body", "response_body"):
                if body_key in item:
                    item[body_key], truncated = api._raw_body(item.get(body_key))
                    if truncated:
                        item[f"{body_key}_truncated"] = True
            item["capture_degraded"] = "queue_full"
            try:
                self._queue.put_nowait(item)
            except api.queue.Full:
                self.dropped_event_count += 1

    def _finish_stage(self, stage: str, *, state: str = "running", ended: float | None = None) -> None:
        started = self._stage_started_at.pop(stage, None)
        if started is None:
            return
        ended = api.time.monotonic() if ended is None else ended
        timing = {
            "stage": stage,
            "state": str(state or "running"),
            "state_before": self._stage_initial_state.get(stage, "pending"),
            "state_after": str(state or "running"),
            "started_monotonic": started,
            "ended_monotonic": ended,
            "duration_ms": round(max(0.0, ended - started) * 1000, 2),
            "wait_reason": self._stage_wait_reason.get(stage, "unknown"),
        }
        self._stage_timings.append(timing)
        event = {"kind": "stage_timing", **timing}
        if self.capture_started:
            self.record(event)
        else:
            self._pending_events.append(event)

    def update_stage(
        self,
        stage: str,
        state: str = "running",
        detail: str | None = None,
        wait_reason: str | None = None,
    ) -> None:
        next_stage = api.normalize_stage(stage) if stage else self.current_stage
        now = api.time.monotonic()
        if next_stage != self.current_stage:
            with self._lock:
                self._otp_delivery_request = None
            self._finish_stage(self.current_stage, state=self._stage_state.get(self.current_stage, "success"), ended=now)
            self.current_stage = next_stage
            self.trigger_stage = self.trigger_stage or next_stage
        self.failure_stage = next_stage
        if str(state or "").lower() == "failed":
            self.trigger_stage = next_stage
        state_after = str(state or "running")
        state_before = self._stage_state.get(next_stage, "pending")
        self._stage_initial_state.setdefault(next_stage, state_before)
        self._stage_wait_reason[next_stage] = api.normalize_wait_reason(wait_reason)
        self._stage_state[next_stage] = state_after
        if state_after == "success" and next_stage in {
            "submit_email", "auth_redirect", "password", "login_password", "email_otp", "profile", "token",
        }:
            with self._lock:
                self._otp_delivery_request = None
                self._failure_network_seen.append({"auth_progress_confirmed": True})
        self._stage_started_at.setdefault(next_stage, now)
        event = {
            "kind": "stage",
            "stage": self.current_stage,
            "state": state_after,
            "state_before": state_before,
            "state_after": state_after,
            "detail": str(detail or "")[:1000],
            "started_monotonic": self._stage_started_at[next_stage],
            "duration_ms": round(max(0.0, now - self._stage_started_at[next_stage]) * 1000, 2),
            "wait_reason": self._stage_wait_reason[next_stage],
        }
        if self.capture_started:
            self.record(event)
        else:
            self._pending_events.append(event)

    def reserve_body(self, body: object) -> bool:
        if not self.body_capture_enabled or body is None:
            return False
        try:
            size = len(api.json.dumps(body, ensure_ascii=False, default=str).encode("utf-8"))
        except Exception:
            size = len(str(body).encode("utf-8", errors="replace"))
        with self._lock:
            if self.body_budget_bytes and self.body_bytes_saved + size > self.body_budget_bytes:
                self.body_capture_enabled = False
                self.record({"kind": "capture_degraded", "reason": "body_budget_exhausted"})
                return False
            self.body_bytes_saved += size
            return True

    def record_network(self, record: dict) -> None:
        item = dict(record or {})
        self._observe_otp_delivery_response(item)
        item["kind"] = "network_request"
        status = int(item.get("status") or 0)
        expected_data_saver_failure = api._is_expected_data_saver_failure(item)
        if not expected_data_saver_failure:
            evidence = api._failure_network_evidence(item, self.current_stage)
            if evidence.get("auth_endpoint") or item.get("failure") or status >= 400:
                with self._lock:
                    self._failure_network_seen.append(evidence)
        if item.get("failure") or status >= 400:
            item.setdefault(
                "error",
                self._error_payload(
                    item.get("failure") or f"HTTP {status}",
                    stage=str(item.get("stage") or self.current_stage),
                    status=status,
                ),
            )
        if self.capture_mode == "failure_only":
            # 普通模式只在失败现场落盘失败请求元数据；成功请求不进入队列，
            # 避免把正常流程变成隐式抓包。失败请求正文按原始内容保存，
            # 仅受单条正文大小限制。
            if not item.get("failure") and status < 400:
                return
            item.pop("request_body", None)
            item.pop("response_body", None)
            item["capture_mode"] = self.capture_mode
            with self._lock:
                self.request_count += 1
                if expected_data_saver_failure:
                    self.data_saver_blocked_count += 1
                self.failed_count += 1 if item.get("failure") and not expected_data_saver_failure else 0
                self.http_error_count += 1 if status >= 400 and not expected_data_saver_failure else 0
                self.network_error_observed = self.network_error_observed or bool(item.get("failure")) and not expected_data_saver_failure
                for body_key in ("request_body", "response_body"):
                    if item.get(body_key) is not None:
                        try:
                            self.body_bytes_saved += len(api.json.dumps(item[body_key], ensure_ascii=False, default=str).encode("utf-8"))
                        except Exception:
                            self.body_bytes_saved += len(str(item[body_key]).encode("utf-8", errors="replace"))
                if not self.capture_started:
                    self._pending_network.append(item)
                    return
            self.record(item)
            return
        request_body = item.get("request_body")
        response_body = item.get("response_body")
        if request_body is not None and not self.reserve_body(request_body):
            item.pop("request_body", None)
            item["request_body_omitted"] = "body_budget"
        if response_body is not None and not self.reserve_body(response_body):
            item.pop("response_body", None)
            item["response_body_omitted"] = "body_budget"
        with self._lock:
            self.request_count += 1
            if expected_data_saver_failure:
                self.data_saver_blocked_count += 1
            if item.get("failure") and not expected_data_saver_failure:
                self.failed_count += 1
                self.network_error_observed = True
            if status >= 400 and not expected_data_saver_failure:
                self.http_error_count += 1
        self.record(item)

    def attach_roxy(self, debugger_address: str | None) -> None:
        if self.capture_mode == "failure_only":
            return
        if not debugger_address:
            self.record({"kind": "capture_warning", "reason": "roxy_debugger_address_missing"})
            return
        collector = api.RoxyCDPCollector(self, debugger_address)
        self._collectors.append(collector)
        collector.start()
