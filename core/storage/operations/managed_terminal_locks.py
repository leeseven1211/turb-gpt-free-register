"""正常受管终态的有界集合锁；回执和租约在分层取锁后重新读取。"""
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass

from sqlalchemy import func, select

from core.storage import records
from core.storage.operations import common
from core.storage.operations.settlement_managed_lock import _request_matches
from core.storage.operations.settlement_terminal_write import _eligible
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_bulk_models import OperationRunLink as Link, OperationTargetRound as Target
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease
from core.storage.orm.record_entities import record_model


class _Fallback(Exception):
    """调用方必须回滚整个准备保存点，再把未写候选交回原入口。"""


@dataclass(frozen=True)
class _LockedTerminal:
    intent: object
    origin: Mapping
    permit: dict
    target: dict
    run: dict


_OWNED = ('owned_root', 'owned_child', 'owned_continuation')
_LOCATED = ('id', 'run_uuid', 'execution_id', 'task_id', 'account_id', 'resource_family',
            '_target_id', '_link_id', '_link_task', '_link_snapshot', '_batch_id')


def _unique(rows, key):
    result = {}
    for row in rows:
        identity = row[key]
        if identity in result:
            raise _Fallback()
        result[identity] = row
    return result


def _located(conn, run_ids, *, lock=False):
    statement = select(*entities.columns(Run), Link.id.label('_link_id'),
        Link.target_round_id.label('_target_id'), Link.task_id.label('_link_task'),
        Link.run_id_snapshot.label('_link_snapshot'), Target.batch_id.label('_batch_id'),
        func.current_setting('transaction_isolation').label('_isolation'),
    ).select_from(Run).outerjoin(Link, (Link.run_id == Run.id) & Link.relation.in_(_OWNED)) \
        .outerjoin(Target, Target.id == Link.target_round_id) \
        .where(entities.any_values(Run.id, sorted(run_ids))).order_by(Run.id)
    if lock:
        statement = statement.with_for_update(of=Run, skip_locked=True)
    return _unique(entities.rows(conn, statement), 'id')


def _rows(conn, model, ids, *, permit_schema=None):
    key = Permit.permit_id if model is Permit else model.id
    statement = select(*entities.columns(model)).where(entities.any_values(key, sorted(ids))).order_by(key) \
        .with_for_update(of=model, read=model is Permit, skip_locked=True)
    options = {'permit_schema': permit_schema} if permit_schema is not None else {}
    rows = entities.rows(conn, statement, **options)
    found = _unique(rows, 'permit_id' if model is Permit else 'id')
    if set(found) != set(ids):
        raise _Fallback()
    return found


def _accounts(conn, ids):
    account = record_model(records.ACCOUNTS, schema='record')
    found = entities.rows(conn, select(account.id).where(entities.any_values(account.id, sorted(ids)))
        .order_by(account.id).with_for_update(of=account, skip_locked=True))
    if {row['id'] for row in found} != set(ids):
        raise _Fallback()


def _target_matches(row):
    data = common._decode(row.get('data'))
    return (row.get('_target_id') is not None and isinstance(data, Mapping)
        and str(data.get('bulk_target_round_id')) == str(row['_target_id'])
        and row.get('_link_task') == row.get('task_id')
        and row.get('_link_snapshot') == row.get('id'))


def _permit_matches(permit, origin, domain):
    metadata = common._decode(permit.get('metadata'))
    ticket = metadata.get('settlement_ticket') if isinstance(metadata, Mapping) else None
    if not isinstance(ticket, Mapping) or str(permit.get('run_id')) != str(origin['run_id']):
        return False
    expected = {'domain_id': domain.domain_id, 'operation_schema': domain.operation_schema,
                'permit_schema': domain.permit_schema}
    expected.update({key: origin.get(key) for key in (
        'ticket_id', 'execution_id', 'permit_id', 'run_id', 'run_uuid', 'task_id', 'task_uuid')})
    return (ticket.get('version') == 1 and all(str(ticket.get(key) or '') == str(value)
        for key, value in expected.items()) and permit.get('execution_id') == origin['execution_id'])


