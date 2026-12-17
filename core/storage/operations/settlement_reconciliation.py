"""接管已有处置以及许可释放前的尾部核验。"""
from __future__ import annotations
import json
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.execution_entities import ExecutionPermit as Permit
from core.storage.orm.operation_entities import OperationRun as Run, OperationEvent as Event
from core.storage.orm.operation_runtime_entities import AccountOperationLease as Lease, OperationResource as Resource
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt, SettlementDisposition as Disposition, SettlementCleanup as Cleanup

import hashlib
import time
from collections.abc import Mapping
from contextlib import contextmanager, nullcontext
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _CAPABILITIES, _RECEIPT_VERSION, _digest, _identity, _json, _protocol, _thaw, _verify_domain_identity
from core.storage.operations.settlement_write_fences import _lock_origin, _lock_original_managed_target, _permit_fence
from core.storage.operations.settlement_receipts import _read_cur, read_receipt
from core.storage.operations.settlement_disposition import _disposition_cur, _resource_confirmation_cur, _resource_snapshot, confirm_disposition_resources, read_disposition
from core.storage.operations.settlement_resource_cleanup import _CONFIRMED_RESOURCE_RELEASE_SQL
from core.storage.operations._settlement_route_scope import _route_index, _route_projection, _matches_snapshot


def _superseded_proof(disposition, intent, origin):
    result = _common._decode(disposition.get('result')) or {}
    if (disposition.get('disposition_kind') != 'live_superseded'
            or result.get('transition_id') != intent.transition_id
            or result.get('request_digest') != intent.request_digest
            or result.get('original_intent_committed') is not False):
        raise _protocol().OperationSettlementConflict('independent supersession request conflict')
    return {**disposition, 'transition_id':intent.transition_id,
            'request_digest':intent.request_digest, 'original_intent_committed':False,
            'lease_disposition':result.get('lease_disposition'),
            'lease_fingerprint':result.get('lease_fingerprint')}


