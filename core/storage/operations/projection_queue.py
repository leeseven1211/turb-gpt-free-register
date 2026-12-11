"""持久投影队列的入队、领取、完成与失败重试。"""
from __future__ import annotations

import os
import threading
from datetime import timedelta
from typing import Any

from core.storage.operations import common as _common
from core.storage.operations import schema as _schema

_PROJECTION_RETRY_BASE_SECONDS = 5.0
_PROJECTION_LEASE_TIMEOUT_SECONDS = 15 * 60


def _lock_existing_projection_queue(cur, batch_id: int) -> dict | None:
    """Lock an existing queue row before touching its operation batch.

    Projection workers always lock queue rows before batch rows. Compatibility
    writers must follow the same order when a batch has already been queued;
    a new batch has no visible queue row and is safe to create in this
    transaction before enqueueing it.
    """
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
    cur.execute(
        f"SELECT id FROM {_common._table('operation_batches')} WHERE id=%s",
        (batch_id,),
    )
    if not cur.fetchone():
        raise LookupError(f"投影批次不存在: {batch_id}")
    # queue row is the first lock in the worker path; an event arriving while a
    # writer is running marks the row dirty so the writer runs once more.
    cur.execute(
        f"""
        INSERT INTO {_common._table('operation_projection_queue')} AS queue (
            batch_id, reason, source_system, source_id, status, requested_at, available_at
        ) VALUES (%s,%s,%s,%s,'queued',%s,%s)
        ON CONFLICT (batch_id) DO UPDATE SET
            reason=EXCLUDED.reason,
            source_system=EXCLUDED.source_system,
            source_id=EXCLUDED.source_id,
            requested_at=EXCLUDED.requested_at,
            status=CASE WHEN queue.status='running'
                        THEN 'running' ELSE 'queued' END,
            dirty=CASE WHEN queue.status='running'
                       THEN TRUE ELSE FALSE END,
            available_at=CASE WHEN queue.status='running'
                              THEN queue.available_at ELSE EXCLUDED.available_at END,
            completed_at=CASE WHEN queue.status='running'
                              THEN queue.completed_at ELSE NULL END,
            last_error=CASE WHEN queue.status='running'
                            THEN queue.last_error ELSE NULL END,
            updated_at=now()
        RETURNING *
        """,
        (
            batch_id, _common._text(reason, 120), _common._text(source_system, 120), _common._text(source_id, 240),
            requested, requested,
        ),
    )
    queue_row = dict(cur.fetchone())
    cur.execute(
        f"""
        UPDATE {_common._table('operation_batches')}
        SET projection_status=CASE WHEN projection_status='running' THEN 'running' ELSE 'queued' END,
            projection_requested_at=%s,
            projection_next_retry_at=NULL,
            projection_error=CASE WHEN projection_status='running' THEN projection_error ELSE NULL END
        WHERE id=%s
        """,
        (requested, batch_id),
    )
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
    cur.execute(
        f"""
        UPDATE {_common._table('operation_projection_queue')}
        SET status='running', attempts=%s, started_at=%s, worker_id=%s,
            updated_at=%s, last_error=NULL
        WHERE id=%s
        RETURNING *
        """,
        (attempts, now, _common._text(worker_id, 160), now, int(row["id"])),
    )
    claimed = dict(cur.fetchone())
    cur.execute(
        f"""
        UPDATE {_common._table('operation_batches')}
        SET projection_status='running', projection_started_at=%s,
            projection_attempts=%s, projection_next_retry_at=NULL
        WHERE id=%s
        """,
        (now, attempts, batch_id),
    )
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
        if bool(queue_row.get("dirty")):
            cur.execute(
                f"""
                UPDATE {_common._table('operation_projection_queue')}
                SET status='queued', dirty=FALSE, available_at=%s,
                    completed_at=NULL, worker_id=NULL, updated_at=%s
                WHERE id=%s RETURNING *
                """,
                (now, now, int(queue_id)),
            )
            updated_queue = dict(cur.fetchone())
            cur.execute(
                f"""
                UPDATE {_common._table('operation_batches')}
                SET projection_status='queued', projection_updated_at=%s,
                    projection_next_retry_at=NULL, projection_error=NULL
                WHERE id=%s
                """,
                (now, int(batch_id)),
            )
        else:
            cur.execute(
                f"""
                UPDATE {_common._table('operation_projection_queue')}
                SET status='succeeded', dirty=FALSE, completed_at=%s,
                    worker_id=NULL, updated_at=%s
                WHERE id=%s RETURNING *
                """,
                (now, now, int(queue_id)),
            )
            updated_queue = dict(cur.fetchone())
            cur.execute(
                f"""
                UPDATE {_common._table('operation_batches')}
                SET projection_status='succeeded', projection_updated_at=%s,
                    projection_next_retry_at=NULL, projection_error=NULL
                WHERE id=%s
                """,
                (now, int(batch_id)),
            )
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
        cur.execute(
            f"""
            UPDATE {_common._table('operation_projection_queue')}
            SET status='failed', dirty=FALSE, available_at=%s, worker_id=NULL,
                last_error=%s, updated_at=%s
            WHERE id=%s RETURNING *
            """,
            (retry_at, message, now, int(queue_id)),
        )
        updated_queue = dict(cur.fetchone())
        cur.execute(
            f"""
            UPDATE {_common._table('operation_batches')}
            SET projection_status='failed', projection_updated_at=%s,
                projection_next_retry_at=%s, projection_error=%s
            WHERE id=%s
            """,
            (now, retry_at, message, int(batch_id)),
        )
        return _common._row(updated_queue) or {}
