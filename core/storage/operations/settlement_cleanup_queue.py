"""持久化清理请求、领取和诊断。"""
from __future__ import annotations
import json
from datetime import timedelta
from sqlalchemy import and_, bindparam, extract, func, literal_column, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from core.storage.orm import runtime_access as entities
from core.storage.orm.settlement_entities import SettlementReceipt as Receipt, SettlementCleanup as Cleanup, SettlementHandoff as Handoff

import uuid
import threading
from collections.abc import Mapping
from contextlib import contextmanager, ExitStack
from psycopg import OperationalError
from core.storage.operations import common as _common
from core.storage.operations.settlement_identity import _json, _protocol, _thaw, _verify_domain_identity
from core.storage.operations.settlement_run_log import TEAM_LOG_CURSOR


_CLEANUP_SCAN_CURSORS: dict[str,int] = {}


_CLEANUP_SCAN_LOCK = threading.Lock()


_CLEANUP_IDENTITY_FIELDS = (
    'receipt_id', 'run_uuid', 'execution_id', 'permit_id', 'action_kind', 'resource_identity',
)


def mark_cleanup_handoff(ticket, *, domain, deadline=None):
    """Persist the coordinator's irreversible callback/actor transfer proof.

    The execution coordinator's exact registry/ticket is the authority;
    callers cannot supply their own boolean proof or executable handler.
    """
    _verify_domain_identity(domain)
    ticket = _thaw(ticket)
    required = ('domain_id','run_uuid','execution_id','permit_id','ticket_id')
    if (str(ticket.get('domain_id')) != str(domain.domain_id)
            or any(not ticket.get(key) for key in required)):
        raise _protocol().OperationSettlementFenced('invalid cleanup handoff proof')
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            entity_row = entities.first(conn, select(Receipt.id, Receipt.origin).where(*(
                getattr(Receipt, key) == str(ticket[key]) for key in required)))
            receipt = entity_row
            if not receipt:
                raise _protocol().OperationSettlementFenced('cleanup handoff requires a durable receipt')
            entity_row = entities.first(conn, select(*entities.columns(Handoff)).where(Handoff.receipt_id == int(receipt['id'])))
            existing = entity_row
            if existing:
                return _common._row(dict(existing))
            origin = _common._decode(receipt.get('origin')) or {}
            from core.operations import settlement
            if not settlement.cleanup_handoff_ready(origin):
                raise _protocol().OperationSettlementFenced('original cleanup handles have not been handed off')
            owner = origin.get('owner') or ticket.get('owner') or {}
            entity_row = entities.first(conn, insert(Handoff).values(receipt_id=int(receipt['id']),
                domain_id=str(domain.domain_id), run_uuid=str(ticket['run_uuid']), execution_id=str(ticket['execution_id']),
                permit_id=str(ticket['permit_id']), ticket_id=str(ticket['ticket_id']), owner=json.loads(_json(owner)),
                callback_exited=True, actors_stopped=True, handoff_uuid=uuid.uuid4().hex).on_conflict_do_update(
                index_elements=[Handoff.receipt_id], set_={'callback_exited': True, 'actors_stopped': True},
            ).returning(*entities.columns(Handoff)))
            return _common._row(dict(entity_row))


def pending_cleanup(*, domain, limit=32, deadline=None):
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            entity_rows = entities.rows(conn, select(*entities.columns(Cleanup)).where(
                Cleanup.domain_id == domain.domain_id, Cleanup.state != 'done').order_by(Cleanup.id).limit(max(1, min(1000, int(limit)))))
            return [_common._row(dict(row)) for row in entity_rows]


def _cleanup_handoff_ready(origin):
    from core.storage.operations import permits
    owner = dict(origin.get('owner') or {})
    owner.pop('thread_id', None)
    if not owner:
        return False
    liveness = permits.owner_liveness(owner)
    if liveness == 'exited':
        return True
    if (owner.get('host_id') == permits.current_owner().get('host_id')
            and owner.get('pid') == permits.current_owner().get('pid')):
        from core.operations import settlement
        ready = getattr(settlement, 'cleanup_handoff_ready', None)
        return bool(ready is not None and ready(origin))
    return False


@contextmanager
def _cleanup_read():
    """The guarded phase can fail without claiming a cleanup action."""
    try:
        yield
    except (TimeoutError, OperationalError) as exc:
        if not _protocol().classify_failure(exc)[1]:
            raise _protocol().CleanupDiagnosticReadUnavailable() from exc
        raise


