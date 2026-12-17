"""在终态写入后的新快照中集合刷新账号链和持久投影事件。"""
from collections import defaultdict

from sqlalchemy import BigInteger, Boolean, Text, and_, case, cast, func, literal, null, or_, select, union_all, update
from sqlalchemy.dialects.postgresql import JSONB, insert

from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_bulk_models import OperationTargetRound as Target, OperationRunLink as Link
from core.storage.orm.operation_bulk_models import OperationProjectionOutbox as Outbox
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import OperationDependency as Dependency


def _facts_statement(target_ids):
    runs = select(Link.target_round_id, literal('run').label('kind'), Run.id, Run.status,
        Run.started_at.is_not(None).label('started'), Run.result_summary, Link.relation,
        Link.execution_generation.label('generation'), cast(null(), Text).label('parent_run_id'),
    ).select_from(Link).join(Run, Run.id == Link.run_id).where(
        entities.any_values(Link.target_round_id, target_ids),
        Link.relation.in_(('owned_root', 'owned_child', 'owned_continuation')))
    dependencies = select(Link.target_round_id, literal('dependency'), cast(null(), BigInteger),
        Dependency.status, cast(null(), Boolean), cast(null(), JSONB), cast(null(), Text),
        cast(null(), BigInteger), Dependency.payload['parent_run_id'].astext,
    ).select_from(Dependency).join(Task, and_(Task.source_system == Dependency.parent_source_system,
        or_(Task.source_id == Dependency.parent_source_id,
            and_(Dependency.parent_source_system == 'webui_runtime', cast(Task.id, Text) == Dependency.parent_source_id)),
    )).join(Link, and_(Link.task_id == Task.id, entities.any_values(Link.target_round_id, target_ids))).where(
        or_(Dependency.payload['parent_run_id'].astext.is_(None),
            Dependency.payload['parent_run_id'].astext == cast(Link.run_id_snapshot, Text)))
    return union_all(runs, dependencies)


def _change(target, rows):
    from .bulk_common import ACTIVE_RUNS
    runs = [row for row in rows if row['kind'] == 'run']
    dependencies = [row for row in rows if row['kind'] == 'dependency']
    started = target['chain_started_at'] is not None or any(row['started'] or row['status'] in (
        'running', 'waiting', 'cancelling', 'settling', 'stopping') for row in runs)
    active = any(row['status'] in ACTIVE_RUNS for row in runs)
    pending = any(row['status'] in ('waiting', 'ready', 'running') for row in dependencies)
    roots = [row for row in runs if row['relation'] in ('owned_root', 'owned_continuation')]
    latest = max(roots, key=lambda row: row['generation']) if roots else None
    if latest and (latest.get('result_summary') or {}).get('awaiting_steps'):
        pending = pending or not any(row['status'] == 'completed'
            and row['parent_run_id'] == str(latest['id']) for row in dependencies)
    closed = (bool(runs) and not active and not pending) or target['admission_state'] in ('not_executed', 'cancelled')
    return dict(target_id=target['id'], revision=target['source_revision'],
        started=started, closed=closed, state='closed' if closed else 'started' if started else target['chain_state'])


def _write_statement(values):
    rows = entities.recordset(values, bigint='target_id revision', text='state', json_fields='started closed')
    source = select(*rows.c).cte('terminal_chain_inputs').prefix_with('MATERIALIZED')
    changed = update(Target).where(Target.id == source.c.target_id,
        Target.source_revision == source.c.revision,
    ).values(source_revision=Target.source_revision + 1, chain_state=source.c.state,
        chain_started_at=case((cast(source.c.started, Boolean), func.coalesce(Target.chain_started_at, func.now())),
                             else_=Target.chain_started_at),
        chain_closed_at=case((cast(source.c.closed, Boolean), func.coalesce(Target.chain_closed_at, func.now())), else_=None),
    ).returning(Target.id.label('target_id'), Target.source_revision).cte('terminal_chain_targets')
    event_key = literal('bulk_target:target_round:') + cast(changed.c.target_id, Text) + literal(':') \
        + cast(changed.c.source_revision, Text) + literal(':fact_changed')
    events = insert(Outbox).from_select(
        ['event_key', 'consumer_kind', 'target_round_id', 'source_kind', 'source_id', 'source_revision', 'event_kind'],
        select(event_key, literal('bulk_target'), changed.c.target_id, literal('target_round'), changed.c.target_id,
               changed.c.source_revision, literal('fact_changed')),
    ).on_conflict_do_nothing(index_elements=[Outbox.event_key]).returning(
        Outbox.id.label('outbox_id'), Outbox.event_key, Outbox.consumer_kind, Outbox.target_round_id,
        Outbox.source_kind, Outbox.source_id, Outbox.source_revision.label('event_revision'), Outbox.event_kind,
    ).cte('terminal_chain_events')
    return select(source.c.target_id.label('input_target'), changed.c.target_id,
        changed.c.source_revision, *events.c).select_from(source.outerjoin(changed,
        changed.c.target_id == source.c.target_id).outerjoin(events, events.c.target_round_id == changed.c.target_id))


def _existing_statement(keys):
    return select(Outbox.id.label('outbox_id'), Outbox.event_key, Outbox.consumer_kind, Outbox.target_round_id,
        Outbox.source_kind, Outbox.source_id, Outbox.source_revision.label('event_revision'), Outbox.event_kind,
    ).where(entities.any_values(Outbox.event_key, keys))


def _refresh_many(connection, targets):
    """targets 必须是本事务按升序持锁的快照；缺少任何必需写入则外事务回滚。"""
    if not 1 <= len(targets) <= 8 or len({row['id'] for row in targets}) != len(targets):
        raise ValueError('终态集合链更新必须包含一至八个唯一目标')
    ids = [row['id'] for row in targets]
    grouped = defaultdict(list)
    for row in entities.rows(connection, _facts_statement(ids)):
        grouped[row['target_round_id']].append(row)
    values = [_change(target, grouped[target['id']]) for target in targets]
    rows = entities.rows(connection, _write_statement(values))
    if len(rows) != len(targets) or len({row['input_target'] for row in rows}) != len(targets):
        raise RuntimeError('受管终态集合缺少唯一目标更新事实')
    expected = {row['id']: int(row['source_revision']) + 1 for row in targets}
    if any(row['input_target'] != row['target_id']
           or row['source_revision'] != expected[row['input_target']] for row in rows):
        raise RuntimeError('受管终态集合缺少精确目标更新事实')
    missing = [f"bulk_target:target_round:{row['target_id']}:{row['source_revision']}:fact_changed"
               for row in rows if row['outbox_id'] is None]
    existing = {row['event_key']: row for row in entities.rows(connection, _existing_statement(missing))} if missing else {}
    for row in rows:
        target, revision = row['target_id'], row['source_revision']
        key = f'bulk_target:target_round:{target}:{revision}:fact_changed'
        event = row if row['outbox_id'] is not None else existing.get(key)
        facts = dict(event_key=key, consumer_kind='bulk_target', target_round_id=target,
                     source_kind='target_round', source_id=target, event_revision=revision, event_kind='fact_changed')
        if event is None or not event['outbox_id'] or any(event.get(name) != value for name, value in facts.items()):
            raise RuntimeError('受管终态集合缺少精确投影事件事实')
    return expected
