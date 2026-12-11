"""批次投影的行锁、即时计数与批次状态更新。"""
from __future__ import annotations

from typing import Any, Iterable

from core.storage import postgres as postgres_store
from core.storage.operations import common as _common


def _upsert_batch(
    cur,
    *,
    source_system: str,
    source_id: str,
    batch_type: str,
    title: str,
    requested_count: int,
    created_by: str,
    created_at: Any,
    completed_at: Any = None,
    data: dict | None = None,
) -> int:
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_batches')} (
            batch_uuid, source_system, source_id, batch_type, title, requested_count,
            created_by, created_at, completed_at, data
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
        ON CONFLICT (source_system, source_id) DO UPDATE SET
            batch_type=EXCLUDED.batch_type, title=EXCLUDED.title,
            requested_count=GREATEST({_common._table('operation_batches')}.requested_count, EXCLUDED.requested_count),
            created_at=EXCLUDED.created_at,
            completed_at=COALESCE(EXCLUDED.completed_at, {_common._table('operation_batches')}.completed_at),
            data={_common._table('operation_batches')}.data || EXCLUDED.data
        RETURNING id
        """,
        (
            _common._uuid("batch", f"{source_system}:{source_id}"), source_system, source_id,
            batch_type, _common._text(title, 240), max(0, int(requested_count or 0)), created_by,
            created_at or _common._now(), completed_at, _common._json(data or {}),
        ),
    )
    return int(cur.fetchone()["id"])


def _lock_projection_batch(cur, batch_id: int) -> None:
    """Acquire the database writer lock for exactly one batch.

    Queue consumers and direct runtime updates use this same advisory lock.  A
    multi-batch caller must invoke it in ascending batch-id order; this is the
    lock-order contract that keeps two batch refreshes from deadlocking.
    """
    cur.execute("SELECT pg_advisory_xact_lock(%s)", (int(batch_id),))


def _effective_batch_status_counts(cur, batch_id: int) -> dict[str, int]:
    """Count one effective status per logical root task, including child retries."""
    cur.execute(
        f"SELECT batch_type FROM {_common._table('operation_batches')} WHERE id=%s",
        (int(batch_id),),
    )
    batch = cur.fetchone()
    if batch and batch["batch_type"] == "team_sync":
        # Team 同步允许同一 Run 被多个受理批次复用；各批次跟随准确 Run，
        # 人工重跑产生的新 Run 不改写旧批次的历史结果。
        cur.execute(
            f"""
            SELECT r.status,count(*) AS n
            FROM {_common._table('operation_batch_items')} item
            JOIN {_common._table('operation_runs')} r ON r.id=item.run_id
            WHERE item.batch_id=%s GROUP BY r.status
            """,
            (int(batch_id),),
        )
        return {str(row["status"]): int(row["n"]) for row in cur.fetchall()}
    cur.execute(
        f"""
        WITH task_rows AS (
            SELECT id, COALESCE(root_task_id, id) AS root_id, status, updated_at
            FROM {_common._table('operation_tasks')}
            WHERE batch_id=%s
        ), root_tasks AS (
            SELECT DISTINCT ON (root_id) root_id, id, status
            FROM task_rows
            ORDER BY root_id, (id = root_id) DESC, updated_at DESC, id DESC
        ), latest_children AS (
            SELECT DISTINCT ON (root_id) root_id, status
            FROM task_rows
            WHERE id <> root_id
            ORDER BY root_id, updated_at DESC, id DESC
        ), effective AS (
            SELECT root_tasks.root_id,
                   CASE
                       WHEN latest_children.status IS NULL THEN root_tasks.status
                       WHEN latest_children.status='failed'
                            AND root_tasks.status IN ('success','partial_success')
                           THEN 'partial_success'
                       ELSE latest_children.status
                   END AS status
            FROM root_tasks
            LEFT JOIN latest_children USING (root_id)
        )
        SELECT status, COUNT(*) AS n
        FROM effective
        GROUP BY status
        """,
        (int(batch_id),),
    )
    return {str(row["status"]): int(row["n"]) for row in cur.fetchall()}


def _refresh_batch(cur, batch_id: int) -> None:
    from core.storage.operations import bulk_schema
    if bulk_schema._READY_KEY == f"{postgres_store.database_url()}::{_common._schema_name()}":
        cur.execute(f"SELECT 1 FROM {_common._table('operation_batch_controls')} WHERE batch_id=%s", (int(batch_id),))
        if cur.fetchone():
            return
    batch_id = int(batch_id)
    _lock_projection_batch(cur, batch_id)
    cur.execute(
        f"SELECT skipped_count FROM {_common._table('operation_batches')} WHERE id=%s FOR NO KEY UPDATE",
        (batch_id,),
    )
    raw = cur.fetchone()
    if not raw:
        return
    skipped = int(raw.get("skipped_count") or 0)
    counts = _effective_batch_status_counts(cur, batch_id)
    queued = counts.get("queued", 0)
    running = (
        counts.get("running", 0) + counts.get("stopping", 0)
        + counts.get("cancelling", 0) + counts.get("settling", 0)
        + counts.get("waiting", 0)
    )
    success = counts.get("success", 0)
    partial = counts.get("partial_success", 0)
    failed = counts.get("failed", 0) + counts.get("deactivated", 0) + counts.get("unsupported", 0)
    attention = (
        counts.get("attention_required", 0)
        + counts.get("interrupted", 0)
        + counts.get("request_unknown", 0)
        + counts.get("manual_reconcile", 0)
    )
    stopped = counts.get("stopped", 0)
    cancelled = counts.get("cancelled", 0)
    if running:
        status = "running"
        completed_at = None
    elif queued:
        status = "queued"
        completed_at = None
    elif failed or attention or skipped:
        status = "partial_success" if success or partial else "failed"
        completed_at = _common._now()
    elif partial:
        status = "partial_success"
        completed_at = _common._now()
    elif success:
        status = "success"
        completed_at = _common._now()
    elif stopped or cancelled:
        status = "stopped"
        completed_at = _common._now()
    else:
        status = "queued"
        completed_at = None
    cur.execute(
        f"""
        UPDATE {_common._table('operation_batches')} SET status=%s, queued_count=%s,
            running_count=%s, success_count=%s, partial_count=%s, failed_count=%s,
            attention_count=%s, stopped_count=%s, cancelled_count=%s,
            completed_at=%s
        WHERE id=%s
        """,
        (status, queued, running, success, partial, failed, attention, stopped, cancelled, completed_at, batch_id),
    )


def _refresh_batches(cur, batch_ids: Iterable[int] | None = None) -> None:
    """Refresh only selected batches; ``None`` is reserved for full reconcile."""
    if batch_ids is None:
        cur.execute(f"SELECT id FROM {_common._table('operation_batches')} ORDER BY id")
        ids = [int(row["id"]) for row in cur.fetchall()]
    else:
        ids = sorted({int(value) for value in batch_ids if value is not None})
    for batch_id in ids:
        _refresh_batch(cur, batch_id)
