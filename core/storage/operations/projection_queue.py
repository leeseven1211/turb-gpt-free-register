"""持久投影队列的入队、领取、完成与失败重试。"""
from __future__ import annotations

import os
import threading
from datetime import timedelta
from typing import Any

from core.storage.operations import common as _common
from core.storage.operations import schema as _schema
from core.storage.operations import projection_orm as orm
from core.storage.orm.operation_entities import OperationBatch as Batch
from core.storage.orm.projection_entities import OperationProjectionQueue as Queue
from core.storage.orm.operation_commands import columns
from sqlalchemy import case, func
from sqlalchemy.dialects.postgresql import insert

_PROJECTION_RETRY_BASE_SECONDS = 5.0
_PROJECTION_LEASE_TIMEOUT_SECONDS = 15 * 60


def _lock_existing_projection_queue(cur, batch_id: int) -> dict | None:
    """Lock an existing queue row before touching its operation batch.

    Projection workers always lock queue rows before batch rows. Compatibility
    writers must follow the same order when a batch has already been queued;
    a new batch has no visible queue row and is safe to create in this
    transaction before enqueueing it.
    """
    # 此处是投影锁序契约的窄操作，保留历史游标替身和同一 SQL。
    cur.execute(
        f"SELECT id FROM {_common._table('operation_projection_queue')} WHERE batch_id=%s FOR UPDATE",
        (int(batch_id),),
    )
    row = cur.fetchone()
    return dict(row) if row else None


def _projection_backoff(attempts: int) -> int:
    """Bounded exponential delay for a failed batch projection."""
    return min(15 * 60, max(1, int(_PROJECTION_RETRY_BASE_SECONDS * (2 ** max(0, int(attempts) - 1)))))


def _enqueue_batch_projection_cur(
    cur,
    batch_id: int,
    *,
    reason: str = "event",
    source_system: str = "",
    source_id: str = "",
    requested_at: Any = None,
) -> dict:
    batch_id = int(batch_id)
    requested = requested_at or _common._now()
    if not orm.first(cur, Batch, Batch.id == batch_id, fields=[Batch.id]):
        raise LookupError(f'投影批次不存在: {batch_id}')
    # queue row is the first lock in the worker path; an event arriving while a
    # writer is running marks the row dirty so the writer runs once more.
    statement = insert(Queue).values(
        batch_id=batch_id, reason=_common._text(reason, 120), source_system=_common._text(source_system, 120),
        source_id=_common._text(source_id, 240), status='queued', requested_at=requested, available_at=requested)
    excluded = statement.excluded
    statement = statement.on_conflict_do_update(index_elements=[Queue.batch_id], set_={
        **{key: getattr(excluded, key) for key in ('reason', 'source_system', 'source_id', 'requested_at')},
        'status': case((Queue.status == 'running', 'running'), else_='queued'),
        'dirty': case((Queue.status == 'running', True), else_=False),
        'available_at': case((Queue.status == 'running', Queue.available_at), else_=excluded.available_at),
        'completed_at': case((Queue.status == 'running', Queue.completed_at), else_=None),
        'last_error': case((Queue.status == 'running', Queue.last_error), else_=None), 'updated_at': func.now(),
    }).returning(*columns(Queue))
    queue_row = orm.execute_rows(cur, statement)[0]
    orm.change(cur, Batch, {
        'projection_status': case((Batch.projection_status == 'running', 'running'), else_='queued'),
        'projection_requested_at': requested, 'projection_next_retry_at': None,
        'projection_error': case((Batch.projection_status == 'running', Batch.projection_error), else_=None),
    }, Batch.id == batch_id)
    return _common._row(queue_row) or {}


def enqueue_batch_projection(
    batch_id: int,
    *,
    reason: str = "event",
    source_system: str = "",
    source_id: str = "",
    requested_at: Any = None,
) -> dict:
    """Persist one coalesced projection request for a specific batch."""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        return _enqueue_batch_projection_cur(
            cur, int(batch_id), reason=reason, source_system=source_system,
            source_id=source_id, requested_at=requested_at,
        )