def reconcile_superseded(intent, *, domain, deadline=None):
    """Prove an authoritative administrative terminal result, never deliver it
    as the original frozen business request's acknowledgement.
    """
    from core.operations import settlement
    origin = _identity(intent, domain)
    # Existing authoritative readback remains independent of today's callback,
    # original lease deletion and current task projection.
    receipt = read_receipt(intent, domain=domain, deadline=deadline)
    if receipt is not None:
        return {'disposition_kind':'original_receipt','receipt':receipt}
    disposition = read_disposition(origin, domain=domain, deadline=deadline)
    if disposition is not None:
        if disposition['result'].get('resource_disposition')=='cleanup_pending':
            confirm_disposition_resources(origin,domain=domain,deadline=deadline)
        return _superseded_proof(disposition, intent, origin)
    local_origin = {**origin, 'transition_id':intent.transition_id,
                    'request_digest':intent.request_digest}
    if not settlement.superseded_handoff_ready(local_origin):
        return None
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            receipt = _read_cur(cur, intent, origin)
            if receipt is not None:
                return {'disposition_kind':'original_receipt','receipt':receipt}
            _permit_fence(cur, origin, domain)
            managed = _lock_original_managed_target(cur, origin)
            _lock_origin(conn, cur, origin, managed=managed)
            receipt = _read_cur(cur, intent, origin)
            if receipt is not None:
                return {'disposition_kind':'original_receipt','receipt':receipt}
            existing = _disposition_cur(cur, origin)
            if existing:
                return _superseded_proof(existing, intent, origin)
            entity_row = entities.first(conn, select(*entities.columns(Run)).where(Run.id == int(origin['run_id'])).with_for_update())
            run = entity_row
            if (not run or str(run.get('run_uuid')) != str(origin['run_uuid'])
                    or str(run.get('execution_id') or '') != str(origin['execution_id'])
                    or str(run.get('status')) not in _common._TERMINAL_STATUSES
                    or int(run.get('task_id') or 0) != int(origin.get('task_id') or 0)):
                raise _protocol().OperationSettlementFenced('no exact authoritative terminal supersession')
            entity_row = entities.first(conn, select(Event.id, Event.event_uuid, Event.event_type, Event.task_id, Event.run_id).where(
                Event.run_id == int(origin['run_id']), Event.task_id == int(run['task_id']), Event.event_type == f"run.{run['status']}",
                Event.event_uuid != '').order_by(Event.id.desc()).limit(1))
            event = entity_row
            if not event:
                raise _protocol().OperationSettlementFenced('terminal supersession lacks authoritative event')
            entity_row = entities.first(conn, select(Lease.lease_token).where(Lease.run_id == int(origin['run_id'])))
            lease = entity_row
            token = str(origin.get('lease_token') or '')
            if lease and (not token or str(lease.get('lease_token')) != token):
                raise _protocol().OperationSettlementFenced('successor lease prevents original supersession')
            if token:
                entities.change(conn, delete(Lease).where(Lease.run_id == int(origin['run_id']), Lease.lease_token == token))
            resources=_resource_snapshot(cur,int(origin['run_id']))
            resource_state = 'cleanup_pending' if resources else 'no_blocking_resources'
            result = {
                'status':str(run['status']), 'event_uuid':str(event['event_uuid']),
                'event_id':int(event['id']), 'transition_id':str(intent.transition_id),
                'request_digest':str(intent.request_digest), 'original_intent_committed':False,
                'resource_disposition':resource_state, 'recovery_reason':'authoritative_terminal_superseded',
                'lease_disposition':'exact_original_token_absent',
                'lease_fingerprint':hashlib.sha256(token.encode()).hexdigest() if token else '',
                'resources':resources,
                'actual_result':{key:value for key,value in (_common._row(dict(run)) or {}).items()
                                if key in {'id','run_uuid','task_id','status','result_summary',
                                           'error_category','error_code','error_message','completed_at'}},
            }
            # This branch owns proof production. The generic recovery writer
            # intentionally cannot create a live superseded disposition.
            entity_row = entities.first(conn, insert(Disposition).values(domain_id=str(origin['domain_id']),
                run_id=int(origin['run_id']), run_uuid=str(origin['run_uuid']), execution_id=str(origin['execution_id']),
                permit_id=str(origin['permit_id']), ticket_id=str(origin['ticket_id']), disposition_kind='live_superseded',
                result=json.loads(_json(result)), result_digest=_digest(result), original_intent_committed=False,
            ).returning(*entities.columns(Disposition)))
            return _superseded_proof(_common._row(dict(entity_row)),intent,origin)


@contextmanager
def _account_tail_cursor(connection, *, borrowed, deadline):
    if not borrowed or deadline is None:
        with connection.cursor() as cur:
            yield cur
        return
    postgres = _common.postgres_store
    # 保存点只拥有本次取证；失败不能回滚外层认领，局部超时也不能留给后续 SQL。
    with connection.cursor() as cur:
        while isinstance(cur, postgres._DeadlineCursor):
            deadline = min(deadline, cur._deadline)
            cur = cur._cursor
        if deadline <= time.monotonic():
            raise TimeoutError("账号隔离取证截止时间已到")
        cur.execute("""SELECT current_setting('statement_timeout') AS statement_timeout,
            current_setting('lock_timeout') AS lock_timeout,
            current_setting('statement_timeout')::interval AS statement_budget,
            current_setting('lock_timeout')::interval AS lock_budget""")
        settings = cur.fetchone()
        values = tuple(settings[key] for key in (
            "statement_timeout", "lock_timeout", "statement_budget", "lock_budget"
        )) if isinstance(settings, Mapping) else settings
        # 上面的读取先建立调用者隐式事务，IDLE 借用连接也只创建嵌套保存点。
        with connection.transaction():
            now = time.monotonic()
            statement_seconds, lock_seconds = (budget.total_seconds() for budget in values[2:])
            statement_deadline = min(deadline, now + statement_seconds) if statement_seconds > 0 else deadline
            postgres._apply_deadline(cur, statement_deadline)
            lock_remaining = deadline - time.monotonic()
            if lock_remaining <= 0:
                raise TimeoutError("账号隔离取证截止时间已到")
            if lock_seconds > 0:
                lock_remaining = min(lock_remaining, lock_seconds)
            cur.execute("SELECT set_config('lock_timeout',%s,true)", (str(max(1, int(lock_remaining * 1000))),))
            yield cur
            cur.execute("SELECT set_config('statement_timeout',%s,true), set_config('lock_timeout',%s,true)",
                        values[:2])


