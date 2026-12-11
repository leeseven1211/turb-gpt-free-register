"""连接原有任务 Reporter 与原生执行，并逐次记录套餐响应。"""
from __future__ import annotations


class ReporterAdapter:
    """Route the established reporter calls to a native operation context."""

    def __init__(self, owner, task_id: int | None, context=None, *, finish_operation: bool = True,
                 diagnostic_result: dict | None = None):
        self._owner = owner
        self._legacy = owner.TaskReporter(task_id) if context is None else None
        self._context = context
        self._finish_operation = finish_operation
        self._diagnostic_result = diagnostic_result

    def start(self, message: str = "开始执行") -> None:
        if self._context is None:
            self._legacy.start(message)
        else:
            self._native_report("preflight", state="running", message=message)

    def _native_report(self, stage: str, **event):
        self._owner.task_run_log.set_current_stage(
            stage, task_id=getattr(self._context, "task_id", None),
            run_id=getattr(self._context, "run_id", None),
        )
        result = self._context.report(stage=stage, **event)
        if isinstance(result, dict):
            self._owner.task_run_log.set_current_stage(
                stage,
                event_id=result.get("event_id", result.get("id")),
                event_uuid=result.get("event_uuid"),
                source_event_id=result.get("source_event_id"),
                source_system=result.get("source_system"),
                main_step_id=result.get("main_step_id"),
            )
        return result

    def stage(self, stage: str, state: str, message: str, **kwargs) -> None:
        if self._context is None:
            self._legacy.stage(stage, state, message, **kwargs)
        else:
            self._native_report(stage, state=state, message=message, **kwargs)

    def note(self, message: str, *, stage: str = "event", **kwargs) -> None:
        if self._context is None:
            self._legacy.note(message, stage=stage, **kwargs)
        else:
            self._native_report(stage, message=message, **kwargs)

    def resource(self, event_type: str, message: str, *, stage: str = "network", **kwargs) -> None:
        if self._context is None:
            self._legacy.resource(event_type, message, stage=stage, **kwargs)
        else:
            self._native_report(stage, message=message, event_type=event_type, **kwargs)

    def finish(self, *, status: str, message: str, **kwargs) -> None:
        diagnostic = kwargs.get("diagnostic")
        if self._diagnostic_result is not None and diagnostic:
            self._diagnostic_result.update(diagnostic)
        if not self._finish_operation:
            self.stage(
                "plan_check", "success" if status in {"success", "partial_success"} else "failed",
                message, detail={
                    "status": status,
                    **({"partial_success": True} if status == "partial_success" else {}),
                    **dict(kwargs.get("result_summary") or {}),
                },
            )
            return
        if self._context is None:
            self._legacy.finish(status=status, message=message, **kwargs)
            return
        summary = dict(kwargs.get("result_summary") or {})
        for key in ("route", "validation_method"):
            if kwargs.get(key) is not None:
                summary[key] = kwargs[key]
        self._context.finish(
            status=status,
            message=message,
            error=kwargs.get("error"),
            result_summary=summary,
            diagnostic=diagnostic,
        )


def _plan_query_record(owner, result: dict, *, phase: str) -> dict:
    """逐次保存已脱敏活动信息，首次响应不会被注册复查覆盖。"""
    record = {
        "phase": phase,
        "ok": bool(result.get("ok")),
        "http_status": result.get("http_status"),
        "checked_at": result.get("checked_at"),
        "current_plan_type": result.get("current_plan_type"),
    }
    if not result.get("ok"):
        record["error"] = owner.sanitize_promotion_text(result.get("error"))
    for key in ("account_promotions", "promotion_query_snapshot"):
        if key in result:
            record[key] = result[key]
    return record


def _record_promotion_queries(owner, reporter, result: dict) -> None:
    """每次响应单独写入任务事件，证据保持扁平以兼容日志深度限制。"""
    records = result.get("promotion_query_history")
    if not isinstance(records, list):
        records = [owner._plan_query_record(result, phase="initial")]
    for record in records:
        detail = {key: value for key, value in record.items() if key != "promotion_query_snapshot"}
        snapshot = record.get("promotion_query_snapshot")
        if isinstance(snapshot, dict):
            detail.update(snapshot)
        reporter.note(
            "已保存套餐优惠响应记录", stage="plan_check",
            event_type="promotion.query.recorded", detail=detail,
        )


def _observe_plan_writeback(save, *, result: dict, diagnostic: dict):
    """记录已有写回的返回值或异常，沿用调用方的处理分支。"""
    try:
        saved = save()
    except Exception as exc:
        diagnostic.update(result=result, exception=exc)
        raise
    if saved is False:
        diagnostic.update(result=result, exception=None)
    return saved


def _log_plan_result(email: str, trigger: str, result: dict) -> None:
    from core.accounts.plans import service

    if result.get("ok"):
        service.logger.info(
            "[Plan] 后台查询成功: %s, plan=%s, %s, trigger=%s",
            email,
            result.get("current_plan_type") or "unknown",
            service._plan_promotion_log_summary(result),
            trigger,
        )
    else:
        service.logger.warning(
            "[Plan] 后台查询失败: %s, trigger=%s, error=%s",
            email,
            trigger,
            result.get("error") or "未知错误",
        )
