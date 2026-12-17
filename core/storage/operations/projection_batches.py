"""批次投影的行锁、即时计数与批次状态更新。"""
from __future__ import annotations

from typing import Any, Iterable

from core.storage import postgres as postgres_store
from core.storage.operations import common as _common
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationBatch as Batch
from core.storage.orm.operation_bulk_models import OperationBatchControl as Control
from sqlalchemy import func, or_, select
from sqlalchemy.dialects.postgresql import insert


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
    preserve_identity: bool = False,
) -> int:
    values = {
        'batch_uuid': _common._uuid('batch', f'{source_system}:{source_id}'),
        'source_system': source_system, 'source_id': source_id, 'batch_type': batch_type,
        'title': _common._text(title, 240), 'requested_count': max(0, int(requested_count or 0)),
        'created_by': created_by, 'created_at': created_at or _common._now(), 'completed_at': completed_at,
        'data': _common._decode(_common._json(data or {})),
    }
    statement = insert(Batch).values(**values)
    excluded = statement.excluded
    changes = {
        'requested_count': func.greatest(Batch.requested_count, excluded.requested_count),
        # 来源缺失时的当前时间仅用于插入，后到 Job 只能提供更早的起点。
        'created_at': func.least(Batch.created_at, excluded.created_at) if created_at else Batch.created_at,
        'completed_at': func.coalesce(Batch.completed_at, excluded.completed_at),
        'data': Batch.data.op('||')(excluded.data),
    }
    # 同批补跑仅补充元数据，不能用子任务的类型、标题覆盖建批来源。
    if not preserve_identity:
        changes.update(batch_type=excluded.batch_type, title=excluded.title)
    statement = statement.on_conflict_do_update(
        index_elements=[Batch.source_system, Batch.source_id], set_=changes,
        where=or_(*(getattr(Batch, key).is_distinct_from(value) for key, value in changes.items())),
    ).returning(Batch.id)
    result = orm.execute_rows(cur, statement)
    if result:
        return int(result[0]["id"])
    # 冲突行已锁定，同值时 RETURNING 没有行。新语句也能看到刚提交的并发插入。
    row = orm.first(cur, Batch, Batch.source_system == source_system, Batch.source_id == source_id,
                    fields=[Batch.id])
    return int(row["id"])


def _lock_projection_batch(cur, batch_id: int) -> None:
    """Acquire the database writer lock for exactly one batch.

    Queue consumers and direct runtime updates use this same advisory lock.  A
    multi-batch caller must invoke it in ascending batch-id order; this is the
    lock-order contract that keeps two batch refreshes from deadlocking.
    """
    cur.execute("SELECT pg_advisory_xact_lock(%s)", (int(batch_id),))


def _effective_batch_status_counts(cur, batch_id: int) -> dict[str, int]:
    """Count one effective status per logical root task, including child retries."""
    batch = orm.first(cur, Batch, Batch.id == int(batch_id), fields=[Batch.batch_type])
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
        if orm.first(cur, Control, Control.batch_id == int(batch_id), fields=[Control.batch_id]):
            return
    batch_id = int(batch_id)
    _lock_projection_batch(cur, batch_id)
    found = orm.execute_rows(
        cur,
        select(
            Batch.status, Batch.skipped_count, Batch.queued_count, Batch.running_count,
            Batch.success_count, Batch.partial_count, Batch.failed_count, Batch.attention_count,
            Batch.stopped_count, Batch.cancelled_count, Batch.completed_at,
        ).where(Batch.id == batch_id).with_for_update(key_share=True),
    )
    if not found:
        return
    raw = found[0]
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
    elif queued:
        status = "queued"
    elif failed or attention or skipped:
        status = "partial_success" if success or partial else "failed"
    elif partial:
        status = "partial_success"
    elif success:
        status = "success"
    elif stopped or cancelled:
        status = "stopped"
    else:
        status = "queued"
    # 旧账号批次可能已有来源完成时间。仅在进入终态且来源未提供时间时取当前时间。
    completed_at = None
    if status in _common._TERMINAL_STATUSES:
        completed_at = raw["completed_at"]
        if completed_at is None and raw["status"] not in _common._TERMINAL_STATUSES:
            completed_at = _common._now()
    values = {
        'status': status, 'queued_count': queued, 'running_count': running, 'success_count': success,
        'partial_count': partial, 'failed_count': failed, 'attention_count': attention,
        'stopped_count': stopped, 'cancelled_count': cancelled, 'completed_at': completed_at,
    }
    if any(raw[key] != value for key, value in values.items()):
        orm.change(cur, Batch, values, Batch.id == batch_id)


def _refresh_batches(cur, batch_ids: Iterable[int] | None = None) -> None:
    """Refresh only selected batches; ``None`` is reserved for full reconcile."""
    if batch_ids is None:
        ids = [int(row["id"]) for row in orm.rows(cur, Batch, fields=[Batch.id], order=(Batch.id,))]
    else:
        ids = sorted({int(value) for value in batch_ids if value is not None})
    for batch_id in ids:
        _refresh_batch(cur, batch_id)
