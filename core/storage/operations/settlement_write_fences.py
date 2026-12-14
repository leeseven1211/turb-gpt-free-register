"""结算写入的许可、来源及托管目标围栏。"""
from __future__ import annotations

from collections.abc import Mapping
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _protocol, _thaw


def _permit_fence(cur, origin, domain):
    table = f'{_common._quote(domain.permit_schema)}."operation_execution_permits"'
    # No admission advisory lock and no release: acquire original permit before
    # target/account/Task/Run locks, matching admission's permit -> business order.
    cur.execute(f'''SELECT * FROM {table} WHERE permit_id=%s AND execution_id=%s FOR SHARE''',
                (str(origin['permit_id']), str(origin['execution_id'])))
    permit = cur.fetchone()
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


def _first_write_fence(cur, intent, origin):
    cur.execute(f'''SELECT r.*,t.last_run_id,t.task_type FROM {_common._table('operation_runs')} r
        JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id WHERE r.id=%s FOR UPDATE OF r''',
                (int(origin['run_id']),))
    run = cur.fetchone()
    if not run or str(run.get('run_uuid')) != str(origin['run_uuid']):
        raise _protocol().OperationSettlementFenced('original Run mismatch')
    if str(run.get('execution_id') or '') != str(origin['execution_id']):
        raise _protocol().OperationSettlementFenced('original execution mismatch')
    if str(run.get('status') or '') not in {'running', 'cancelling', 'settling'}:
        raise _protocol().OperationSettlementFenced('Run has no proved active settlement')
    if origin.get('task_id') and int(origin['task_id']) != int(run['task_id']):
        raise _protocol().OperationSettlementFenced('original Task mismatch')
    cur.execute(f'''SELECT lease_token,expires_at > now() AS valid
        FROM {_common._table('account_operation_leases')} WHERE run_id=%s''', (int(origin['run_id']),))
    lease = cur.fetchone()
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
    return dict(run)


def _lock_origin(conn, cur, origin, *, managed=None):
    """Respect native peer order: managed target serializes, ordinary Run first."""
    if managed is None:
        # Existing ordinary finish/cancel/claim lock Run before Task/account.
        # Taking Task first here would deadlock a concurrent cancellation.
        cur.execute(f"SELECT id FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
                    (int(origin['run_id']),))
        cur.fetchone()
    cur.execute(f"SELECT account_id,task_id FROM {_common._table('operation_runs')} WHERE id=%s",
                (int(origin['run_id']),))
    identity = cur.fetchone()
    if not identity:
        raise _protocol().OperationSettlementFenced('original Run is missing')
    if identity.get('account_id'):
        _common._settlement_account(cur, int(identity['account_id']), for_update=True)
    cur.execute(f"SELECT id FROM {_common._table('operation_tasks')} WHERE id=%s FOR UPDATE",
                (int(identity['task_id']),))
    cur.fetchone()
    cur.execute(f"SELECT id FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
                (int(origin['run_id']),))
    cur.fetchone()


def _lock_original_managed_target(cur, origin):
    """Use persisted ownership, independent of another domain's ready cache."""
    cur.execute(f"SELECT run_uuid,data FROM {_common._table('operation_runs')} WHERE id=%s",
                (int(origin['run_id']),))
    run = cur.fetchone()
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
