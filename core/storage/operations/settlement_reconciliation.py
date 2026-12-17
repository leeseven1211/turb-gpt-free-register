"""接管已有处置以及许可释放前的尾部核验。"""
from __future__ import annotations
import json
from sqlalchemy import and_, delete, exists, or_, select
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
            remaining = deadline - now
            statement_remaining = min(remaining, statement_seconds) if statement_seconds > 0 else remaining
            lock_remaining = min(remaining, lock_seconds) if lock_seconds > 0 else remaining
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("账号隔离取证截止时间已到")
            # 同一条指令安装各自更短的预算，避免先设置锁预算又单独覆盖。
            cur.execute("SELECT set_config('statement_timeout',%s,true), set_config('lock_timeout',%s,true)", (
                str(max(1, int(min(statement_remaining, remaining) * 1000))),
                str(max(1, int(min(lock_remaining, remaining) * 1000))),
            ))
            yield cur
            cur.execute("SELECT set_config('statement_timeout',%s,true), set_config('lock_timeout',%s,true)",
                        values[:2])


def account_tail_isolated(ticket, *, domain, account_id, resource_family, deadline=None, conn=None,
                          route_proof=None) -> bool:
    """保留单项入口；与批量认领核验使用相同身份及资源判断。"""
    from .settlement_account_scope import account_tails_isolated
    return account_tails_isolated(({
        "ticket": ticket, "account_id": account_id, "resource_family": resource_family,
        "route_proof": route_proof,
    },), domain=domain, deadline=deadline, conn=conn)[0]


def cleanup_blocks_permit(permit_id, execution_id, *, domain, conn=None, deadline=None):
    """Absence of a durable acknowledgement is unproved, so remains blocking."""
    from psycopg.rows import dict_row
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with (_common._connect() if conn is None else nullcontext(conn)) as current, current.cursor(row_factory=dict_row) as cur:
            entity_row = entities.first(current, _permit_cleanup_snapshot(permit_id, execution_id, domain),
                                        permit_schema=domain.permit_schema)
            permit = entity_row
            metadata = _common._decode(permit.get('metadata')) if permit else {}
            ticket = (metadata or {}).get('settlement_ticket') or {}
            if (ticket.get('version') != 1 or str(ticket.get('domain_id')) != str(domain.domain_id)
                    or str(ticket.get('permit_id')) != str(permit_id)
                    or str(ticket.get('execution_id')) != str(execution_id)):
                return True
            if (isinstance(permit.get('metadata'), Mapping) and isinstance(ticket.get('run_uuid'), str)
                    and isinstance(ticket.get('ticket_id'), str) and permit.get('receipt_id') is not None):
                return bool(permit['cleanup_pending'] or permit['resource_pending'])
            # 历史 JSON 字符串或非字符串身份保留原解码与 str 比较路径。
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


def _permit_cleanup_snapshot(permit_id, execution_id, domain):
    """正常回执在一个快照内核验精确身份、阻断作业和物理资源。"""
    ticket = Permit.metadata_payload['settlement_ticket']
    cleanup_pending = exists(select(Cleanup.id).where(
        Cleanup.receipt_id == Receipt.id, Cleanup.blocks_permit,
        Cleanup.state.not_in(['done', 'superseded']),
    ).correlate(Receipt))
    confirmed = or_(Resource.state == 'released', and_(Resource.resource_type == 'sms_activation',
        Resource.provider == 'grizzly', Resource.state == 'completed', Resource.released_at.is_not(None)))
    resource_pending = exists(select(Resource.id).where(
        Resource.run_id == Receipt.run_id, ~confirmed,
    ).correlate(Receipt))
    return select(Permit.metadata_payload.label('metadata'), Receipt.id.label('receipt_id'),
        cleanup_pending.label('cleanup_pending'), resource_pending.label('resource_pending')) \
        .select_from(Permit).outerjoin(Receipt, and_(
            Receipt.domain_id == domain.domain_id, Receipt.permit_id == Permit.permit_id,
            Receipt.execution_id == Permit.execution_id, Receipt.run_uuid == ticket['run_uuid'].astext,
            Receipt.ticket_id == ticket['ticket_id'].astext,
        )).where(Permit.permit_id == str(permit_id), Permit.execution_id == str(execution_id))
