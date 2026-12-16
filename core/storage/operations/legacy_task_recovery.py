"""恢复旧账号任务并保留仍由持久许可占用的执行。"""
from __future__ import annotations

from typing import Any, Iterable
from core.storage.orm import legacy_task_entities as orm
from core.storage.orm.record_statements import trusted_clause
from sqlalchemy import select
from core.storage.orm.execution_entities import ExecutionPermit
from core.storage.orm.runtime_access import rows as permit_rows


def recover_interrupted(
    *,
    excluded_account_ids: Iterable[int] | None = None,
    excluded_source_ids: Iterable[str | int] | None = None,
) -> int:
    """收口未迁移任务，但保留与 active durable Run 关联的账号行。"""
    from core.storage.operations import legacy_task_store as legacy
    from core.storage.operations.legacy_task_writes import _publish_task, _queue_task

    legacy.init()
    from core.storage.operations.account_projection_pending import prepare

    prepare(legacy_schema=legacy._SCHEMA)
    from core.storage.operations import permits

    permits.ensure_tables()
    now = legacy._now()
    excluded_accounts = sorted({int(item) for item in (excluded_account_ids or ())})
    excluded_sources = sorted({str(item).strip() for item in (excluded_source_ids or ()) if str(item).strip()})
    where_parts = ["status IN ('queued','running')"]
    where_params: list[Any] = []
    if excluded_accounts:
        where_parts.append("(account_id IS NULL OR account_id <> ALL(%s))")
        where_params.append(excluded_accounts)
    if excluded_sources:
        # The compatibility table has no source_id column; its numeric id is
        # the only stable source key available during the migration window.
        where_parts.append("id::text <> ALL(%s)")
        where_params.append(excluded_sources)
    with legacy._connect() as conn, conn.cursor() as cur:
        permits.admission_lock(conn)
        # 存活或归属待核验的执行仍可能在清理，不能根据旧任务状态提前重跑。
        active_sources = [str(row["source_id"]) for row in permit_rows(conn, select(
            ExecutionPermit.metadata_payload["parent_source_id"].astext.label("source_id"),
        ).where(ExecutionPermit.released_at.is_(None),
                ExecutionPermit.metadata_payload["parent_source_system"].astext == "account_action_tasks").distinct(),
                permit_schema=legacy._SCHEMA)]
        if active_sources:
            where_parts.append("id::text <> ALL(%s)")
            where_params.append(active_sources)
        rows = orm.read(conn, orm.LegacyTask, trusted_clause(" AND ".join(where_parts), where_params),
                        fields=[orm.LegacyTask.id, orm.LegacyTask.batch_id, orm.LegacyTask.started_at])
        for row in rows:
            orm.change(conn, orm.LegacyTask, {
                "status": "interrupted", "error": "WebUI 重启导致任务中断，请重新执行",
                "finished_at": now, "duration_ms": legacy._duration_ms(row["started_at"], now),
            }, orm.LegacyTask.id == int(row["id"]), orm.LegacyTask.status.in_(("queued", "running")))
            orm.add(conn, orm.LegacyEvent, {
                "task_id": int(row["id"]), "created_at": now, "level": "ERROR", "stage": "interrupted",
                "message": "WebUI 重启导致任务中断，请重新执行", "detail": {}, "event_type": "run.interrupted",
            }, returning=False)
        for batch_id in {row["batch_id"] for row in rows if row["batch_id"]}:
            legacy._refresh_batch(cur, batch_id)
        pending = [(int(row["id"]), _queue_task(conn, int(row["id"]))) for row in rows]
    for task_id, pending_id in pending:
        _publish_task(task_id, pending_id)
    return len(rows)
