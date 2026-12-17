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
from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.dialects.postgresql import insert

_PROJECTION_RETRY_BASE_SECONDS = 5
_PROJECTION_LEASE_TIMEOUT_SECONDS = 15 * 60


def _lock_existing_projection_queue(cur, batch_id: int) -> dict:
    """已存在的批次先锁投影队列，首次入队也必须在锁批次前取得唯一键。"""
    batch_id = int(batch_id)
    row = orm.first(cur, Queue, Queue.batch_id == batch_id, fields=[Queue.id], lock=True)
    if row:
        return row
    statement = insert(Queue).values(batch_id=batch_id).on_conflict_do_nothing(
        index_elements=[Queue.batch_id]
    ).returning(Queue.id)
    inserted = orm.execute_rows(cur, statement)
    if inserted:
        return inserted[0]
    # 冲突方提交后，用新语句的快照锁住它创建的行。
    row = orm.first(cur, Queue, Queue.batch_id == batch_id, fields=[Queue.id], lock=True)
    if not row:
        raise LookupError(f"投影队列记录不存在，批次 {batch_id}")
    return row


def _projection_backoff(attempts: int) -> int:
    """只按连续失败次数退避。5 秒翻倍 8 次即超过 15 分钟上限。"""
    exponent = min(8, max(0, int(attempts) - 1))
    return min(15 * 60, _PROJECTION_RETRY_BASE_SECONDS * (2 ** exponent))


def _source_version(value: str | None) -> int | None:
    """来源待办的递增主键才可提前唤醒失败队列。缺失或非法输入沿用原退避。"""
    text = str(value or "").strip()
    if not (0 < len(text) <= 19 and text.isascii() and text.isdecimal()):
        return None
    version = int(text)
    return version if 0 < version < 2 ** 63 else None


def _enqueue_batch_projection_cur(
    cur,
    batch_id: int,
    *,
    reason: str = "event",
    source_system: str = "",
    source_id: str = "",
    source_version: str | None = None,
    requested_at: Any = None,
) -> dict:
    batch_id = int(batch_id)
    # 到期判断使用数据库时钟。跨进程时差不能延迟刚提交的请求或令租约提前过期。
    requested = requested_at or func.statement_timestamp()
    if not orm.first(cur, Batch, Batch.id == batch_id, fields=[Batch.id]):
        raise LookupError(f'投影批次不存在: {batch_id}')
    # queue row is the first lock in the worker path; an event arriving while a
    # writer is running marks the row dirty so the writer runs once more.
    statement = insert(Queue).values(
        batch_id=batch_id, reason=_common._text(reason, 120), source_system=_common._text(source_system, 120),
        source_id=_common._text(source_id, 240), source_version=_source_version(source_version),
        status='queued', requested_at=requested, available_at=requested)
    excluded = statement.excluded
    # 注册与旧账号任务共用待办序列，同一批次的最大版本不随来源切换而重置。
    newer = and_(excluded.source_version.is_not(None),
                 or_(Queue.source_version.is_(None), excluded.source_version > Queue.source_version))
    preserve_full = and_(
        excluded.reason == 'registration_job_updated', Queue.reason != 'registration_job_updated',
        Queue.status.in_(('queued', 'failed', 'running')),
    )
    statement = statement.on_conflict_do_update(index_elements=[Queue.batch_id], set_={
        **{key: case((preserve_full, getattr(Queue, key)), else_=getattr(excluded, key))
           for key in ('reason', 'source_system', 'source_id')},
        'source_version': func.greatest(Queue.source_version, excluded.source_version),
        'requested_at': case((Queue.status == 'succeeded', excluded.requested_at),
                             else_=func.least(Queue.requested_at, excluded.requested_at)),
        'dirty_requested_at': case((Queue.status == 'running',
                                    func.least(Queue.dirty_requested_at, excluded.requested_at))),
        'status': case((Queue.status == 'running', 'running'), else_='queued'),
        'dirty': case((Queue.status == 'running', True), else_=False),
        'available_at': case((Queue.status == 'running', Queue.available_at),
                             (Queue.status == 'queued', func.least(Queue.available_at, excluded.available_at)),
                             else_=excluded.available_at),
        'completed_at': case((Queue.status == 'running', Queue.completed_at), else_=None),
        'last_error': case((Queue.status == 'running', Queue.last_error), else_=None), 'updated_at': func.statement_timestamp(),
    }, where=or_(Queue.status != 'failed', newer)).returning(*columns(Queue))
    result = orm.execute_rows(cur, statement)
    if not result:
        # 冲突条件未满足时，PostgreSQL 仍持有原行锁，但 RETURNING 不包含该行。
        return _common._row(orm.first(cur, Queue, Queue.batch_id == batch_id)) or {}
    queue_row = result[0]
    changes = {
        'projection_status': case((Batch.projection_status == 'running', 'running'), else_='queued'),
        'projection_requested_at': queue_row['requested_at'], 'projection_next_retry_at': None,
        'projection_error': case((Batch.projection_status == 'running', Batch.projection_error), else_=None),
    }
    orm.change(cur, Batch, changes, Batch.id == batch_id,
               or_(*(getattr(Batch, key).is_distinct_from(value) for key, value in changes.items())))
    return _common._row(queue_row) or {}


