"""注册调试会话的初始化与采集上下文。"""
from __future__ import annotations

from typing import Any
from collections import deque
import queue
import threading

from core.registration.debug_bindings import api
from core.registration.debug_session_failure import SessionFailureEvidence
from core.registration.debug_session_events import SessionEvents
from core.registration.debug_session_snapshot import SessionPageSnapshot
from core.registration.debug_session_lifecycle import SessionLifecycle


class RegistrationDebugSession(
    SessionFailureEvidence, SessionEvents, SessionPageSnapshot, SessionLifecycle,
):
    """按任务隔离的采集会话。

    ``full`` 用于显式调试：从任务启动就旁路采集网络并支持失败暂停。
    ``failure_only`` 用于普通模式：只在最终失败时创建文件并保存现场，成功任务
    不启动写入线程，也不连接 Roxy CDP，避免改变正常注册路径的时序。
    """

    def __init__(self, job: dict, *, capture_mode: str = "full"):
        self.job = dict(job or {})
        self.job_id = int(job["id"])
        self.job_uuid = str(job.get("job_uuid") or f"job-{self.job_id}")
        self.batch_id = str(job.get("batch_id") or "")
        context = job.get("diagnostic_context") if isinstance(job.get("diagnostic_context"), dict) else {}
        self.attempt_id = job.get("attempt_id") or job.get("registration_attempt_id") or context.get("attempt_id")
        self.run_id = job.get("run_id") or job.get("registration_run_id") or job.get("active_run_id") or job.get("last_run_id") or context.get("run_id")
        self.execution_id = job.get("execution_id") or context.get("execution_id")
        self.trigger_stage = api.normalize_stage(job.get("trigger_stage") or context.get("trigger_stage") or job.get("progress_stage") or "browser")
        self.last_confirmed_state = str(job.get("last_confirmed_state") or context.get("last_confirmed_state") or job.get("remote_state") or "")
        self.failure_stage = api.normalize_stage(job.get("failure_stage") or context.get("failure_stage") or self.trigger_stage)
        self.email_evidence: Any = api._email_evidence_from_job(job, context)
        self.error_info: dict[str, Any] | None = None
        self.artifact_dir = api._safe_artifact_dir(job)
        self.events_path = self.artifact_dir / "network.jsonl.gz"
        self.manifest_path = self.artifact_dir / "manifest.json"
        self.snapshot_path = self.artifact_dir / "last-page.png"
        self.page_state_path = self.artifact_dir / "last-page.json"
        self.capture_mode = "failure_only" if capture_mode == "failure_only" else "full"
        self.capture_started = False
        self.failure_captured = False
        self.failure_category = ""
        self.current_stage = api.normalize_stage(job.get("progress_stage") or "browser")
        self.started_at = api._now_iso()
        self.debug_state = "recording"
        self.paused_at = ""
        self.hold_until = ""
        self.pause_reason = ""
        self.release_action = ""
        self._release_event = api.threading.Event()
        self._closed = api.threading.Event()
        self._queue: queue.Queue = api.queue.Queue(maxsize=max(1000, int(getattr(api._cfg, "REGISTRATION_DEBUG_QUEUE_SIZE", 20000) or 20000)))
        self._writer: threading.Thread | None = None
        self._collectors: list[Any] = []
        self._pending_network: deque[dict] = api.deque(maxlen=100)
        self._pending_events: deque[dict] = api.deque(maxlen=200)
        self._failure_network_seen: deque[dict] = api.deque(maxlen=100)
        # 仅用于失败展示；请求开始即替换旧证据，不能按响应完成顺序猜测最后一次重发。
        self._otp_delivery_request: dict[str, Any] | None = None
        self._capture_started_wall_time = api.time.time()
        self._stage_started_at: dict[str, float] = {}
        self._stage_timings: list[dict[str, Any]] = []
        self._stage_state: dict[str, str] = {}
        self._stage_initial_state: dict[str, str] = {}
        self._stage_wait_reason: dict[str, str] = {}
        self._lock = api.threading.RLock()
        self.request_count = 0
        self.failed_count = 0
        self.http_error_count = 0
        self.data_saver_blocked_count = 0
        self.websocket_frame_count = 0
        self.dropped_event_count = 0
        self.body_bytes_saved = 0
        self.network_error_observed = False
        if self.capture_mode == "failure_only":
            # Failure-only capture is lazy, but failed request bodies remain
            # raw and are still bounded by the per-body limit.
            self.body_budget_bytes = 0
            self.body_capture_enabled = True
        else:
            self.body_budget_bytes = max(0, int(getattr(api._cfg, "REGISTRATION_DEBUG_BODY_BUDGET_MB", 128) or 128)) * 1024 * 1024
            global_budget = max(0, int(getattr(api._cfg, "REGISTRATION_DEBUG_GLOBAL_BUDGET_MB", 5120) or 5120)) * 1024 * 1024
            self.body_capture_enabled = not global_budget or api._cached_artifact_size() < global_budget
        if self.capture_mode == "full":
            self._start_capture()

    def _start_capture(self) -> None:
        """初始化产物目录和异步写入器；普通模式只在失败路径调用。"""
        if self.capture_started:
            return
        self.capture_started = True
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self._writer = api.threading.Thread(target=self._writer_loop, name=f"debug-writer-{self.job_id}", daemon=True)
        self._writer.start()
        self.record({
            "kind": "capture_started",
            "job_id": self.job_id,
            "batch_id": self.batch_id,
            "capture_mode": self.capture_mode,
            "body_capture_enabled": self.body_capture_enabled,
        })
        if self.capture_mode == "full":
            self._patch_job(
                debug_state="recording",
                debug_artifact_dir=str(self.artifact_dir),
                debug_capture_started_at=self.started_at,
                debug_capture_summary=self.summary(),
            )
        else:
            self._patch_job(
                failure_diagnostics_state="recording",
                failure_diagnostics_artifact_dir=str(self.artifact_dir),
                failure_diagnostics_capture_started_at=self.started_at,
                failure_diagnostics_summary=self.summary(),
            )
        for item in list(self._pending_network):
            self.record(item)
        self._pending_network.clear()
        for item in list(self._pending_events):
            self.record(item)
        self._pending_events.clear()

    def _context_fields(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "attempt_id": self.attempt_id,
            "run_id": self.run_id,
            "execution_id": self.execution_id,
            "trigger_stage": self.trigger_stage,
            "last_confirmed_state": self.last_confirmed_state,
            "failure_stage": self.failure_stage,
            "email_evidence": self.email_evidence,
        }

    @staticmethod
    def _event_type(kind: Any) -> str:
        value = str(kind or "diagnostic")
        return value if value in api.EVENT_TYPES else "diagnostic"

    def update_context(
        self,
        *,
        attempt_id: Any = None,
        run_id: Any = None,
        execution_id: Any = None,
        trigger_stage: Any = None,
        last_confirmed_state: Any = None,
        failure_stage: Any = None,
        email_evidence: Any = None,
    ) -> None:
        """Update correlation fields without changing registration behavior."""
        if attempt_id is not None:
            self.attempt_id = attempt_id
        if run_id is not None:
            self.run_id = run_id
        if execution_id is not None:
            self.execution_id = execution_id
        if trigger_stage is not None:
            self.trigger_stage = api.normalize_stage(trigger_stage)
        if last_confirmed_state is not None:
            self.last_confirmed_state = str(last_confirmed_state)
        if failure_stage is not None:
            self.failure_stage = api.normalize_stage(failure_stage)
        if email_evidence is not None:
            self.email_evidence = email_evidence