def _claim_cleanup(*, domain, deadline=None, permit_id=None, execution_id=None):
    # Never hold a database lock while checking local registry/liveness. Callback
    # exit is irreversible; the final claim is a bounded exact-row CAS.
    _verify_domain_identity(domain)
    with _CLEANUP_SCAN_LOCK:
        after_id=_CLEANUP_SCAN_CURSORS.get(str(domain.domain_id),0) if permit_id is None else 0
    with _common.settlement_scope(domain, deadline=deadline):
        stack = ExitStack()
        try:
            with _cleanup_read():
                conn = stack.enter_context(_common._connect())
                stack.enter_context(conn.cursor())
                entity_rows = entities.rows(conn, select(*entities.columns(Cleanup), Receipt.origin,
                    Receipt.actual_result.label('settlement_actual_result'), Handoff.receipt_id.label('handoff_receipt_id')).join(
                    Receipt, Receipt.id == Cleanup.receipt_id).outerjoin(Handoff, Handoff.receipt_id == Receipt.id).where(
                    Cleanup.domain_id == domain.domain_id, Cleanup.next_attempt_at <= func.now(), Cleanup.id > after_id,
                    or_(permit_id is None, Cleanup.permit_id == permit_id),
                    or_(execution_id is None, Cleanup.execution_id == execution_id),
                    or_(Cleanup.state == 'pending', and_(Cleanup.state == 'claimed', Cleanup.claim_until <= func.now())),
                ).order_by(Cleanup.id).limit(32))
                candidates = [dict(row) for row in entity_rows]
            if permit_id is not None:
                for idx, candidate in enumerate(candidates):
                    if not candidate.get('handoff_receipt_id'):
                        candidates = candidates[idx:]
                        break
                    token = uuid.uuid4().hex
                    entity_row = entities.first(conn, update(Cleanup).where(Cleanup.id == int(candidate['id']),
                        Cleanup.domain_id == domain.domain_id, Cleanup.next_attempt_at <= func.now(),
                        or_(Cleanup.state == 'pending', and_(Cleanup.state == 'claimed', Cleanup.claim_until <= func.now())),
                    ).values(state='claimed', claim_token=token, claim_until=func.now() + timedelta(seconds=30),
                        attempts=Cleanup.attempts + 1).returning(*entities.columns(Cleanup)))
                    if entity_row:
                        return {**dict(entity_row), 'settlement_actual_result': candidate['settlement_actual_result']}
                else:
                    candidates = []
        finally:
            stack.close()
        if permit_id is None:
            with _CLEANUP_SCAN_LOCK:
                # Keyset scan wraps after the high-water mark; otherwise a
                # newly handoff-confirmed low-id job could remain starved.
                _CLEANUP_SCAN_CURSORS[str(domain.domain_id)]=int(candidates[-1]['id']) if candidates else 0
        for candidate in candidates:
            if not candidate.get('handoff_receipt_id') and not _cleanup_handoff_ready(_common._decode(candidate['origin']) or {}):
                continue
            token = uuid.uuid4().hex
            with _common._connect() as conn, conn.cursor() as cur:
                entity_row = entities.first(conn, update(Cleanup).where(Cleanup.id == int(candidate['id']),
                    Cleanup.domain_id == domain.domain_id, Cleanup.next_attempt_at <= func.now(),
                    or_(Cleanup.state == 'pending', and_(Cleanup.state == 'claimed', Cleanup.claim_until <= func.now())),
                ).values(state='claimed', claim_token=token, claim_until=func.now() + timedelta(seconds=30),
                    attempts=Cleanup.attempts + 1).returning(*entities.columns(Cleanup)))
                row = entity_row
                if row:
                    return {**dict(row), 'settlement_actual_result': candidate['settlement_actual_result']}
        return None


def _cleanup_detail(job, detail):
    # 自动重试与显式重试都保留原始起点，写入未确认时不能推进到新文件尾。
    if job.get('action_kind') == 'run_log':
        original = _common._decode(job.get('disposition'))
        if isinstance(original, Mapping) and TEAM_LOG_CURSOR in original:
            return _json({**detail, TEAM_LOG_CURSOR: original[TEAM_LOG_CURSOR]})
    return _json(detail)


def _complete_cleanup(job, *, domain, error_code=None, deadline=None, disposition='done', detail=None,
                      retry_after_seconds=0.0):
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            entity_row = entities.first(conn, update(Cleanup).where(Cleanup.id == int(job['id']),
                Cleanup.domain_id == domain.domain_id, Cleanup.claim_token == str(job['claim_token']), Cleanup.state == 'claimed',
            ).values(state=disposition, completed_at=func.now() if error_code is None else None, last_error_code=error_code,
                claim_token=None, claim_until=None, next_attempt_at=func.now() + bindparam('retry_seconds',
                max(0.0, min(5.0, float(retry_after_seconds)))) * literal_column("interval '1 second'"),
                disposition=json.loads(_cleanup_detail(job, detail or {}))).returning(Cleanup.id))
            return entity_row is not None


def _cleanup_identity(job):
    return {'cleanup_id': int(job['id']),
            **{name: job[name] for name in _CLEANUP_IDENTITY_FIELDS}}