def account_tail_isolated(ticket, *, domain, account_id, resource_family, deadline=None, conn=None,
                          route_proof=None) -> bool:
    """按同一数据库快照核实原账号独占许可；仅允许有精确证明的在途代理归还。"""
    if (not isinstance(ticket, Mapping) or type(account_id) is not int or account_id <= 0
            or not isinstance(resource_family, str) or not resource_family.strip()):
        return False
    origin = _thaw(ticket)
    if (origin.get('version') != _RECEIPT_VERSION or origin.get('domain_id') != domain.domain_id
            or origin.get('operation_schema') != domain.operation_schema
            or origin.get('permit_schema') != domain.permit_schema
            or any(type(origin.get(key)) is not int or origin[key] <= 0 for key in ('task_id', 'run_id'))
            or any(not origin.get(key) for key in ('task_uuid', 'run_uuid', 'ticket_id', 'permit_id',
                                                   'execution_id', 'execution_key', 'owner'))):
        return False
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        permit_schema = _common._quote(domain.permit_schema)
        connection = _common._connect() if conn is None else nullcontext(conn)
        with connection as current, _account_tail_cursor(
                current, borrowed=conn is not None, deadline=_common.postgres_store._SCOPED_DEADLINE.get()) as cur:
            if route_proof is None:
                projection, before, after = '1', (), (domain.domain_id,)
                remaining = f'''
                  AND NOT EXISTS (SELECT 1 FROM {_common._table('operation_resources')}
                      WHERE run_id=r.id AND NOT {_CONFIRMED_RESOURCE_RELEASE_SQL})
                  AND NOT EXISTS (SELECT 1 FROM {_common._table('operation_settlement_receipts')} receipt
                      JOIN {_common._table('operation_settlement_cleanup')} job ON job.receipt_id=receipt.id
                      WHERE receipt.domain_id=%s AND receipt.permit_id=p.permit_id
                        AND receipt.execution_id=p.execution_id AND job.action_kind='resource_release'
                        AND job.state NOT IN ('done','superseded'))'''
            else:
                routes = _route_index(route_proof, origin)
                if not routes:
                    return False
                pooled = any('proxy_pool_child' in route['payload'] for route in routes.values())
                projection = _route_projection(permit_schema, pooled=pooled)
                before, after = (list(routes), origin['ticket_id'], domain.domain_id), ()
                remaining = 'AND r.execution_id=p.execution_id'
            cur.execute(f'''SELECT {projection} FROM {permit_schema}."operation_execution_permits" p
                JOIN {_common._table('operation_runs')} r ON r.id=p.run_id
                JOIN {_common._table('operation_tasks')} t ON t.id=r.task_id
                WHERE p.permit_id=%s AND p.execution_id=%s AND p.execution_key=%s
                  AND p.released_at IS NULL AND p.verification_state='alive'
                  AND p.metadata->'settlement_ticket'=%s::jsonb
                  AND r.id=%s AND r.run_uuid=%s AND t.id=%s AND t.task_uuid=%s
                  AND r.account_id=%s AND r.resource_family=%s
                  AND (r.execution_id=p.execution_id OR (
                      r.execution_id IS NULL AND r.status='queued' AND EXISTS (
                          SELECT 1 FROM {_common._table('operation_settlement_receipts')} defer
                          WHERE defer.domain_id=%s AND defer.ticket_id=%s AND defer.permit_id=p.permit_id
                            AND defer.execution_id=p.execution_id AND defer.task_id=t.id
                            AND defer.run_id=r.id AND defer.run_uuid=r.run_uuid
                            AND defer.transition_kind='defer' AND defer.actual_result->>'status'='queued')))
                  AND EXISTS (SELECT 1 FROM {_common._table('operation_settlement_domains')}
                      WHERE domain_id=%s AND operation_schema=%s AND permit_schema=%s
                        AND schema_version=%s AND capabilities @> %s::jsonb)
                  AND (SELECT count(*)=1 AND bool_and(scope_key=%s AND units=1 AND limit_snapshot=1)
                       FROM {permit_schema}."operation_execution_permit_scopes"
                       WHERE permit_id=p.permit_id AND scope_kind='account')
                  {remaining}''',
                (*before, origin['permit_id'], origin['execution_id'], origin['execution_key'], _json(origin),
                 origin['run_id'], origin['run_uuid'], origin['task_id'], origin['task_uuid'],
                 account_id, resource_family, domain.domain_id, origin['ticket_id'],
                 domain.domain_id, domain.operation_schema, domain.permit_schema,
                 _RECEIPT_VERSION, _json(_CAPABILITIES), f'{account_id}:{resource_family}', *after))
            row = cur.fetchone()
            if route_proof is None or row is None:
                return row is not None
            snapshot = row['route_snapshot'] if isinstance(row, Mapping) else row[0]
            return _matches_snapshot(snapshot, routes, route_proof)


