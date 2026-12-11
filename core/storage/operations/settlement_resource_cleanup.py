"""结算后的精确资源核验和释放。"""
from __future__ import annotations

import json
from collections.abc import Mapping
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _protocol
from core.storage.operations.settlement_write_fences import _lock_origin, _lock_original_managed_target, _permit_fence


_CONFIRMED_RESOURCE_RELEASE_SQL = """(
    state = 'released' OR (
        resource_type = 'sms_activation' AND provider = 'grizzly'
        AND state = 'completed' AND released_at IS NOT NULL
    )
)"""


def _resource_release_confirmed(resource: Mapping) -> bool:
    # Grizzly 完成激活后保留 completed；不能据此放行取消中或其他供应商的资源。
    return resource.get('state') == 'released' or (
        resource.get('resource_type') == 'sms_activation'
        and resource.get('provider') == 'grizzly'
        and resource.get('state') == 'completed'
        and resource.get('released_at') is not None
    )


def _resource_release_identity(resource, payload):
    if not resource:
        raise ValueError('physical_resource_release_unproved')
    if payload.get('external_id') and str(resource.get('external_id')) != str(payload['external_id']):
        raise _protocol().OperationSettlementConflict('resource release identity mismatch')
    detail = _common._decode(resource.get('detail')) or {}
    if payload.get('execution_id') and str(detail.get('execution_id')) != str(payload['execution_id']):
        raise _protocol().OperationSettlementConflict('resource release generation mismatch')
    if 'proxy_pool_child' in payload or 'proxy_pool_child' in detail:
        if payload.get('proxy_pool_child') != detail.get('proxy_pool_child'):
            raise _protocol().OperationSettlementConflict('resource release proxy child binding mismatch')


def _same_process_owner(first, second):
    keys=('host_id','pid','process_start')
    return (isinstance(first,Mapping) and isinstance(second,Mapping)
            and all(first.get(key) and second.get(key) and first[key]==second[key] for key in keys))


def _reconcile_resource_release(job, payload, *, domain, deadline=None):
    """Use exact child evidence only after the original execution stopped."""
    from core.storage.operations.recovery import _original_process_exited
    from core.storage.operations.proxy_resources import reconcile_proxy_resource

    with _common.settlement_scope(domain, deadline=deadline):
        # Read immutable ownership without locks before the local process probe.
        with _common._connect() as conn, conn.cursor() as cur:
            cur.execute(f'''SELECT * FROM {_common._table('operation_settlement_receipts')}
                WHERE id=%s AND domain_id=%s AND run_id=%s AND run_uuid=%s
                  AND execution_id=%s AND permit_id=%s''',
                (int(job['receipt_id']),str(domain.domain_id),int(job['run_id']),
                 str(job['run_uuid']),str(job['execution_id']),str(job['permit_id'])))
            receipt=cur.fetchone()
        if not receipt or receipt.get('transition_kind')!='terminal':
            raise _protocol().OperationSettlementFenced('proxy reconciliation requires original terminal receipt')
        origin=_common._decode(receipt.get('origin')) or {}
        for key in ('domain_id','run_id','run_uuid','task_id','execution_id','permit_id','ticket_id'):
            if str(receipt.get(key) or '')!=str(origin.get(key) or ''):
                raise _protocol().OperationSettlementFenced('proxy reconciliation receipt origin changed')
        owner=origin.get('owner')
        if not isinstance(owner,Mapping) or not _original_process_exited(owner):
            raise _protocol().OperationSettlementPending('original proxy actor exit is unproved')
        with _common._connect() as conn, conn.cursor() as cur:
            permit=_permit_fence(cur,origin,domain)
            metadata=_common._decode(permit.get('metadata')) or {}
            ticket=metadata.get('settlement_ticket') or {}
            for key in ('domain_id','run_id','run_uuid','task_id','execution_id','permit_id','ticket_id'):
                if str(ticket.get(key) or '')!=str(origin.get(key) or ''):
                    raise _protocol().OperationSettlementFenced('proxy reconciliation original ticket changed')
            if (not _same_process_owner(ticket.get('owner'),owner)
                    or not _same_process_owner(_common._decode(permit.get('owner')),owner)):
                raise _protocol().OperationSettlementFenced('proxy reconciliation original owner changed')
            managed=_lock_original_managed_target(cur,origin)
            _lock_origin(conn,cur,origin,managed=managed)
            cur.execute(f'''SELECT * FROM {_common._table('operation_runs')}
                WHERE id=%s AND run_uuid=%s AND execution_id=%s AND task_id=%s''',
                (int(origin['run_id']),str(origin['run_uuid']),str(origin['execution_id']),int(origin['task_id'])))
            run=cur.fetchone()
            if not run or str(run.get('status') or '') not in _common._TERMINAL_STATUSES:
                raise _protocol().OperationSettlementFenced('proxy reconciliation original terminal generation changed')
            cur.execute(f'''SELECT * FROM {_common._table('operation_settlement_cleanup')}
                WHERE id=%s AND domain_id=%s AND receipt_id=%s AND run_id=%s
                  AND run_uuid=%s AND execution_id=%s AND permit_id=%s
                  AND action_kind='resource_release' AND state='claimed'
                  AND claim_token=%s AND claim_until > now() FOR UPDATE''',
                (int(job['id']),str(domain.domain_id),int(receipt['id']),int(origin['run_id']),
                 str(origin['run_uuid']),str(origin['execution_id']),str(origin['permit_id']),
                 str(job['claim_token'])))
            claimed=cur.fetchone()
            if not claimed or _common._decode(claimed.get('payload'))!=payload:
                raise _protocol().OperationSettlementFenced('proxy reconciliation cleanup claim changed')
            cur.execute(f'''SELECT * FROM {_common._table('operation_resources')}
                WHERE id=%s AND run_id=%s AND resource_uuid=%s FOR UPDATE''',
                (int(payload['resource_id']),int(origin['run_id']),str(payload['resource_uuid'])))
            resource=cur.fetchone()
            _resource_release_identity(resource,payload)
            if ('external_id' not in payload
                    or str(resource.get('external_id') or '')!=str(payload['external_id'])):
                raise _protocol().OperationSettlementConflict('proxy reconciliation exact resource identity missing')
            if resource.get('state')=='released':
                return
            if not reconcile_proxy_resource(cur,resource=resource,binding=payload.get('proxy_pool_child'),
                                            origin=origin,domain=domain):
                raise ValueError('physical_resource_release_unproved')


