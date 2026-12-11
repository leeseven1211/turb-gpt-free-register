"""任务事件标识、时间和状态读取。"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from core.operations.run_log import redact_text
from core.operations.stages import normalize_stage, normalize_step_state


def _safe_message(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return redact_text(str(value), 500)


def _event_detail(event: dict[str, Any]) -> dict[str, Any]:
    detail = event.get("detail")
    return detail if isinstance(detail, dict) else {}


def _event_id(event: dict[str, Any]) -> str | None:
    value = event.get("event_id") or event.get("id") or event.get("transition_id") or event.get("event_uuid") or event.get("source_id")
    return str(value) if value is not None else None


def _event_run_id(event: dict[str, Any]) -> str | None:
    """返回事件所属 Run；没有该字段的旧事件保持兼容。"""
    value = event.get("run_id") or event.get("operation_run_id")
    return str(value) if value is not None else None


def _event_route_attempt_no(event: dict[str, Any]) -> int | None:
    detail = _event_detail(event)
    value = detail.get("route_attempt_no")
    if value is None:
        value = event.get("route_attempt_no")
    try:
        number = int(value)
    except (TypeError, ValueError):
        return None
    return number if number > 0 else None


def _event_is_job_level(event: dict[str, Any]) -> bool:
    """任务级准备与收尾证据不依赖某一条线路。"""
    detail = _event_detail(event)
    return bool(
        detail.get("job_level") is True
        or str(detail.get("scope") or detail.get("route_scope") or "").strip().lower() in {"job", "task"}
        # 注册收尾记录保存任务整体起止时间，兼容未显式标记任务级的历史记录。
        or (_raw_stage(event) == "complete" and detail.get("evidence") == "run_status")
    )


def _event_state(event: dict[str, Any]) -> str | None:
    detail = _event_detail(event)
    state = normalize_step_state(detail.get("step_state") or detail.get("state_after"))
    if state:
        return state
    event_type = str(event.get("event_type") or "")
    if event_type.startswith("stage."):
        return normalize_step_state(event_type.removeprefix("stage."))
    return None


def _raw_stage(event: dict[str, Any]) -> str:
    return normalize_stage(_original_stage(event))


def _original_stage(event: dict[str, Any]) -> str:
    return str(_event_detail(event).get("raw_stage") or event.get("raw_stage") or event.get("stage") or "event").strip()


def _event_time(event: dict[str, Any]) -> str | None:
    """事件发生时间与阶段开始时间分开，完成事件不能显示成开始时刻。"""
    detail = _event_detail(event)
    if event.get("event_time_known", detail.get("event_time_known")) is False:
        return None
    for key in ("created_at", "captured_at", "timestamp", "ts"):
        if event.get(key):
            return str(event[key])
    for key in ("occurred_at", "captured_at", "created_at", "completed_at", "started_at"):
        if detail.get(key):
            return str(detail[key])
    return None


def _event_order_time(event: dict[str, Any]) -> str | None:
    detail = _event_detail(event)
    value = detail.get("started_at") or event.get("created_at") or event.get("captured_at") or event.get("timestamp") or event.get("ts")
    return str(value) if value else None


def _event_completed_time(event: dict[str, Any]) -> str | None:
    detail = _event_detail(event)
    value = detail.get("completed_at") or event.get("created_at") or event.get("captured_at") or event.get("timestamp") or event.get("ts")
    return str(value) if value else None


def _time_value(value: Any) -> float | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError, OverflowError):
        return None
