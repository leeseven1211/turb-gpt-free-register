"""统一任务事件读模型与旧注册进度时间。"""
from __future__ import annotations

from datetime import datetime, timezone

from core.operations.stages import normalize_step_state, resolve_step, stage_label

from .common_values import _legacy_registration_timestamp, _legacy_timestamp, _row, _scrub


def _legacy_event_type_for_read(event: dict) -> str:
    """Normalize pre-contract account events without mutating historical rows."""
    event_type = str(event.get("event_type") or "").strip()
    detail = event.get("detail") if isinstance(event.get("detail"), dict) else {}
    if str(event.get("source_system") or "") != "account_action_events":
        return event_type or "note.info"
    detail_state = normalize_step_state(detail.get("step_state"))
    if detail_state:
        return f"stage.{detail_state}"
    if event_type and event_type not in {"stage.running", "progress"}:
        # Rows with a terminal stage state, or a previously normalized run/note
        # event, already carry the new contract.
        return event_type
    raw_stage = str(event.get("stage") or "event").strip().lower()
    level = str(event.get("level") or "INFO").upper()
    if raw_stage == "queued":
        return "run.queued" if "加入队列" in str(event.get("message") or "") else "run.running"
    if raw_stage == "running":
        return "run.running"
    if raw_stage in {"network_route", "network"}:
        return "resource.acquired"
    if raw_stage == "complete":
        return "stage.failed" if level == "ERROR" else "stage.success"
    return "note.warning" if level == "WARNING" else "note.error" if level == "ERROR" else "note.info"


def _read_event(row: dict) -> dict:
    result = _row(row) or {}
    result["detail"] = _scrub(result.get("detail") if isinstance(result.get("detail"), dict) else {})
    result["event_type"] = _legacy_event_type_for_read(result)
    if result.get("source_system") == "account_action_events":
        result["source_event_id"] = int(result["source_id"]) if str(result.get("source_id") or "").isdigit() else result.get("source_id")
    detail = result["detail"]
    result["has_detail"] = bool(
        isinstance(detail, dict)
        and any(key != "step_state" and value not in (None, "", [], {}) for key, value in detail.items())
    )
    return result


def _annotate_stage(record: dict, task_type: str, run: dict | None = None) -> dict:
    """事件和 JSONL 共用步骤关联，普通无上下文日志明确保持未关联。"""
    detail = record.get("detail") or record.get("fields") or {}
    if not isinstance(detail, dict):
        detail = {}
    raw_stage = str(detail.get("raw_stage") or record.get("stage") or "event")
    record["raw_stage"] = raw_stage
    record["stage_label"] = stage_label(raw_stage)
    if raw_stage not in {"runtime", "registration", "event", "diagnostic"}:
        record["main_step_id"] = resolve_step(task_type, raw_stage, detail, run)
    else:
        record["main_step_id"] = None
    return record


def _registration_progress_occurrence(detail: dict, state: str) -> datetime | None:
    """只采用事件自身的时间；阶段开始不能代表后续每条消息发生的时刻。"""
    if state == "pending" and detail.get("evidence") == "unconfirmed" and detail.get("event_time_known") is not True:
        # 旧任务收尾曾继承 running 的 occurred_at，没有独立结束时间可用于恢复。
        return None
    keys = ("completed_at", "occurred_at") if not state or state in {"success", "failed", "skipped", "stopped"} else ("occurred_at",)
    for key in keys:
        try:
            value = _legacy_registration_timestamp(detail.get(key))
        except (TypeError, ValueError, OverflowError):
            continue
        if value is not None:
            return value
    return None


def _normalize_compatibility_event(event: dict) -> dict:
    """只归一化由旧 registration_jobs progress_steps 派生的事件。"""
    if str(event.get("source_system") or "") not in {"registration_progress", "registration_progress_events"}:
        return event
    detail = event.get("detail") if isinstance(event.get("detail"), dict) else {}
    state = str(detail.get("step_state") or detail.get("state") or str(event.get("event_type") or "").removeprefix("stage.")).strip().lower()
    normalized = _registration_progress_occurrence(detail, state)
    if normalized is not None:
        event["created_at"] = normalized.isoformat()
        event["event_time_known"] = True
        return event
    # 旧投影曾把阶段起止时间写进 created_at。原行另有独立事件时间时保留；
    # 与旧合成值相同的记录无法证明真实发生时间，只保留内部排序依据。
    try:
        stored = _legacy_timestamp(event.get("created_at"))
        started = _legacy_registration_timestamp(detail.get("started_at"))
        boundaries = {_legacy_registration_timestamp(detail.get(key)) for key in ("started_at", "completed_at")}
        for key in ("started_at", "completed_at"):
            if detail.get(key):
                raw = datetime.fromisoformat(str(detail[key]).replace("Z", "+00:00"))
                if raw.tzinfo is None:
                    # 更早的行曾把本地墙钟误按 UTC 落库，同样不能当成独立事件时间。
                    boundaries.add(raw.replace(tzinfo=timezone.utc))
    except (TypeError, ValueError, OverflowError):
        stored, started, boundaries = None, None, set()
    if (not (state == "pending" and detail.get("evidence") == "unconfirmed")
            and event.get("source_system") == "registration_progress_events"
            and stored is not None and started is not None and stored >= started and stored not in boundaries):
        event["event_time_known"] = True
    else:
        event["_sort_created_at"] = event.get("created_at") or event.get("_sort_created_at")
        event["created_at"] = None
        event["event_time_known"] = False
    return event


def _event_time_sort_key(event: dict) -> tuple[datetime, int]:
    raw = event.get("created_at") or event.get("_sort_created_at")
    try:
        parsed = _legacy_timestamp(raw)
    except (TypeError, ValueError, OverflowError):
        parsed = None
    return (
        parsed or datetime.min.replace(tzinfo=timezone.utc),
        int(event.get("id") or 0),
    )