def _execute_cleanup(job, *, domain, deadline=None):
    """Fixed typed dispatch; no stored callable, imported handler or remote replay."""
    payload = _common._decode(job['payload']) or {}
    kind = str(job['action_kind'])
    if kind == 'run_log':
        from core.operations import run_log
        import fcntl
        path = run_log.resolve_path(payload['log_file'], for_write=True)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Exact event identity is the idempotency key. Hold the same file lock
        # across verification and append, including across cleanup processes.
        with run_log._LOCK, path.open('a+', encoding='utf-8') as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            handle.seek(0)
            for line in handle:
                try:
                    record = json.loads(line)
                except (ValueError, TypeError):
                    continue
                if record.get('event_uuid') == payload['event_uuid']:
                    return
            if not run_log.append(**payload):
                raise RuntimeError('run_log_append_unconfirmed')
    elif kind == 'dependency_ready':
        from core.storage.operations import runtime
        from core.operations import task_gateway
        with _common.settlement_scope(domain, deadline=deadline):
            with _common._connect() as conn, conn.cursor() as cur:
                task_id=int(payload['origin_task_id'])
                cur.execute(f"SELECT last_run_id FROM {_common._table('operation_tasks')} WHERE id=%s FOR UPDATE",(task_id,))
                task=cur.fetchone()
                if not task or int(task.get('last_run_id') or 0)!=int(payload['origin_run_id']):
                    return {'state':'superseded','reason':'origin_task_now_has_newer_run'}
                cur.execute(f'''SELECT 1 FROM {_common._table('operation_settlement_receipts')}
                    WHERE id=%s AND run_id=%s AND run_uuid=%s AND execution_id=%s AND task_id=%s''',
                    (int(job['receipt_id']),int(payload['origin_run_id']),str(payload['origin_run_uuid']),
                     str(payload['origin_execution_id']),task_id))
                if not cur.fetchone():
                    raise _protocol().OperationSettlementConflict('dependency receipt identity mismatch')
                args={key:payload[key] for key in ('child_source_system','child_source_id','child_status','child_result')}
                dependencies=runtime.mark_task_dependency_ready(**args,conn=conn)
        for dependency in dependencies:
            task_gateway.notify_dependency_ready(dependency)
    elif kind == 'resource_release':
        with _common.settlement_scope(domain, deadline=deadline):
            with _common._connect() as conn, conn.cursor() as cur:
                cur.execute(f'''SELECT * FROM {_common._table('operation_resources')}
                    WHERE id=%s AND run_id=%s AND resource_uuid=%s''',
                    (int(payload['resource_id']), int(job['run_id']), str(payload['resource_uuid'])))
                resource = cur.fetchone()
                _resource_release_identity(resource,payload)
        if not _resource_release_confirmed(resource):
            if not isinstance(payload.get('proxy_pool_child'),Mapping):
                raise ValueError('physical_resource_release_unproved')
            _reconcile_resource_release(job,payload,domain=domain,deadline=deadline)
    elif kind == 'completion_dependency':
        from core.accounts.completion_execution import apply_settlement_dependency
        with _common.settlement_scope(domain, deadline=deadline):
            if not apply_settlement_dependency(payload, deadline=deadline):
                raise RuntimeError('completion_dependency_unconfirmed')
    elif kind == 'codex_refresh_marker':
        from core.codex.token_refresh_service import apply_settlement_marker
        actual = _common._decode(job.get('settlement_actual_result')) or {}
        if actual.get('status') != 'success':
            return {'state': 'superseded', 'reason': 'actual_status_does_not_authorize_marker_clear'}
        with _common.settlement_scope(domain, deadline=deadline):
            result = apply_settlement_marker(payload, deadline=deadline)
            if isinstance(result, dict) and result.get('state') == 'superseded':
                return result
            if result is not True:
                raise RuntimeError('codex_refresh_marker_unconfirmed')
    else:
        # Domain adapters are bound explicitly as their typed CAS APIs land.
        # Unknown/unavailable recovery is pending, never silently marked done.
        raise ValueError('typed_cleanup_adapter_unavailable')