def enqueue_batch_projection(
    batch_id: int,
    *,
    reason: str = "event",
    source_system: str = "",
    source_id: str = "",
    source_version: str | None = None,
    requested_at: Any = None,
) -> dict:
    """Persist one coalesced projection request for a specific batch."""
    _schema.init_operation_schema()
    with _common._connect() as conn, conn.cursor() as cur:
        return _enqueue_batch_projection_cur(
            cur, int(batch_id), reason=reason, source_system=source_system,
            source_id=source_id, source_version=source_version, requested_at=requested_at,
        )


def _claim_projection_cur(cur, *, worker_id: str) -> dict | None:
    # 只回收本次领取的一行。未选中的过期队列留给并发消费者，避免先写锁整批。
    lease = timedelta(seconds=_PROJECTION_LEASE_TIMEOUT_SECONDS)
    started = func.coalesce(Queue.started_at, Queue.updated_at, Queue.requested_at)
    expired = and_(Queue.status == 'running', started < func.now() - lease)
    ready = and_(Queue.status.in_(('queued', 'failed')), Queue.available_at <= func.now())
    due_at = case((Queue.status == 'running', started + lease), else_=Queue.available_at)
    found = orm.execute_rows(
        cur,
        select(*columns(Queue), Batch.batch_uuid,
               Batch.source_system.label('batch_source_system'), Batch.source_id.label('batch_source_id'))
        .join(Batch, Batch.id == Queue.batch_id)
        .where(or_(ready, expired))
        .order_by(due_at, Queue.id)
        .with_for_update(of=[Queue, Batch], skip_locked=True)
        .limit(1),
    )
    if not found:
        return None
    row = found[0]
    batch_id = int(row["batch_id"])
    now = func.statement_timestamp()
    attempts = int(row.get("attempts") or 0) + 1
    claimed = orm.change(cur, Queue, {
        'status': 'running', 'attempts': attempts, 'started_at': now, 'worker_id': _common._text(worker_id, 160),
        'updated_at': now, 'last_error': None,
    }, Queue.id == int(row['id']), returning=True)
    orm.change(cur, Batch, {'projection_status': 'running', 'projection_started_at': claimed['started_at'],
                          'projection_attempts': attempts, 'projection_next_retry_at': None}, Batch.id == batch_id)
    claimed.update({"batch_uuid": row.get("batch_uuid"), "batch_source_system": row.get("batch_source_system"), "batch_source_id": row.get("batch_source_id")})
    return _common._row(claimed) or {}


def claim_projection(*, worker_id: str | None = None) -> dict | None:
    """Atomically claim one due batch; concurrent workers skip locked rows."""
    _schema.init_operation_schema()
    identifier = str(worker_id or f"pid-{os.getpid()}-thread-{threading.get_ident()}")
    from core.storage.operations.projection_requests import merge_requests

    with _common._connect() as conn, conn.cursor() as cur:
        if not merge_requests(cur):
            return _claim_projection_cur(cur, worker_id=identifier)
    # 已合并的队列先提交，领取不同批次时不再持有上一个批次的锁。
    with _common._connect() as conn, conn.cursor() as cur:
        return _claim_projection_cur(cur, worker_id=identifier)


