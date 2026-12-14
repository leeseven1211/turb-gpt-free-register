"""统一任务分页的当前 Run 投影和页内次数。"""
from __future__ import annotations

from core.operations.presentation import public_result_status
from core.storage.operations import common as _common
from core.storage.operations.diagnostic_reads import apply_read_state
from sqlalchemy import bindparam, func, select
from sqlalchemy.dialects.postgresql import JSONB
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run
from core.storage.orm.operation_commands import rows


def _project_page(cur, raw_page_rows, *, public_status, run_count, unified_filtered_facets):
    items = []
    for raw_row in raw_page_rows:
        item = _common._row(raw_row) or {}
        current_run = {
            "id": item.pop("__current_run_id", None),
            "source_system": item.pop("run_source_system", None),
            "source_id": item.pop("run_source_id", None),
            "status": item.pop("__current_run_status", None),
            "progress_stage": item.pop("__current_run_stage", None),
            "effective_created_at": item.pop("__current_run_created_at", None),
            "effective_completed_at": item.pop("__current_run_completed_at", None),
            "effective_debug_pause": item.pop("__current_run_debug_pause", None),
            "error_category": item.pop("__current_run_error_category", None),
            "error_code": item.pop("__current_run_error_code", None),
            "error_message": item.pop("__current_run_error_message", None),
            "result_summary": item.get("result_summary"),
            "diagnostic": item.pop("diagnostic"),
            "diagnostic_revision": item.pop("diagnostic_revision"),
            "diagnostic_check": item.pop("diagnostic_check"),
            "data": item.pop("legacy_failure_fields"),
        }
        if current_run["id"] is not None:
            current_run = apply_read_state(_common._normalize_compatibility_run(current_run))
        _common._apply_current_run_projection(item, current_run if current_run['id'] else None)
        if public_status:
            for key in ("status", "target_status"):
                original = item.get(key)
                projected = public_result_status(original, item.get("result_summary"))
                if original is not None and projected != original:
                    item[f"internal_{key}"] = original
                    item[key] = projected
        items.append(item)
    if items and not run_count and not unified_filtered_facets:
        # 显示次数只需当前页；不为50条响应聚合所有历史Run。
        selected = rows(cur.connection, select(Run.task_id, func.count().label("n")).where(
            Run.task_id.in_([int(item["id"]) for item in items]),
        ).group_by(Run.task_id))
        page_run_counts = {int(row["task_id"]): int(row["n"]) for row in selected}
        for item in items:
            item["run_count"] = page_run_counts.get(int(item["id"]), 0)
    return items


def _attach_plan_failure_summaries(items: list[dict], *, conn, run_rows: bool = False) -> None:
    """一次批量恢复旧套餐 Run 的逐国错误，仅补读模型而不回写历史事实。"""
    from core.accounts.plans.errors import country_failures_from_events

    by_run: dict[int, list[dict]] = {}
    for item in items:
        if item.get("task_type") != "plan_check" or item.get("status") not in {"failed", "partial_success"}:
            continue
        if item.get('diagnostic_state') in {'ready', 'stale'}:
            continue
        summary = item.get("result_summary") if isinstance(item.get("result_summary"), dict) else {}
        if isinstance(summary.get("country_failures"), list):
            continue
        run_id = item.get("id" if run_rows else "last_run_id")
        if run_id:
            by_run.setdefault(int(run_id), []).append(item)
    if not by_run:
        return
    with conn.cursor() as cur:
        # 正式回执和旧 warning 分别取最后一条，成功回执也必须读取，避免复现已恢复的旧错误。
        country = Event.detail["country"].astext
        selected = rows(conn, select(Event.id, Event.run_id, Event.stage, Event.event_type, Event.detail, Event.created_at).where(
            Event.run_id.in_(list(by_run)), Event.stage.in_(("plan_check", "plan_check_result")),
            Event.event_type.in_(("promotion.query.recorded", "note.warning")),
            Event.detail["ok"].in_((bindparam("ok_true", True, type_=JSONB), bindparam("ok_false", False, type_=JSONB))),
            country.is_not(None),
        ).distinct(Event.run_id, country, Event.event_type).order_by(Event.run_id, country, Event.event_type, Event.created_at.desc(), Event.id.desc()))
        events_by_run: dict[int, list[dict]] = {}
        for row in selected:
            event = _common._row(dict(row)) or {}
            events_by_run.setdefault(int(event["run_id"]), []).append(event)
    for run_id, events in events_by_run.items():
        events.sort(key=_common._event_time_sort_key)
        failures = country_failures_from_events(events)
        for item in by_run[run_id]:
            summary = item.get("result_summary") if isinstance(item.get("result_summary"), dict) else {}
            item["result_summary"] = {**summary, "country_failures": failures}
