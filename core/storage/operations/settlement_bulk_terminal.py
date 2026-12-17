"""在原终态事务内同步更新已锁账号链，并发布精确的持久投影事件。"""
from sqlalchemy import BigInteger, Boolean, Text, and_, case, cast, func, literal, null, or_, select, true, union_all, update
from sqlalchemy.dialects.postgresql import JSONB, insert

from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_bulk_models import OperationTargetRound as Target, OperationRunLink as Link
from core.storage.orm.operation_bulk_models import OperationProjectionOutbox as Outbox
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import OperationDependency as Dependency


def _read_statement(target_id):
    """两个独立分支保留原集合；不能将两组行直接连接而产生乘积。"""
    runs = select(literal('run').label('kind'), Run.id.label('id'), Run.status.label('status'),
        Run.started_at.is_not(None).label('started'), Run.result_summary.label('result_summary'),
        Link.relation.label('relation'), Link.execution_generation.label('generation'),
        cast(null(), Text).label('parent_run_id'),
    ).select_from(Link).join(Run, Run.id == Link.run_id).where(
        Link.target_round_id == target_id, Link.relation.in_(('owned_root', 'owned_child', 'owned_continuation')))
    dependencies = select(literal('dependency'), cast(null(), BigInteger), Dependency.status,
        cast(null(), Boolean), cast(null(), JSONB), cast(null(), Text), cast(null(), BigInteger),
        Dependency.payload['parent_run_id'].astext,
    ).select_from(Dependency).join(Task, and_(Task.source_system == Dependency.parent_source_system,
        or_(Task.source_id == Dependency.parent_source_id,
            and_(Dependency.parent_source_system == 'webui_runtime', cast(Task.id, Text) == Dependency.parent_source_id)),
    )).join(Link, and_(Link.task_id == Task.id, Link.target_round_id == target_id)).where(
        or_(Dependency.payload['parent_run_id'].astext.is_(None),
            Dependency.payload['parent_run_id'].astext == cast(Link.run_id_snapshot, Text)))
    # 依赖分支故意不添加 OWNED 过滤：旧入口会读取全部 link 的相关依赖。
    return union_all(runs, dependencies)


def _chain_change(target, rows):
    runs = [row for row in rows if row['kind'] == 'run']
    dependencies = [row for row in rows if row['kind'] == 'dependency']
    started = target['chain_started_at'] is not None or any(row['started'] or row['status'] in (
        'running', 'waiting', 'cancelling', 'settling', 'stopping') for row in runs)
    active = any(row['status'] in ('queued', 'running', 'waiting', 'cancelling', 'settling', 'stopping') for row in runs)
    pending = any(row['status'] in ('waiting', 'ready', 'running') for row in dependencies)
    roots = [row for row in runs if row['relation'] in ('owned_root', 'owned_continuation')]
    latest = max(roots, key=lambda row: row['generation']) if roots else None
    if latest and (latest.get('result_summary') or {}).get('awaiting_steps'):
        pending = pending or not any(row['status'] == 'completed'
            and row['parent_run_id'] == str(latest['id']) for row in dependencies)
    closed = (bool(runs) and not active and not pending) or target['admission_state'] in ('not_executed', 'cancelled')
    return started, closed, 'closed' if closed else 'started' if started else target['chain_state']


def _write_statement(target, change):
    started, closed, state = change
    changed = update(Target).where(Target.id == int(target['id']),
        Target.source_revision == int(target['source_revision']),
    ).values(source_revision=Target.source_revision + 1, chain_state=state,
        chain_started_at=case((literal(started), func.coalesce(Target.chain_started_at, func.now())),
                             else_=Target.chain_started_at),
        chain_closed_at=case((literal(closed), func.coalesce(Target.chain_closed_at, func.now())), else_=None),
    ).returning(Target.id.label('target_id'), Target.source_revision).cte('terminal_target_change')
    event_key = literal('bulk_target:target_round:') + cast(changed.c.target_id, Text) + literal(':') \
        + cast(changed.c.source_revision, Text) + literal(':fact_changed')
    event = insert(Outbox).from_select(
        ['event_key', 'consumer_kind', 'target_round_id', 'source_kind', 'source_id', 'source_revision', 'event_kind'],
        select(event_key, literal('bulk_target'), changed.c.target_id, literal('target_round'), changed.c.target_id,
               changed.c.source_revision, literal('fact_changed')),
    ).on_conflict_do_nothing(index_elements=[Outbox.event_key]).returning(
        Outbox.id.label('outbox_id'), Outbox.event_key, Outbox.consumer_kind, Outbox.target_round_id,
        Outbox.source_kind, Outbox.source_id, Outbox.source_revision.label('event_revision'), Outbox.event_kind,
    ).cte('terminal_target_outbox')
    return select(*changed.c, *event.c).select_from(changed.outerjoin(event, true()))


def _existing_event_statement(key):
    return select(Outbox.id.label('outbox_id'), Outbox.event_key, Outbox.consumer_kind, Outbox.target_round_id,
        Outbox.source_kind, Outbox.source_id, Outbox.source_revision.label('event_revision'), Outbox.event_kind,
    ).where(Outbox.event_key == key)


def _record_locked_terminal_change(connection, target):
    """仅由已锁 target 且首次窄终态成功的 receipt 事务调用。"""
    target_id, revision = int(target['id']), int(target['source_revision']) + 1
    rows = entities.rows(connection, _read_statement(target_id))
    result = entities.first(connection, _write_statement(target, _chain_change(target, rows)))
    if result is None or result['target_id'] != target_id or result['source_revision'] != revision:
        raise RuntimeError('受管终态缺少精确批量目标更新事实')
    expected = {'event_key': f'bulk_target:target_round:{target_id}:{revision}:fact_changed',
        'consumer_kind': 'bulk_target', 'target_round_id': target_id, 'source_kind': 'target_round',
        'source_id': target_id, 'event_revision': revision, 'event_kind': 'fact_changed'}
    event = result if result['outbox_id'] is not None else entities.first(
        connection, _existing_event_statement(expected['event_key']))
    if event is None or not event['outbox_id'] or any(event.get(key) != value for key, value in expected.items()):
        raise RuntimeError('受管终态缺少精确批量投影事件事实')
    return revision
