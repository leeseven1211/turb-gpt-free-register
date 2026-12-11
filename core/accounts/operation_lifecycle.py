"""账号操作的持久 Run 生命周期适配。"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from core import operation_task_store
from core.operations import task_gateway


class NativeTaskLifecycle:
    """Legacy-service-shaped reporter backed by one durable Run context."""

    def __init__(self, context: task_gateway.OperationHandlerContext) -> None:
        self.context = context

    def start_task(self, _task_id: int | None, *, message: str = "开始执行") -> None:
        self.context.report(stage="plan", state="running", message=message)

    def append_event(self, _task_id: int | None, **event: Any) -> None:
        payload = dict(event)
        stage = str(payload.pop("stage", "event") or "event")
        message = str(payload.pop("message") or "处理中")
        state = payload.pop("state", None)
        level = str(payload.pop("level", None) or "INFO")
        event_type = payload.pop("event_type", None)
        detail = payload.pop("detail", None)
        if payload:
            detail = {**(dict(detail) if isinstance(detail, Mapping) else {}), **payload}
        self.context.report(
            stage=stage, message=message, level=level,
            state=state, event_type=event_type, detail=detail,
        )

    def finish_task(self, _task_id: int | None, **kwargs: Any) -> dict:
        status = str(kwargs.get("status") or "failed").strip().lower()
        summary = kwargs.get("result_summary")
        summary = dict(summary) if isinstance(summary, Mapping) else {}
        diagnostic = kwargs.get("diagnostic")
        if str(summary.get("outcome") or "").lower() == "request_unknown":
            result = task_gateway.OperationResult.request_unknown(
                str(kwargs.get("message") or "当前步骤未保存完整回执"), summary,
                error=str(kwargs.get("error") or "") or None,
                diagnostic=diagnostic,
            )
        elif status == "cancelled":
            result = task_gateway.OperationResult.cancelled(
                str(kwargs.get("message") or "任务已取消"), diagnostic=diagnostic,
            )
        elif status == "attention_required":
            summary.update({"outcome": "request_unknown", "reconcile_required": True})
            result = task_gateway.OperationResult.request_unknown(
                str(kwargs.get("message") or "当前步骤未保存完整回执"), summary,
                error=str(kwargs.get("error") or "") or None,
                diagnostic=diagnostic,
            )
        else:
            result = task_gateway.OperationResult(
                status,
                summary,
                str(kwargs.get("message") or ""),
                str(kwargs.get("error") or "") or None,
                diagnostic=diagnostic,
            )
        return self.context.finish(result)

    def register_task_dependency(self, **kwargs: Any) -> dict:
        return operation_task_store.register_task_dependency(**kwargs)


def native_task_data(context: task_gateway.OperationHandlerContext) -> dict[str, Any]:
    data = context.run.get("data")
    return dict(data) if isinstance(data, Mapping) else {}


def finish_native_context(
    context: task_gateway.OperationHandlerContext,
    result: task_gateway.OperationResult,
) -> task_gateway.OperationResult:
    if not context.finished:
        context.finish(result)
    return context.last_result or result
