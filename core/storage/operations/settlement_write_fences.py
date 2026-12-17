"""结算写入的许可、来源及托管目标围栏。"""
from __future__ import annotations
from sqlalchemy import func, select
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease

from collections.abc import Mapping
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _protocol, _thaw
from core.storage.operations.settlement_managed_lock import _try_lock_managed_origin as _try_lock_managed_origin


def _permit_fence(cur, origin, domain):
    # No admission advisory lock and no release: acquire original permit before
    # target/account/Task/Run locks, matching admission's permit -> business order.
    entity_row = entities.first(cur.connection, select(*entities.columns(Permit)).where(
        Permit.permit_id == str(origin['permit_id']), Permit.execution_id == str(origin['execution_id']),
    ).with_for_update(read=True), permit_schema=domain.permit_schema)
    permit = entity_row
    if not permit or permit.get('released_at') is not None or int(permit.get('run_id') or 0) != int(origin['run_id']):
        raise _protocol().OperationSettlementFenced('original permit is not active')
    metadata = _common._decode(permit.get('metadata')) or {}
    ticket = metadata.get('settlement_ticket') if isinstance(metadata, Mapping) else None
    if not isinstance(ticket, Mapping):
        raise _protocol().OperationSettlementFenced('original settlement ticket is missing')
    for key in ('ticket_id', 'domain_id', 'execution_id', 'permit_id', 'run_uuid'):
        if str(ticket.get(key) or '') != str(origin[key]):
            raise _protocol().OperationSettlementFenced('original settlement ticket mismatch')
    return permit


def _first_write_fence(cur, intent, origin, *, locked_run=None):
    run = locked_run
    if run is None:
        run = entities.first(cur.connection, select(*entities.columns(Run), Task.last_run_id, Task.task_type).join(
            Task, Task.id == Run.task_id).where(Run.id == int(origin['run_id'])).with_for_update(of=Run))
    if not run or str(run.get('run_uuid')) != str(origin['run_uuid']):
        raise _protocol().OperationSettlementFenced('original Run mismatch')
    if str(run.get('execution_id') or '') != str(origin['execution_id']):
        raise _protocol().OperationSettlementFenced('original execution mismatch')
    if str(run.get('status') or '') not in {'running', 'cancelling', 'settling'}:
        raise _protocol().OperationSettlementFenced('Run has no proved active settlement')
    if origin.get('task_id') and int(origin['task_id']) != int(run['task_id']):
        raise _protocol().OperationSettlementFenced('original Task mismatch')
    statement = select(Lease.lease_token, Lease.account_id, Lease.resource_family,
        (Lease.expires_at > func.now()).label('valid')).where(Lease.run_id == int(origin['run_id']))
    lease_rows = entities.rows(cur.connection, statement) if locked_run is not None else None
    lease = (lease_rows[0] if lease_rows else None) if locked_run is not None else entities.first(cur.connection, statement)
    token = str(origin.get('lease_token') or '')
    requirement = str(origin.get('lease_requirement') or ('final' if token else 'not_acquired'))
    if requirement == 'step_release_unconfirmed':
        payload = _thaw(intent.payload)
        summary = payload.get('result_summary') or {}
        if (intent.kind != 'terminal' or payload.get('status') != 'attention_required'
                or (summary.get('reason') or summary.get('cause_code')) != 'step_lease_release_unconfirmed'
                or not token or not origin.get('scope_id') or origin.get('scope_kind') != 'step'
                or lease):
            raise _protocol().OperationSettlementFenced('unproved step-release reconciliation authority')
    elif requirement == 'steps_confirmed':
        leases = origin.get('leases')
        if (not isinstance(leases, (list, tuple)) or not leases
                or any(not isinstance(scope, Mapping)
                       or scope.get('scope_kind') != 'step'
                       or scope.get('state') != 'release_confirmed'
                       or not scope.get('scope_id') or not scope.get('generation')
                       for scope in leases)
                or lease):
            raise _protocol().OperationSettlementFenced('step scope history is incomplete')
    elif token:
        if not lease or str(lease.get('lease_token')) != token or not lease.get('valid'):
            raise _protocol().OperationSettlementFenced('original lease is absent, expired or superseded')
    elif lease:
        raise _protocol().OperationSettlementFenced('undeclared account lease exists')
    elif requirement == 'accountless':
        if run.get('account_id') is not None:
            raise _protocol().OperationSettlementFenced('account task cannot claim accountless authority')
    elif requirement == 'not_acquired':
        # Caller must have explicitly declared preflight; absence of a token is
        # never inferred as permission after a previously acquired scope.
        if origin.get('lease_requirement') != 'not_acquired':
            raise _protocol().OperationSettlementFenced('missing explicit no-lease authority')
    else:
        raise _protocol().OperationSettlementFenced('required final lease is missing')
    result = dict(run)
    if locked_run is not None:
        result.update(_lease_account_id=lease.get('account_id') if lease else None,
                      _lease_resource_family=lease.get('resource_family') if lease else None,
                      _lease_count=len(lease_rows))
    return result


def _lock_origin(conn, cur, origin, *, managed=None):
    """Respect native peer order: managed target serializes, ordinary Run first."""
    if managed is None:
        # Existing ordinary finish/cancel/claim lock Run before Task/account.
        # Taking Task first here would deadlock a concurrent cancellation.
        entities.first(conn, select(Run.id).where(Run.id == int(origin['run_id'])).with_for_update())
    entity_row = entities.first(conn, select(Run.account_id, Run.task_id).where(Run.id == int(origin['run_id'])))
    identity = entity_row
    if not identity:
        raise _protocol().OperationSettlementFenced('original Run is missing')
    if identity.get('account_id'):
        _common._settlement_account(cur, int(identity['account_id']), for_update=True)
    entities.first(conn, select(Task.id).where(Task.id == int(identity['task_id'])).with_for_update())
    if managed is None:
        entities.first(conn, select(Run.id).where(Run.id == int(origin['run_id'])).with_for_update())
        return None
    return entities.first(conn, select(*entities.columns(Run), Task.last_run_id, Task.task_type,
        Task.parent_task_id, Task.email_snapshot, Task.trigger, Task.task_uuid.label('_task_uuid'),
        Task.data.label('_task_data')).join(
        Task, Task.id == Run.task_id).where(Run.id == int(origin['run_id'])).with_for_update(of=Run))


def _lock_original_managed_target(cur, origin):
    """Use persisted ownership, independent of another domain's ready cache."""
    entity_row = entities.first(cur.connection, select(Run.run_uuid, Run.data).where(Run.id == int(origin['run_id'])))
    run = entity_row
    if not run or str(run.get('run_uuid')) != str(origin['run_uuid']):
        raise _protocol().OperationSettlementFenced('original managed Run mismatch')
    data = _common._decode(run.get('data')) or {}
    target_id = data.get('bulk_target_round_id')
    if target_id is None:
        return None
    if not str(target_id).isdigit() or int(target_id) <= 0:
        raise _protocol().OperationSettlementFenced('original managed ownership is invalid')
    cur.execute(f'''SELECT target.*
        FROM {_common._table('operation_batch_run_links')} link
        JOIN {_common._table('operation_batch_target_rounds')} target ON target.id=link.target_round_id
        WHERE link.run_id=%s AND link.run_id_snapshot=%s AND target.id=%s
          AND link.relation IN ('owned_root','owned_child','owned_continuation')
        FOR UPDATE OF target''', (int(origin['run_id']),int(origin['run_id']),int(target_id)))
    target = cur.fetchone()
    if not target:
        raise _protocol().OperationSettlementFenced('original managed ownership link is missing')
    return dict(target)
