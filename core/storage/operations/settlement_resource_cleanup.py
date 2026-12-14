"""结算后的精确资源核验和释放。"""
from __future__ import annotations
from sqlalchemy import func, select
from core.storage.orm import runtime_access as entities
from core.storage.orm.operation_entities import OperationRun as Run, OperationTask as Task
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt, SettlementCleanup as Cleanup

from collections.abc import Mapping
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _protocol
from core.storage.operations.settlement_run_log import append_log_once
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
            entity_row = entities.first(conn, select(*entities.columns(Receipt)).where(Receipt.id == int(job['receipt_id']),
                Receipt.domain_id == str(domain.domain_id), Receipt.run_id == int(job['run_id']), Receipt.run_uuid == str(job['run_uuid']),
                Receipt.execution_id == str(job['execution_id']), Receipt.permit_id == str(job['permit_id'])))
            receipt=entity_row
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
            entity_row = entities.first(conn, select(*entities.columns(Run)).where(Run.id == int(origin['run_id']),
                Run.run_uuid == str(origin['run_uuid']), Run.execution_id == str(origin['execution_id']), Run.task_id == int(origin['task_id'])))
            run=entity_row
            if not run or str(run.get('status') or '') not in _common._TERMINAL_STATUSES:
                raise _protocol().OperationSettlementFenced('proxy reconciliation original terminal generation changed')
            entity_row = entities.first(conn, select(*entities.columns(Cleanup)).where(Cleanup.id == int(job['id']),
                Cleanup.domain_id == str(domain.domain_id), Cleanup.receipt_id == int(receipt['id']), Cleanup.run_id == int(origin['run_id']),
                Cleanup.run_uuid == str(origin['run_uuid']), Cleanup.execution_id == str(origin['execution_id']),
                Cleanup.permit_id == str(origin['permit_id']), Cleanup.action_kind == 'resource_release', Cleanup.state == 'claimed',
                Cleanup.claim_token == str(job['claim_token']), Cleanup.claim_until > func.now()).with_for_update())
            claimed=entity_row
            if not claimed or _common._decode(claimed.get('payload'))!=payload:
                raise _protocol().OperationSettlementFenced('proxy reconciliation cleanup claim changed')
            entity_row = entities.first(conn, select(*entities.columns(Resource)).where(Resource.id == int(payload['resource_id']),
                Resource.run_id == int(origin['run_id']), Resource.resource_uuid == str(payload['resource_uuid'])).with_for_update())
            resource=entity_row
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
        append_log_once(job, payload, _common._decode(job.get('disposition')))
    elif kind == 'dependency_ready':
        from core.storage.operations import runtime
        from core.operations import task_gateway
        with _common.settlement_scope(domain, deadline=deadline):
            with _common._connect() as conn, conn.cursor() as cur:
                task_id=int(payload['origin_task_id'])
                entity_row = entities.first(conn, select(Task.last_run_id).where(Task.id == task_id).with_for_update())
                task=entity_row
                if not task or int(task.get('last_run_id') or 0)!=int(payload['origin_run_id']):
                    return {'state':'superseded','reason':'origin_task_now_has_newer_run'}
                entity_row = entities.first(conn, select(Receipt.id).where(Receipt.id == int(job['receipt_id']),
                    Receipt.run_id == int(payload['origin_run_id']), Receipt.run_uuid == str(payload['origin_run_uuid']),
                    Receipt.execution_id == str(payload['origin_execution_id']), Receipt.task_id == task_id))
                if not entity_row:
                    raise _protocol().OperationSettlementConflict('dependency receipt identity mismatch')
                args={key:payload[key] for key in ('child_source_system','child_source_id','child_status','child_result')}
                dependencies=runtime.mark_task_dependency_ready(**args,conn=conn)
        for dependency in dependencies:
            task_gateway.notify_dependency_ready(dependency)
    elif kind == 'resource_release':
        with _common.settlement_scope(domain, deadline=deadline):
            with _common._connect() as conn, conn.cursor() as cur:
                entity_row = entities.first(conn, select(*entities.columns(Resource)).where(Resource.id == int(payload['resource_id']),
                    Resource.run_id == int(job['run_id']), Resource.resource_uuid == str(payload['resource_uuid'])))
                resource = entity_row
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
