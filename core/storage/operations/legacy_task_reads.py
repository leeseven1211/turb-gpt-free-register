"""旧账号任务列表和详情读取，兼容历史状态与事件字段。"""
from __future__ import annotations

from typing import Any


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
    tasks = legacy._table("account_action_tasks")
    offset = (page - 1) * page_size
    with legacy.task_read_connection(legacy._connect, legacy.init) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT COUNT(*) AS n FROM {tasks}{clause}", params)
        total = int(cur.fetchone()["n"])
        cur.execute(
            f"SELECT id, task_uuid, batch_id, task_type, account_id, email_snapshot, trigger, status, "
            "validation_method, network_route, proxy_mode, proxy_provider, proxy_region, proxy_used, "
            f"result_summary, error, queued_at, started_at, finished_at, duration_ms, log_file FROM {tasks}{clause} "
            "ORDER BY id DESC LIMIT %s OFFSET %s",
            (*params, page_size, offset),
        )
        rows = cur.fetchall()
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

    tasks = legacy._table("account_action_tasks")
    events = legacy._table("account_action_events")
    with legacy.task_read_connection(legacy._connect, legacy.init) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id, task_uuid, batch_id, task_type, account_id, email_snapshot, trigger, status, "
            "validation_method, network_route, proxy_mode, proxy_provider, proxy_region, proxy_used, "
            f"result_summary, error, queued_at, started_at, finished_at, duration_ms, log_file FROM {tasks} WHERE id=%s",
            (int(task_id),),
        )
        task = cur.fetchone()
        if task is None:
            return None
        cur.execute(
            f"SELECT id, task_id, created_at, level, stage, message, detail, event_type, visibility "
            f"FROM {events} WHERE task_id=%s ORDER BY id",
            (int(task_id),),
        )
        event_rows = cur.fetchall()
    item = legacy._decode_row(task) or {}
    item["events"] = [legacy._decode_row(row) for row in event_rows]
    return item
