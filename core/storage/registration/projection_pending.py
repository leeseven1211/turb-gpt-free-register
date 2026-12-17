"""投影来源的持久待办。来源提交后才投影，确认只针对已提交的具体版本。"""
from __future__ import annotations

from contextlib import nullcontext
from datetime import timedelta

from sqlalchemy import delete, func, insert, literal, or_, select, tuple_, update
from sqlalchemy.orm import Session

from core.operations.run_log_redaction import redact_text
from core.storage import registration
from core.storage.orm.operation_entities import _entity
from core.storage.orm.runtime_access import any_values, columns, recordset
from core.storage.orm.session import orm_session

Pending = _entity(
    'RegistrationProjectionPending', 'registration_projection_pending',
    text='kind', bigint='source_id generation attempts', json='payload',
    dates='created_at available_at leased_until',
)
_TRANSITION_FIELDS = (
    'state', 'transition_id', 'step_instance_id', 'route_attempt_no', 'occurred_at',
    'started_at', 'completed_at', 'event_time_known', 'evidence', 'detail',
)


def _session(conn):
    return nullcontext(conn) if isinstance(conn, Session) else orm_session(conn)


def _step(item):
    step = item['transition']
    # 来源只保留重建事件的标量，不能携带账号快照、历史转换或原始响应。
    transition = {}
    for key in _TRANSITION_FIELDS:
        if key not in step:
            continue
        value = step[key]
        if isinstance(value, str):
            transition[key] = redact_text(value, limit=None)
        elif value is None or isinstance(value, (int, float, bool)):
            transition[key] = value
    return {'stage': str(item['stage']), 'transition': transition}


def _payload(kind, payload):
    if kind != 'job' or not payload:
        return {}
    if 'transitions' in payload:
        return {'transitions': [_step(item) for item in payload['transitions']]}
    if 'stage' in payload and 'transition' in payload:
        return _step(payload)
    return {'metadata': True} if payload.get('metadata') is True else {}


def _available(kind, *, available_now: bool = False):
    return func.now() if available_now or kind == 'fact' else func.now() + timedelta(seconds=5)


def enqueue(conn, kind: str, source_id: int, payload: dict | None = None, *, available_now: bool = False) -> int:
    """在已有事务内追加一条来源变更，返回不可复用的版本。"""
    statement = insert(Pending).values(
        kind=kind,
        source_id=int(source_id),
        payload=_payload(kind, payload),
        available_at=_available(kind, available_now=available_now),
    ).returning(Pending.id)
    with _session(conn) as session:
        return int(session.scalar(statement))


def enqueue_many(conn, kind: str, source_ids) -> list[int]:
    """取消和启动恢复等整批来源使用一次集合写入，按输入顺序分配版本。"""
    items = [{'source': int(value), 'position': idx} for idx, value in enumerate(source_ids)]
    if not items:
        return []
    source = recordset(items, bigint='source position')
    statement = insert(Pending).from_select(
        ['kind', 'source_id', 'available_at'],
        select(literal(kind), source.c.source, _available(kind)).order_by(source.c.position),
    ).returning(Pending.id)
    with _session(conn) as session:
        return sorted(session.scalars(statement))


def list_job_pending(conn, job_id: int) -> list[dict]:
    return list_source_pending(conn, 'job', job_id)


def list_source_pending(conn, kind: str, source_id: int) -> list[dict]:
    """只读取指定来源的未确认版本，供投影保持新请求和失败退避的关系。"""
    statement = select(*columns(Pending)).where(
        Pending.kind == kind, Pending.source_id == int(source_id),
    ).order_by(Pending.id)
    with _session(conn) as session:
        return [dict(row) for row in session.execute(statement).mappings()]


def ack(conn, ids: list[int]) -> None:
    """即时投影成功只确认本次看到的来源行，不按来源 ID 或最大版本范围删除。"""
    if not ids:
        return
    with _session(conn) as session:
        session.execute(delete(Pending).where(any_values(Pending.id, list(ids))),
                        execution_options={'synchronize_session': False})


def claim(*, limit: int = 100) -> list[dict]:
    """短事务领取到期行。崩溃后允许其他执行者接管过期租约。"""
    if limit <= 0:
        return []
    registration.init()
    due = select(Pending.id).where(
        Pending.available_at <= func.now(),
        or_(Pending.leased_until.is_(None), Pending.leased_until <= func.now()),
    ).order_by(Pending.available_at, Pending.id).limit(int(limit)).with_for_update(skip_locked=True)
    statement = update(Pending).where(Pending.id.in_(due)).values(
        generation=Pending.generation + 1, attempts=Pending.attempts + 1,
        leased_until=func.now() + timedelta(minutes=15),
    ).returning(*columns(Pending)).execution_options(synchronize_session=False)
    with registration._connect() as conn, orm_session(conn) as session:
        claimed = [dict(row) for row in session.execute(statement).mappings()]
    return sorted(claimed, key=lambda row: (row['available_at'], row['id']))


def _owned(keys):
    owners = recordset(keys, bigint='id generation')
    return (tuple_(Pending.id, Pending.generation).in_(select(owners.c.id, owners.c.generation))
            & (Pending.leased_until > func.clock_timestamp()))


def owns(conn, rows: list[dict]) -> bool:
    """目的写入事务结束前锁定全部领取行，锁冲突由调用方整笔回滚。"""
    if not rows:
        return False
    keys = [{'id': row['id'], 'generation': row['generation']} for row in rows]
    statement = select(Pending.id).where(_owned(keys)).order_by(Pending.id).with_for_update(nowait=True)
    with _session(conn) as session:
        return len(session.scalars(statement).all()) == len(keys)


def status() -> dict:
    """只统计已初始化的业务域，不读取载荷，不触发初始化。"""
    statement = select(
        func.count(Pending.id).label('total'),
        func.min(Pending.created_at).label('oldest_created_at'),
        func.count().filter(Pending.leased_until > func.now()).label('claimed'),
        func.count().filter(
            Pending.attempts > 0, or_(Pending.leased_until.is_(None), Pending.leased_until <= func.now()),
        ).label('retrying'),
    )
    with registration._connect() as conn, orm_session(conn) as session:
        result = dict(session.execute(statement).mappings().one())
    oldest = result['oldest_created_at']
    result['oldest_created_at'] = oldest.isoformat() if oldest else None
    return result


def settle(rows: list[dict], done: set[int]) -> None:
    """代次和租约仍有效时才确认。失败从五秒起指数退避，最长十五分钟。"""
    if not rows:
        return
    success, retry = [], []
    for row in rows:
        target = success if row['id'] in done else retry
        target.append({'id': row['id'], 'generation': row['generation']})
    options = {'synchronize_session': False}
    with registration._connect() as conn, orm_session(conn) as session:
        if success:
            session.execute(delete(Pending).where(_owned(success)), execution_options=options)
        if retry:
            delay = func.least(900, 5 * func.power(2, func.least(8, Pending.attempts - 1)))
            retry_at = func.now() + timedelta(seconds=1) * delay
            session.execute(update(Pending).where(_owned(retry)).values(
                leased_until=None, available_at=retry_at,
            ), execution_options=options)