def cleanup_blocks_permit(permit_id, execution_id, *, domain, conn=None, deadline=None):
    """Absence of a durable acknowledgement is unproved, so remains blocking."""
    from psycopg.rows import dict_row
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with (_common._connect() if conn is None else nullcontext(conn)) as current, current.cursor(row_factory=dict_row) as cur:
            entity_row = entities.first(current, select(Permit.metadata_payload.label('metadata')).where(
                Permit.permit_id == str(permit_id), Permit.execution_id == str(execution_id)), permit_schema=domain.permit_schema)
            permit = entity_row
            metadata = _common._decode(permit.get('metadata')) if permit else {}
            ticket = (metadata or {}).get('settlement_ticket') or {}
            if (ticket.get('version') != 1 or str(ticket.get('domain_id')) != str(domain.domain_id)
                    or str(ticket.get('permit_id')) != str(permit_id)
                    or str(ticket.get('execution_id')) != str(execution_id)):
                return True
            entity_row = entities.first(current, select(Receipt.id, Receipt.run_id).where(Receipt.domain_id == domain.domain_id,
                Receipt.permit_id == str(permit_id), Receipt.execution_id == str(execution_id), Receipt.run_uuid == str(ticket['run_uuid']),
                Receipt.ticket_id == str(ticket['ticket_id'])))
            receipt = entity_row
            if not receipt:
                entity_row = entities.first(current, select(*entities.columns(Disposition)).where(Disposition.domain_id == domain.domain_id,
                    Disposition.permit_id == str(permit_id), Disposition.execution_id == str(execution_id),
                    Disposition.run_uuid == str(ticket['run_uuid']), Disposition.ticket_id == str(ticket['ticket_id'])))
                disposition = entity_row
                if not disposition:
                    return True
                result = _common._decode(disposition['result'])
                valid=(
                    isinstance(result, dict) and _digest(result) == disposition['result_digest']
                    and result.get('original_intent_committed') is False
                    and disposition.get('original_intent_committed') is False
                    and disposition.get('disposition_kind') in {'orphan_recovery','live_superseded'}
                )
                if not valid:
                    return True
                entity_row = entities.first(current, select(Resource.id).where(Resource.run_id == int(disposition['run_id']),
                    Resource.state != 'released').limit(1))
                if entity_row is not None:
                    return True
                return (result.get('resource_disposition')!='no_blocking_resources'
                        and _resource_confirmation_cur(cur,disposition) is None)
            entity_row = entities.first(current, select(Cleanup.id).where(Cleanup.receipt_id == int(receipt['id']),
                Cleanup.blocks_permit, Cleanup.state.not_in(['done', 'superseded'])).limit(1))
            if entity_row is not None:
                return True
            confirmed = or_(Resource.state == 'released', and_(Resource.resource_type == 'sms_activation',
                Resource.provider == 'grizzly', Resource.state == 'completed', Resource.released_at.is_not(None)))
            entity_row = entities.first(current, select(Resource.id).where(Resource.run_id == int(receipt['run_id']), ~confirmed).limit(1))
            return entity_row is not None
