"""旧账号任务列表和详情读取，兼容历史状态与事件字段。"""
from __future__ import annotations

from typing import Any
from sqlalchemy import func, select
from core.storage.orm.legacy_task_entities import LegacyEvent, LegacyTask, legacy_session
from core.storage.orm.operation_commands import columns
from core.storage.orm.record_statements import trusted_clause


def list_tasks(*, page: int = 1, page_size: int = 50, task_type: str = "", status: str = "", q: str = "", public_status: bool = False) -> dict:
    from core.storage.operations import legacy_task_store as legacy

    page = max(1, int(page or 1))
    page_size = max(1, min(200, int(page_size or 50)))
    where: list[str] = []
    params: list[Any] = []
    if task_type:
        where.append("task_type=%s")
        params.append(str(task_type))
    if status:
        expression = legacy.public_result_status_sql("status", "result_summary") if public_status else "status"
        where.append(f"({expression})=%s")
        params.append(legacy.public_result_status(status) if public_status else str(status))
    if q:
        where.append("(email_snapshot ILIKE %s OR CAST(account_id AS TEXT) ILIKE %s OR CAST(id AS TEXT) ILIKE %s)")
        needle = f"%{str(q).strip()}%"
        params.extend((needle, needle, needle))
    clause = f" WHERE {' AND '.join(where)}" if where else ""
    offset = (page - 1) * page_size
    predicate = trusted_clause(" AND ".join(where) if where else "TRUE", params)
    with legacy.task_read_connection(legacy._connect, legacy.init) as conn, legacy_session(conn) as session:
        total = int(session.scalar(select(func.count()).select_from(LegacyTask).where(predicate)))
        rows = session.execute(select(*columns(LegacyTask)).where(predicate).order_by(
            LegacyTask.id.desc(),
        ).limit(page_size).offset(offset)).mappings().all()
    items = [legacy._decode_row(row) for row in rows]
    if public_status:
        for item in items:
            original = item.get('status')
            projected = legacy.public_result_status(original, item.get('result_summary'))
            if original != projected:
                item.update(status=projected, internal_status=original)
    return {"ok": True, "items": items, "total": total, "page": page, "page_size": page_size}


def get_task(task_id: int) -> dict | None:
    from core.storage.operations import legacy_task_store as legacy

    with legacy.task_read_connection(legacy._connect, legacy.init) as conn, legacy_session(conn) as session:
        task = session.execute(select(*columns(LegacyTask)).where(LegacyTask.id == int(task_id))).mappings().first()
        if task is None:
            return None
        event_rows = session.execute(select(*columns(LegacyEvent)).where(
            LegacyEvent.task_id == int(task_id),
        ).order_by(LegacyEvent.id)).mappings().all()
    item = legacy._decode_row(task) or {}
    item["events"] = [legacy._decode_row(row) for row in event_rows]
    return item
