"""任务事件与运行日志读取。"""
from __future__ import annotations

from sqlalchemy import select
from core.storage.orm.array_predicates import array_member
from core.storage.orm.operation_entities import OperationEvent as Event, OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_commands import columns, first, rows as entity_rows
from core.operations import run_log as task_run_log
from core.operations.stages import flow_for
from core.storage.operations import common as _common
from core.storage.operations.task_reads_common import (
    _task_read_connection,
)


def list_task_events(
    task_id: int,
    *,
    run_id: int | None = None,
    after_id: int | None = None,
    limit: int = 200,
) -> dict:
    """Return one bounded event page; omitted ``after_id`` means latest page."""
    page_size = max(1, min(1000, int(limit or 200)))
    with _task_read_connection() as conn, conn.cursor() as cur:
        task = first(conn, select(Task.id, Task.task_type).where(Task.id == int(task_id)))
        if not task:
            raise LookupError("任务不存在")
        where = [Event.task_id == int(task_id)]
        if run_id is not None:
            where.append(Event.run_id == int(run_id))
        if after_id is not None:
            where.append(Event.id > max(0, int(after_id)))
            order = Event.id.asc()
        else:
            order = Event.id.desc()
        rows = entity_rows(conn, select(*columns(Event), Run.run_no).outerjoin(
            Run, Run.id == Event.run_id,
        ).where(*where).order_by(order).limit(page_size + 1))
    has_more = len(rows) > page_size
    rows = rows[:page_size]
    if after_id is None:
        rows.reverse()
    items = [_common._annotate_stage(_common._normalize_compatibility_event(_common._read_event(dict(row))), str(task["task_type"])) for row in rows]
    return {
        "items": items,
        "next_after_id": max([int(item["id"]) for item in items] or [int(after_id or 0)]),
        "has_more": has_more,
    }


def _read_log_run(task_id: int, run_id: int) -> dict:
    """日志分页和下载共用同一任务/Run 归属边界。"""
    with _task_read_connection() as conn, conn.cursor() as cur:
        run = first(conn, select(Run.log_file, Run.status, Run.result_summary, Task.task_type).join(
            Task, Task.id == Run.task_id,
        ).where(Run.id == int(run_id), Run.task_id == int(task_id)))
        if not run:
            raise LookupError("执行实例不存在")
    return dict(run)


def _log_annotator(task_id: int, run_id: int, run: dict):
    known_steps = {step["id"] for step in flow_for(str(run["task_type"]))}
    def annotate(item):
        explicit = str(item.get("main_step_id") or "").strip()
        _common._annotate_stage(item, str(run["task_type"]), run)
        # 普通 handler 把明确步骤写在外层；只保留本任务模板中已知的 ID，
        # 避免同名 raw stage 的多个分派分支被第一个兼容别名覆盖。
        if explicit in known_steps:
            item["main_step_id"] = explicit
        item["task_id"], item["run_id"] = int(task_id), int(run_id)
        return item
    return annotate


def read_task_run_log(
    task_id: int,
    run_id: int,
    *,
    cursor: int | None = None,
    before: int | None = None,
    stage: str = "",
    q: str = "",
    limit: int = 500,
) -> dict:
    run = _read_log_run(task_id, run_id)
    result = task_run_log.read_incremental(run.get("log_file"), cursor=cursor, before=before,
        stage=stage, q=q, limit=limit, annotate=_log_annotator(task_id, run_id, run))
    items = result.get("items") or []
    event_uuids = [str(item["event_uuid"]) for item in items if item.get("event_uuid")]
    correlations = {}
    if event_uuids:
        with _common._connect() as conn, conn.cursor() as cur:
            selected = entity_rows(conn, select(Event.id, Event.event_uuid).where(
                Event.run_id == int(run_id), array_member(Event.event_uuid, event_uuids),
            ))
            correlations = {str(row["event_uuid"]): int(row["id"]) for row in selected}
    for item in items:
        if str(item.get("event_uuid") or "") in correlations:
            item["event_id"] = correlations[str(item["event_uuid"])]
    result["run_terminal"] = str(run.get("status") or "") in _common._TERMINAL_STATUSES
    return result


def export_task_run_log(task_id: int, run_id: int, *, format: str = "text", stage: str = "", q: str = ""):
    run = _read_log_run(task_id, run_id)
    try:
        return task_run_log.iter_export(run.get("log_file"), format=format, stage=stage, q=q,
            annotate=_log_annotator(task_id, run_id, run))
    except ValueError as exc:
        if "路径" in str(exc):
            raise FileNotFoundError("日志路径不受支持") from exc
        raise