def _claim_conditions(claimed: dict) -> tuple:
    return (
        Queue.id == int(claimed["id"]), Queue.batch_id == int(claimed["batch_id"]),
        Queue.status == "running", Queue.attempts == int(claimed["attempts"]),
        Queue.worker_id == claimed["worker_id"],
    )


def _projection_claim_current(cur, claimed: dict) -> bool:
    """分段投影前检查代次，此处不持有阻塞事件入队的队列锁。"""
    return orm.first(cur, Queue, *_claim_conditions(claimed), fields=[Queue.id]) is not None


def _fence_projection_claim(cur, claimed: dict) -> bool:
    """段末只锁队列直至事务提交。锁冲突交由外层回滚，避免反向等待同步写者。"""
    lease = timedelta(seconds=_PROJECTION_LEASE_TIMEOUT_SECONDS)
    statement = select(Queue.id).where(
        *_claim_conditions(claimed), Queue.started_at > func.clock_timestamp() - lease,
    ).with_for_update(of=Queue, nowait=True)
    return bool(orm.execute_rows(cur, statement))


def _lock_claim(cur, claimed: dict) -> dict | None:
    """锁住本次领取。即使 worker 名称复用，旧代次也不能覆盖新写者或 dirty。"""
    row = orm.first(cur, Queue, *_claim_conditions(claimed), lock=True)
    batch_id = int(claimed["batch_id"])
    if row and not orm.first(cur, Batch, Batch.id == batch_id, fields=[Batch.id], lock=True):
        raise LookupError(f"投影批次不存在: {batch_id}")
    return row


def _complete_projection(claimed: dict) -> dict | None:
    with _common._connect() as conn, conn.cursor() as cur:
        queue_row = _lock_claim(cur, claimed)
        if not queue_row:
            return None
        now = func.statement_timestamp()
        dirty = bool(queue_row.get('dirty'))
        requested_at = queue_row['dirty_requested_at'] or queue_row['requested_at']
        updated_queue = orm.change(cur, Queue, {
            'status': 'queued' if dirty else 'succeeded', 'dirty': False,
            'consecutive_failures': 0, 'requested_at': requested_at, 'dirty_requested_at': None,
            **({'available_at': now} if dirty else {}), 'completed_at': None if dirty else now,
            'worker_id': None, 'updated_at': now,
        }, Queue.id == queue_row['id'], returning=True)
        orm.change(cur, Batch, {'projection_status': 'queued' if dirty else 'succeeded',
            'projection_requested_at': requested_at,
            'projection_updated_at': updated_queue['updated_at'], 'projection_next_retry_at': None, 'projection_error': None},
            Batch.id == queue_row['batch_id'])
        return _common._row(updated_queue) or {}


def _fail_projection(claimed: dict, error: BaseException) -> dict | None:
    with _common._connect() as conn, conn.cursor() as cur:
        queue_row = _lock_claim(cur, claimed)
        if not queue_row:
            return None
        failures = int(queue_row['consecutive_failures']) + 1
        now = func.statement_timestamp()
        retry_at = now + timedelta(seconds=_projection_backoff(failures))
        message = _common._text(f"{type(error).__name__}: {error}", 1000)
        updated_queue = orm.change(cur, Queue, {
            'status': 'failed', 'dirty': False, 'available_at': retry_at, 'worker_id': None,
            'consecutive_failures': failures, 'dirty_requested_at': None,
            'last_error': message, 'updated_at': now,
        }, Queue.id == queue_row['id'], returning=True)
        orm.change(cur, Batch, {'projection_status': 'failed', 'projection_updated_at': updated_queue['updated_at'],
            'projection_next_retry_at': updated_queue['available_at'], 'projection_error': message}, Batch.id == queue_row['batch_id'])
        return _common._row(updated_queue) or {}
