"""恢复旧账号任务并保留仍由持久许可占用的执行。"""
from __future__ import annotations

from typing import Any, Iterable


def recover_interrupted(
    *,
    excluded_account_ids: Iterable[int] | None = None,
    excluded_source_ids: Iterable[str | int] | None = None,
) -> int:
    """收口未迁移任务，但保留与 active durable Run 关联的账号行。"""
    from core.storage.operations import legacy_task_store as legacy

    legacy.init()
    from core.storage.operations import permits

    permits.ensure_tables()
    now = legacy._now()
    tasks = legacy._table("account_action_tasks")
    events = legacy._table("account_action_events")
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
        cur.execute(f"""SELECT DISTINCT metadata->>'parent_source_id' AS source_id
            FROM {legacy._table('operation_execution_permits')} p
            WHERE p.released_at IS NULL AND metadata->>'parent_source_system'='account_action_tasks'""")
        active_sources = [str(row["source_id"]) for row in cur.fetchall()]
        if active_sources:
            where_parts.append("id::text <> ALL(%s)")
            where_params.append(active_sources)
        cur.execute(
            f"SELECT id, batch_id, started_at FROM {tasks} WHERE {' AND '.join(where_parts)}",
            tuple(where_params),
        )
        rows = cur.fetchall()
        for row in rows:
            cur.execute(
                f"""
                UPDATE {tasks}
                SET status='interrupted', error=%s, finished_at=%s, duration_ms=%s
                WHERE id=%s AND status IN ('queued','running')
                """,
                (
                    "WebUI 重启导致任务中断，请重新执行",
                    now,
                    legacy._duration_ms(row["started_at"], now),
                    int(row["id"]),
                ),
            )
            cur.execute(
                f"INSERT INTO {events} (task_id, created_at, level, stage, message, detail, event_type) "
                "VALUES (%s, %s, 'ERROR', 'interrupted', %s, '{}'::jsonb, 'run.interrupted')",
                (int(row["id"]), now, "WebUI 重启导致任务中断，请重新执行"),
            )
        for batch_id in {row["batch_id"] for row in rows if row["batch_id"]}:
            legacy._refresh_batch(cur, batch_id)
    for row in rows:
        legacy._sync_operation_task(int(row["id"]))
    return len(rows)