def _lock(conn, candidates, *, domain):
    """只取六层集合事实；调用方拥有保存点，随后必须 fresh-read 回执。"""
    if not 1 <= len(candidates) <= 8:
        raise ValueError('受管终态集合必须包含一至八项')
    origins = [origin for intent, origin in candidates.values()]
    if any(not _request_matches(intent, origin) for intent, origin in candidates.values()):
        raise _Fallback()
    run_ids = [int(origin['run_id']) for origin in origins]
    permit_ids = [str(origin['permit_id']) for origin in origins]
    if len(set(run_ids)) != len(run_ids) or len(set(permit_ids)) != len(permit_ids):
        raise _Fallback()
    located = _located(conn, run_ids)
    if set(located) != set(run_ids) or any(not _target_matches(row) for row in located.values()):
        raise _Fallback()
    if any(row['_isolation'] != 'read committed' or not row.get('account_id') for row in located.values()):
        raise _Fallback()
    for key in ('_target_id', 'task_id', 'account_id'):
        if len({row[key] for row in located.values()}) != len(candidates):
            raise _Fallback()
    if len({row['_batch_id'] for row in located.values()}) != 1:
        raise _Fallback()
    permits = _rows(conn, Permit, permit_ids, permit_schema=domain.permit_schema)
    targets = _rows(conn, Target, {row['_target_id'] for row in located.values()})
    _accounts(conn, {row['account_id'] for row in located.values()})
    tasks = _rows(conn, Task, {row['task_id'] for row in located.values()})
    runs = _located(conn, run_ids, lock=True)
    if set(runs) != set(run_ids):
        raise _Fallback()
    result = {}
    for index, (intent, origin) in candidates.items():
        run = runs[int(origin['run_id'])]
        before = located[run['id']]
        target, task = targets.get(run['_target_id']), tasks.get(run['task_id'])
        permit = permits[str(origin['permit_id'])]
        if (target is None or task is None
                or any(run.get(key) != before.get(key) for key in _LOCATED) or not _target_matches(run)
                or run['_isolation'] != 'read committed' or target['batch_id'] != run['_batch_id']
                or run.get('batch_id') != target['batch_id']
                or str(run['run_uuid']) != str(origin['run_uuid'])
                or str(run['execution_id']) != str(origin['execution_id'])
                or str(run['task_id']) != str(origin['task_id'])
                or not _permit_matches(permit, origin, domain)):
            raise _Fallback()
        run = {key: value for key, value in run.items() if not key.startswith('_')}
        run.update({key: task[key] for key in (
            'last_run_id', 'task_type', 'parent_task_id', 'email_snapshot', 'trigger')})
        run.update(_task_uuid=task['task_uuid'], _task_data=task['data'])
        result[index] = _LockedTerminal(intent, origin, permit, target, run)
    return result


def _lease_statement(run_ids):
    expected = select(Lease.run_id, Lease.lease_token, Lease.account_id, Lease.resource_family).where(
        entities.any_values(Lease.run_id, sorted(run_ids)),
    ).cte('terminal_expected_leases').prefix_with('MATERIALIZED')
    matched = ((Lease.account_id == expected.c.account_id)
        & (Lease.resource_family == expected.c.resource_family)
        & (Lease.run_id == expected.c.run_id) & (Lease.lease_token == expected.c.lease_token))
    locked = select(Lease.run_id, Lease.lease_token, Lease.account_id, Lease.resource_family,
        (Lease.expires_at > func.now()).label('valid')).select_from(Lease).join(expected, matched) \
        .order_by(Lease.account_id, Lease.resource_family, Lease.run_id, Lease.lease_token) \
        .with_for_update(of=Lease, skip_locked=True).cte('terminal_locked_leases').prefix_with('MATERIALIZED')
    return select(*expected.c, locked.c.valid, locked.c.run_id.is_not(None).label('matched')).select_from(
        expected.outerjoin(locked, (locked.c.account_id == expected.c.account_id)
            & (locked.c.resource_family == expected.c.resource_family)
            & (locked.c.run_id == expected.c.run_id) & (locked.c.lease_token == expected.c.lease_token)),
    )


def _validate_leases(conn, locked):
    """fresh 回执后锁全量期望租约；忙的第二把租约不能被误判为不存在。"""
    rows = entities.rows(conn, _lease_statement([item.run['id'] for item in locked.values()]))
    leases = defaultdict(list)
    for row in rows:
        leases[row['run_id']].append(row)
    for item in locked.values():
        found = leases[item.run['id']]
        if (item.permit.get('released_at') is not None or len(found) != 1
                or not found[0]['matched'] or not found[0]['valid']
                or found[0]['lease_token'] != str(item.origin['lease_token'])):
            return False
        lease = found[0]
        item.run.update(_lease_count=1, _lease_account_id=lease['account_id'],
                        _lease_resource_family=lease['resource_family'])
        if not _eligible(item.intent, item.intent.payload, item.origin, item.run, item.target):
            return False
    return True