def _claim_projection_cur(cur, *, worker_id: str) -> dict | None:
    # Fixed lock order: projection_queue row -> operation_batches row.
    # A process crash can leave a queue row in ``running`` forever.  Reclassify
    # only expired leases before claiming so a later worker can retry it.
    cur.execute(
        f"""
        UPDATE {_common._table('operation_projection_queue')}
        SET status='failed', available_at=now(), worker_id=NULL,
            last_error=COALESCE(last_error, 'projection worker lease expired'), updated_at=now()
        WHERE status='running'
          AND started_at IS NOT NULL
          AND started_at < now() - (%s * interval '1 second')
        """,
        (_PROJECTION_LEASE_TIMEOUT_SECONDS,),
    )
    cur.execute(
        f"""
        SELECT q.*, b.batch_uuid, b.source_system AS batch_source_system,
               b.source_id AS batch_source_id
        FROM {_common._table('operation_projection_queue')} q
        JOIN {_common._table('operation_batches')} b ON b.id=q.batch_id
        WHERE q.status IN ('queued','failed')
          AND q.available_at <= now()
        ORDER BY q.batch_id, q.id
        FOR UPDATE OF q SKIP LOCKED
        LIMIT 1
        """
    )
    found = cur.fetchone()
    if not found:
        return None
    row = dict(found)
    batch_id = int(row["batch_id"])
    cur.execute(
        f"SELECT id FROM {_common._table('operation_batches')} WHERE id=%s FOR UPDATE",
        (batch_id,),
    )
    if not cur.fetchone():
        return None
    now = _common._now()
    attempts = int(row.get("attempts") or 0) + 1
    claimed = orm.change(cur, Queue, {
        'status': 'running', 'attempts': attempts, 'started_at': now, 'worker_id': _common._text(worker_id, 160),
        'updated_at': now, 'last_error': None,
    }, Queue.id == int(row['id']), returning=True)
    orm.change(cur, Batch, {'projection_status': 'running', 'projection_started_at': now,
                          'projection_attempts': attempts, 'projection_next_retry_at': None}, Batch.id == batch_id)
    claimed.update({"batch_uuid": row.get("batch_uuid"), "batch_source_system": row.get("batch_source_system"), "batch_source_id": row.get("batch_source_id")})
    return _common._row(claimed) or {}


def claim_projection(*, worker_id: str | None = None) -> dict | None:
    """Atomically claim one due batch; concurrent workers skip locked rows."""
    _schema.init_operation_schema()
    identifier = str(worker_id or f"pid-{os.getpid()}-thread-{threading.get_ident()}")
    with _common._connect() as conn, conn.cursor() as cur:
        return _claim_projection_cur(cur, worker_id=identifier)


def _complete_projection(batch_id: int, queue_id: int) -> dict:
    with _common._connect() as conn, conn.cursor() as cur:
        # Completion uses the same queue -> batch lock order as claim/failure.
        cur.execute(
            f"SELECT * FROM {_common._table('operation_projection_queue')} WHERE id=%s FOR UPDATE",
            (int(queue_id),),
        )
        queue_row = cur.fetchone()
        if not queue_row:
            raise LookupError(f"投影队列记录不存在: {queue_id}")
        cur.execute(
            f"SELECT id FROM {_common._table('operation_batches')} WHERE id=%s FOR UPDATE",
            (int(batch_id),),
        )
        if not cur.fetchone():
            raise LookupError(f"投影批次不存在: {batch_id}")
        now = _common._now()
        dirty = bool(queue_row.get('dirty'))
        updated_queue = orm.change(cur, Queue, {
            'status': 'queued' if dirty else 'succeeded', 'dirty': False,
            **({'available_at': now} if dirty else {}), 'completed_at': None if dirty else now,
            'worker_id': None, 'updated_at': now,
        }, Queue.id == int(queue_id), returning=True)
        orm.change(cur, Batch, {'projection_status': 'queued' if dirty else 'succeeded',
            'projection_updated_at': now, 'projection_next_retry_at': None, 'projection_error': None},
            Batch.id == int(batch_id))
        return _common._row(updated_queue) or {}


def _fail_projection(batch_id: int, queue_id: int, error: BaseException) -> dict:
    with _common._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {_common._table('operation_projection_queue')} WHERE id=%s FOR UPDATE",
            (int(queue_id),),
        )
        queue_row = cur.fetchone()
        if not queue_row:
            raise LookupError(f"投影队列记录不存在: {queue_id}")
        cur.execute(
            f"SELECT id FROM {_common._table('operation_batches')} WHERE id=%s FOR UPDATE",
            (int(batch_id),),
        )
        if not cur.fetchone():
            raise LookupError(f"投影批次不存在: {batch_id}")
        attempts = int(queue_row.get("attempts") or 1)
        now = _common._now()
        retry_at = now + timedelta(seconds=_projection_backoff(attempts))
        message = _common._text(f"{type(error).__name__}: {error}", 1000)
        updated_queue = orm.change(cur, Queue, {
            'status': 'failed', 'dirty': False, 'available_at': retry_at, 'worker_id': None,
            'last_error': message, 'updated_at': now,
        }, Queue.id == int(queue_id), returning=True)
        orm.change(cur, Batch, {'projection_status': 'failed', 'projection_updated_at': now,
            'projection_next_retry_at': retry_at, 'projection_error': message}, Batch.id == int(batch_id))
        return _common._row(updated_queue) or {}
