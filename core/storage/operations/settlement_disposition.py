"""执行归属和资源的结算处置回执。"""
from __future__ import annotations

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
    cur.execute(f'''SELECT * FROM {_common._table('operation_settlement_dispositions')}
        WHERE domain_id=%s AND run_uuid=%s AND execution_id=%s AND permit_id=%s AND ticket_id=%s''',
        tuple(str(ticket[key]) for key in ('domain_id','run_uuid','execution_id','permit_id','ticket_id')))
    row = cur.fetchone()
    if row is None:
        return None
    result = _common._decode(row['result'])
    if _digest(result) != row['result_digest']:
        raise _protocol().OperationSettlementConflict('recovery disposition integrity conflict')
    return {**(_common._row(dict(row)) or {}), 'result': result}


def _resource_snapshot(cur, run_id):
    cur.execute(f'''SELECT id,resource_uuid,resource_type,external_id,state,detail
        FROM {_common._table('operation_resources')} WHERE run_id=%s AND state <> 'released'
        ORDER BY id FOR UPDATE''',(int(run_id),))
    resources=[]
    for row in cur.fetchall():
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
    cur.execute(f'''INSERT INTO {_common._table('operation_settlement_dispositions')}
        (domain_id,run_id,run_uuid,execution_id,permit_id,ticket_id,disposition_kind,
         result,result_digest,original_intent_committed)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,FALSE) RETURNING *''',
        (str(ticket['domain_id']), int(ticket['run_id']), str(ticket['run_uuid']),
         str(ticket['execution_id']), str(ticket['permit_id']), str(ticket['ticket_id']),
         kind, _json(safe_result), _digest(safe_result)))
    return _common._row(dict(cur.fetchone()))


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
    cur.execute(f'''SELECT * FROM {_common._table('operation_settlement_resource_confirmations')}
        WHERE disposition_id=%s AND domain_id=%s AND run_uuid=%s AND execution_id=%s AND permit_id=%s AND ticket_id=%s''',
        (int(disposition['id']),str(disposition['domain_id']),str(disposition['run_uuid']),
         str(disposition['execution_id']),str(disposition['permit_id']),str(disposition['ticket_id'])))
    row=cur.fetchone()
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
            cur.execute(f"SELECT run_uuid,execution_id,status,task_id FROM {_common._table('operation_runs')} WHERE id=%s FOR UPDATE",
                        (int(ticket['run_id']),))
            run=cur.fetchone()
            if (not run or str(run['run_uuid'])!=str(ticket['run_uuid'])
                    or str(run.get('execution_id') or '')!=str(ticket['execution_id'])):
                raise _protocol().OperationSettlementFenced('resource confirmation original generation changed')
            result=disposition['result']
            refs=result.get('resources')
            if result.get('resource_disposition')!='cleanup_pending' or not isinstance(refs,list) or not refs:
                return None
            for resource in refs:
                cur.execute(f'''SELECT id,run_id,resource_uuid,resource_type,provider,external_id,state,detail
                    FROM {_common._table('operation_resources')} WHERE id=%s AND run_id=%s FOR UPDATE''',
                    (int(resource['resource_id']),int(ticket['run_id'])))
                actual=cur.fetchone()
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
                    cur.execute(f'''SELECT owner,metadata FROM {_common._quote(domain.permit_schema)}."operation_execution_permits"
                        WHERE permit_id=%s AND execution_id=%s AND released_at IS NULL''',
                        (str(ticket['permit_id']),str(ticket['execution_id'])))
                    permit=cur.fetchone()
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
            cur.execute(f'''INSERT INTO {_common._table('operation_settlement_resource_confirmations')}
                (disposition_id,domain_id,run_uuid,execution_id,permit_id,ticket_id,confirmation_uuid,
                 resources,resources_digest)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s)
                ON CONFLICT(disposition_id) DO NOTHING''',
                (int(disposition['id']),str(ticket['domain_id']),str(ticket['run_uuid']),
                 str(ticket['execution_id']),str(ticket['permit_id']),str(ticket['ticket_id']),
                 uuid.uuid4().hex,_json(refs),_digest(refs)))
            return _resource_confirmation_cur(cur,disposition)
