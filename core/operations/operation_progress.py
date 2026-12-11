"""绑定原 Run 的任务进度上报。"""
from __future__ import annotations

from typing import Any


class OperationTaskReporter:
    """Structured progress reporter bound to one claimed Run."""

    def __init__(self, run_id: int) -> None:
        self.run_id = int(run_id)

    def report(self, **event: Any) -> dict:
        from core.operations import task_gateway

        from core.operations import run_log as task_run_log

        task_run_log.set_current_stage(str(event.get("stage") or "event"), run_id=self.run_id, identifier_namespace="operation")
        persisted = task_gateway._operation().append_runtime_event(self.run_id, **event)
        if isinstance(persisted, dict):
            task_run_log.set_current_stage(
                str(event.get("stage") or "event"),
                task_id=persisted.get("task_id"), run_id=self.run_id,
                event_id=persisted.get("id"), event_uuid=persisted.get("event_uuid"),
                source_system=persisted.get("source_system"),
            )
        return persisted

    def stage(self, stage: str, state: str, message: str, **kwargs: Any) -> dict:
        return self.report(stage=stage, state=state, message=message, **kwargs)

    def note(self, message: str, *, stage: str = "event", **kwargs: Any) -> dict:
        return self.report(stage=stage, message=message, **kwargs)
