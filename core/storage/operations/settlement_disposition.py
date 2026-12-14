"""执行归属和资源的结算处置回执。"""
from __future__ import annotations
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_entities import OperationRun as Run
from core.storage.orm.operation_runtime_entities import OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementDisposition as Disposition, SettlementResourceConfirmation as Confirmation

from core.storage.database_identity import resolve_database

import hashlib
import json
import uuid
from collections.abc import Mapping
from contextlib import nullcontext
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _digest, _json, _protocol, _thaw, _verify_domain_identity
from core.storage.operations.settlement_write_fences import _lock_origin, _lock_original_managed_target, _permit_fence
from core.storage.operations.settlement_resource_cleanup import _same_process_owner


def _disposition_cur(cur, ticket):
    entity_row = entities.first(cur.connection, select(*entities.columns(Disposition)).where(*(
        getattr(Disposition, key) == str(ticket[key]) for key in
        ('domain_id', 'run_uuid', 'execution_id', 'permit_id', 'ticket_id'))))
    row = entity_row
    if row is None:
        return None
    result = _common._decode(row['result'])
    if _digest(result) != row['result_digest']:
        raise _protocol().OperationSettlementConflict('recovery disposition integrity conflict')
    return {**(_common._row(dict(row)) or {}), 'result': result}


def _resource_snapshot(cur, run_id):
    entity_rows = entities.rows(cur.connection, select(Resource.id, Resource.resource_uuid, Resource.resource_type,
        Resource.external_id, Resource.state, Resource.detail).where(Resource.run_id == int(run_id),
        Resource.state != 'released').order_by(Resource.id).with_for_update())
    resources=[]
    for row in entity_rows:
        detail=_common._decode(row.get('detail')) or {}
        resource={'resource_id':int(row['id']),'resource_uuid':str(row['resource_uuid']),
            'resource_type':str(row.get('resource_type') or ''),'external_id':str(row.get('external_id') or ''),
            'execution_id':str(detail.get('execution_id') or ''),'state':str(row['state'])}
        if 'proxy_pool_child' in detail:
            resource['proxy_pool_child']=detail['proxy_pool_child']
        resources.append(resource)
    return resources


def write_disposition(cur, *, ticket, result, kind='orphan_recovery'):
    """Append an independently proved recovery, never the lost business result."""
    ticket = _thaw(ticket)
    result = _thaw(result)
    if (kind != 'orphan_recovery' or result.get('original_intent_committed') is not False
            or result.get('resource_disposition') not in {'no_blocking_resources','cleanup_pending'}
            or result.get('recovery_reason') != 'worker_exit_confirmed'
            or not result.get('event_uuid') or result.get('status') not in _common._TERMINAL_STATUSES):
        raise ValueError('invalid independent recovery disposition')
    for key in ('domain_id','run_id','run_uuid','execution_id','permit_id','ticket_id'):
        if not ticket.get(key):
            raise ValueError('incomplete independent recovery ticket')
    existing = _disposition_cur(cur, ticket)
    resources=_resource_snapshot(cur,int(ticket['run_id']))
    if result['resource_disposition']=='no_blocking_resources' and resources:
        raise _protocol().OperationSettlementFenced('original physical resources are not disposed')
    result={**result,'resources':resources}
    safe_result = _common._scrub(result)
    if safe_result != result:
        raise ValueError('recovery disposition contains private data')
    if existing:
        if existing['result_digest'] != _digest(safe_result):
            raise _protocol().OperationSettlementConflict('independent recovery disposition conflict')
        return existing
    entity_row = entities.first(cur.connection, insert(Disposition).values(
        domain_id=str(ticket['domain_id']), run_id=int(ticket['run_id']), run_uuid=str(ticket['run_uuid']),
        execution_id=str(ticket['execution_id']), permit_id=str(ticket['permit_id']), ticket_id=str(ticket['ticket_id']),
        disposition_kind=kind, result=json.loads(_json(safe_result)), result_digest=_digest(safe_result),
        original_intent_committed=False).returning(*entities.columns(Disposition)))
    return _common._row(dict(entity_row))