def cleanup_diagnostics(*, domain, deadline=None, permit_id=None, execution_id=None, limit=32):
    """Bounded persisted diagnostics; status consumers never open a connection."""
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            entity_rows = entities.rows(conn, select(*[getattr(Cleanup, name) for name in (
                'id', 'receipt_id', 'run_uuid', 'execution_id', 'permit_id', 'action_kind', 'resource_identity',
                'state', 'attempts', 'last_error_code', 'blocks_permit', 'disposition')],
                func.greatest(0, extract('epoch', Cleanup.next_attempt_at - func.now())).label('retry_after_seconds'),
                func.greatest(0, extract('epoch', func.now() - Cleanup.created_at)).label('age_seconds')).where(
                Cleanup.domain_id == domain.domain_id, Cleanup.completed_at.is_(None), Cleanup.last_error_code.is_not(None),
                Cleanup.state.in_(['pending', 'reconciliation_required']),
                or_(permit_id is None, Cleanup.permit_id == permit_id),
                or_(execution_id is None, Cleanup.execution_id == execution_id),
            ).order_by(Cleanup.blocks_permit.desc(), (Cleanup.state == 'reconciliation_required').desc(),
                Cleanup.next_attempt_at, Cleanup.id).limit(max(1, min(32, int(limit)))))
            result = []
            for raw in entity_rows:
                row = dict(raw)
                detail = _common._decode(row.get('disposition')) or {}
                blocked = row['state'] == 'reconciliation_required' and detail.get('retry_blocked') is True
                result.append({
                    'cleanup_id': int(row['id']), 'state': row['state'], 'blocked': blocked,
                    'error_code': row['last_error_code'], 'blocks_permit': bool(row['blocks_permit']),
                    'attempts': int(row['attempts']), 'identity': _cleanup_identity(row),
                    'retry_after_seconds': max(0.0, float(row['retry_after_seconds'])),
                    'age_seconds': max(0.0, float(row['age_seconds'])),
                })
            return result


def has_unfinished_blocking_cleanup(*, domain, deadline=None):
    """Check for unfinished actions, including those that cannot be claimed yet."""
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            entity_row = entities.first(conn, select(Cleanup.id).where(Cleanup.domain_id == domain.domain_id,
                Cleanup.state != 'done', Cleanup.state != 'superseded', Cleanup.blocks_permit).limit(1))
            return entity_row is not None


def retry_cleanup(*, domain, identity, deadline=None):
    """Explicitly rearm one original blocked action, never a business execution."""
    _verify_domain_identity(domain)
    if (not isinstance(identity, Mapping) or not identity.get('cleanup_id')
            or any(not identity.get(key) for key in _CLEANUP_IDENTITY_FIELDS)):
        raise _protocol().OperationSettlementFenced('cleanup retry identity incomplete')
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            entity_row = entities.first(conn, select(*entities.columns(Cleanup), Receipt.origin,
                Handoff.receipt_id.label('handoff_receipt_id')).join(Receipt, Receipt.id == Cleanup.receipt_id).outerjoin(
                Handoff, Handoff.receipt_id == Receipt.id).where(Cleanup.id == int(identity['cleanup_id']),
                Cleanup.domain_id == domain.domain_id))
            raw = entity_row
        if raw is None:
            raise _protocol().OperationSettlementFenced('cleanup retry original job missing')
        job = dict(raw)
        if any(str(job[key]) != str(identity[key]) for key in _CLEANUP_IDENTITY_FIELDS):
            raise _protocol().OperationSettlementFenced('cleanup retry original job changed')
        origin = _common._decode(job['origin']) or {}
        for key in ('domain_id', 'run_uuid', 'execution_id', 'permit_id'):
            if str(origin.get(key) or '') != str(job[key]):
                raise _protocol().OperationSettlementFenced('cleanup retry receipt binding changed')
        if not job.get('handoff_receipt_id') and not _cleanup_handoff_ready(origin):
            raise _protocol().OperationSettlementFenced('cleanup retry actor handoff unproved')
        if job['state'] in ('done', 'superseded'):
            return {'cleanup_id': int(job['id']), 'state': job['state']}
        detail = _common._decode(job.get('disposition')) or {}
        if (job['state'] == 'pending' and detail.get('explicit_retry') is True
                and job.get('claim_token') is None):
            return {'cleanup_id': int(job['id']), 'state': 'pending'}
        if job['state'] != 'reconciliation_required' or detail.get('retry_blocked') is not True:
            raise _protocol().OperationSettlementFenced('cleanup retry original job not blocked')
        # Recheck the immutable binding and block state in the write CAS. Actor
        # handoff is irreversible and was checked without holding a SQL lock.
        with _common._connect() as conn, conn.cursor() as cur:
            entity_row = entities.first(conn, update(Cleanup).where(Cleanup.id == int(job['id']),
                Cleanup.domain_id == domain.domain_id, *(getattr(Cleanup, key) == identity[key]
                    for key in _CLEANUP_IDENTITY_FIELDS), Cleanup.state == 'reconciliation_required',
                Cleanup.claim_token.is_(None), Cleanup.disposition['retry_blocked'].astext == 'true',
            ).values(state='pending', next_attempt_at=func.now(), last_error_code=None, disposition=json.loads(
                _cleanup_detail(job, {'retry_blocked': False, 'explicit_retry': True,
                                     'previous_error_code': job.get('last_error_code')}))).returning(Cleanup.id))
            if entity_row is None:
                raise _protocol().OperationSettlementFenced('cleanup retry claim changed')
        return {'cleanup_id': int(job['id']), 'state': 'pending'}
