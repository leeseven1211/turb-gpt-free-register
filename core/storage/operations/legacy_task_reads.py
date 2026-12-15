"""读取旧账号任务详情及按编号排序的历史事件。"""
from __future__ import annotations

from sqlalchemy import select

from core.storage.orm.legacy_task_entities import LegacyEvent, LegacyTask, legacy_session
from core.storage.orm.operation_commands import columns


def get_task_log_file(task_id: int) -> str | None:
    """只取日志路径，避免为定位文件加载任务详情及历史事件。"""
    from core.storage.operations import legacy_task_store as legacy

    with legacy._connect() as conn, legacy_session(conn) as session:
        return session.scalar(select(LegacyTask.log_file).where(LegacyTask.id == int(task_id)))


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