def read_disposition(ticket, *, domain, conn=None, deadline=None):
    _verify_domain_identity(domain)
    from psycopg.rows import dict_row
    ticket = _thaw(ticket)
    canonical=hashlib.sha256(json.dumps(
        [resolve_database(domain.database_url),domain.operation_schema,domain.permit_schema],
        ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    if str(domain.domain_id)!=canonical:
        raise _protocol().OperationSettlementFenced('settlement domain identity mismatch')
    if str(ticket.get('domain_id')) != str(domain.domain_id):
        raise _protocol().OperationSettlementFenced('recovery disposition domain mismatch')
    with _common.settlement_scope(domain, deadline=deadline):
        with (_common._connect() if conn is None else nullcontext(conn)) as current, current.cursor(row_factory=dict_row) as cur:
            return _disposition_cur(cur, ticket)


def _resource_confirmation_cur(cur, disposition):
    entity_row = entities.first(cur.connection, select(*entities.columns(Confirmation)).where(
        Confirmation.disposition_id == int(disposition['id']), *(
        getattr(Confirmation, key) == str(disposition[key]) for key in
        ('domain_id', 'run_uuid', 'execution_id', 'permit_id', 'ticket_id'))))
    row=entity_row
    if not row:
        return None
    resources=_common._decode(row['resources'])
    if _digest(resources)!=row['resources_digest']:
        raise _protocol().OperationSettlementConflict('resource confirmation integrity mismatch')
    return {**(_common._row(dict(row)) or {}),'resources':resources}


def confirm_disposition_resources(ticket, *, domain, conn=None, deadline=None):
    _verify_domain_identity(domain)
    """Append later exact resource disposal evidence, preserving original proof."""
    from psycopg.rows import dict_row
    ticket=_thaw(ticket)
    canonical=hashlib.sha256(json.dumps(
        [resolve_database(domain.database_url),domain.operation_schema,domain.permit_schema],
        ensure_ascii=True,separators=(',',':')).encode()).hexdigest()
    if str(domain.domain_id)!=canonical:
        raise _protocol().OperationSettlementFenced('settlement domain identity mismatch')
    if str(ticket.get('domain_id'))!=str(domain.domain_id):
        raise _protocol().OperationSettlementFenced('resource confirmation domain mismatch')
    with _common.settlement_scope(domain,deadline=deadline):
        with (_common._connect() if conn is None else nullcontext(conn)) as current,current.cursor(row_factory=dict_row) as cur:
            disposition=_disposition_cur(cur,ticket)
            if not disposition:
                return None
            confirmation=_resource_confirmation_cur(cur,disposition)
            if confirmation:
                return confirmation
            if conn is None:
                _permit_fence(cur,ticket,domain)
                managed=_lock_original_managed_target(cur,ticket)
                _lock_origin(current,cur,ticket,managed=managed)
            entity_row = entities.first(current, select(Run.run_uuid, Run.execution_id, Run.status, Run.task_id).where(
                Run.id == int(ticket['run_id'])).with_for_update())
            run=entity_row
            if (not run or str(run['run_uuid'])!=str(ticket['run_uuid'])
                    or str(run.get('execution_id') or '')!=str(ticket['execution_id'])):
                raise _protocol().OperationSettlementFenced('resource confirmation original generation changed')
            result=disposition['result']
            refs=result.get('resources')
            if result.get('resource_disposition')!='cleanup_pending' or not isinstance(refs,list) or not refs:
                return None
            for resource in refs:
                entity_row = entities.first(current, select(Resource.id, Resource.run_id, Resource.resource_uuid,
                    Resource.resource_type, Resource.provider, Resource.external_id, Resource.state, Resource.detail).where(
                    Resource.id == int(resource['resource_id']), Resource.run_id == int(ticket['run_id'])).with_for_update())
                actual=entity_row
                detail=_common._decode(actual.get('detail')) if actual else {}
                if (not actual or str(actual.get('resource_uuid'))!=str(resource['resource_uuid'])
                        or str(actual.get('external_id') or '')!=str(resource.get('external_id') or '')
                        or str((detail or {}).get('execution_id') or '')!=str(resource.get('execution_id') or '')):
                    raise _protocol().OperationSettlementConflict('original resource instance changed')
                if ('proxy_pool_child' in resource or 'proxy_pool_child' in (detail or {})):
                    if resource.get('proxy_pool_child') != (detail or {}).get('proxy_pool_child'):
                        raise _protocol().OperationSettlementConflict('original proxy child binding changed')
                if actual.get('state')!='released':
                    if not isinstance(resource.get('proxy_pool_child'),Mapping):
                        return None
                    if disposition.get('disposition_kind')!='orphan_recovery':
                        return None
                    from core.storage.operations.proxy_resources import reconcile_proxy_resource
                    entity_row = entities.first(current, select(Permit.owner, Permit.metadata_payload.label('metadata')).where(
                        Permit.permit_id == str(ticket['permit_id']), Permit.execution_id == str(ticket['execution_id']),
                        Permit.released_at.is_(None)), permit_schema=domain.permit_schema)
                    permit=entity_row
                    metadata=_common._decode(permit.get('metadata')) if permit else {}
                    persisted_ticket=(metadata or {}).get('settlement_ticket') or {}
                    for key in ('domain_id','run_id','run_uuid','task_id','execution_id','permit_id','ticket_id'):
                        if str(persisted_ticket.get(key) or '')!=str(ticket.get(key) or ''):
                            raise _protocol().OperationSettlementFenced('proxy resource confirmation original ticket changed')
                    if (not _same_process_owner(persisted_ticket.get('owner'),ticket.get('owner'))
                            or not _same_process_owner(_common._decode(permit.get('owner')),
                                                       persisted_ticket.get('owner'))):
                        raise _protocol().OperationSettlementFenced('proxy resource confirmation original owner changed')
                    if (str(run.get('status') or '') not in _common._TERMINAL_STATUSES
                            or int(run.get('task_id') or 0)!=int(ticket.get('task_id') or 0)
                            or not reconcile_proxy_resource(cur,resource=actual,
                                binding=resource.get('proxy_pool_child'),origin=persisted_ticket,domain=domain)):
                        return None
            if _resource_snapshot(cur,int(ticket['run_id'])):
                return None
            entities.change(current, insert(Confirmation).values(disposition_id=int(disposition['id']),
                domain_id=str(ticket['domain_id']), run_uuid=str(ticket['run_uuid']), execution_id=str(ticket['execution_id']),
                permit_id=str(ticket['permit_id']), ticket_id=str(ticket['ticket_id']), confirmation_uuid=uuid.uuid4().hex,
                resources=json.loads(_json(refs)), resources_digest=_digest(refs),
            ).on_conflict_do_nothing(index_elements=[Confirmation.disposition_id]))
            return _resource_confirmation_cur(cur,disposition)
