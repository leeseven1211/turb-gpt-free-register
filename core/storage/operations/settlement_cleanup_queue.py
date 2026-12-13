"""持久化清理请求、领取和诊断。"""
from __future__ import annotations

import uuid
import threading
from collections.abc import Mapping
from contextlib import contextmanager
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
            cur.execute(f'''SELECT id,origin FROM {_common._table('operation_settlement_receipts')}
                WHERE domain_id=%s AND run_uuid=%s AND execution_id=%s
                  AND permit_id=%s AND ticket_id=%s''',
                tuple(str(ticket[key]) for key in required))
            receipt = cur.fetchone()
            if not receipt:
                raise _protocol().OperationSettlementFenced('cleanup handoff requires a durable receipt')
            cur.execute(f'''SELECT * FROM {_common._table('operation_settlement_handoffs')}
                WHERE receipt_id=%s''',(int(receipt['id']),))
            existing = cur.fetchone()
            if existing:
                return _common._row(dict(existing))
            origin = _common._decode(receipt.get('origin')) or {}
            from core.operations import settlement
            if not settlement.cleanup_handoff_ready(origin):
                raise _protocol().OperationSettlementFenced('original cleanup handles have not been handed off')
            owner = origin.get('owner') or ticket.get('owner') or {}
            cur.execute(f'''INSERT INTO {_common._table('operation_settlement_handoffs')}
                (receipt_id,domain_id,run_uuid,execution_id,permit_id,ticket_id,owner,
                 callback_exited,actors_stopped,handoff_uuid)
                VALUES (%s,%s,%s,%s,%s,%s,%s::jsonb,TRUE,TRUE,%s)
                ON CONFLICT(receipt_id) DO UPDATE SET
                    callback_exited=TRUE,actors_stopped=TRUE
                RETURNING *''',
                (int(receipt['id']),str(domain.domain_id),str(ticket['run_uuid']),
                 str(ticket['execution_id']),str(ticket['permit_id']),str(ticket['ticket_id']),
                 _json(owner),uuid.uuid4().hex))
            return _common._row(dict(cur.fetchone()))


def pending_cleanup(*, domain, limit=32, deadline=None):
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            cur.execute(f'''SELECT * FROM {_common._table('operation_settlement_cleanup')}
                WHERE domain_id=%s AND state <> 'done' ORDER BY id LIMIT %s''',
                (domain.domain_id, max(1, min(1000, int(limit)))))
            return [_common._row(dict(row)) for row in cur.fetchall()]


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
        with _cleanup_read(), _common._connect() as conn, conn.cursor() as cur:
            cur.execute(f'''SELECT job.*,receipt.origin,receipt.actual_result AS settlement_actual_result,
                    handoff.receipt_id AS handoff_receipt_id
                FROM {_common._table('operation_settlement_cleanup')} job
                JOIN {_common._table('operation_settlement_receipts')} receipt ON receipt.id=job.receipt_id
                LEFT JOIN {_common._table('operation_settlement_handoffs')} handoff ON handoff.receipt_id=receipt.id
                WHERE job.domain_id=%s AND job.next_attempt_at <= now()
                  AND job.id > %s
                  AND (%s::text IS NULL OR job.permit_id=%s)
                  AND (%s::text IS NULL OR job.execution_id=%s)
                  AND (job.state='pending' OR (job.state='claimed' AND job.claim_until <= now()))
                ORDER BY job.id LIMIT 32''',
                (domain.domain_id, after_id, permit_id, permit_id, execution_id, execution_id))
            candidates = [dict(row) for row in cur.fetchall()]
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
                cur.execute(f'''UPDATE {_common._table('operation_settlement_cleanup')}
                    SET state='claimed',claim_token=%s,claim_until=now()+interval '30 seconds',attempts=attempts+1
                    WHERE id=%s AND domain_id=%s AND next_attempt_at <= now()
                      AND (state='pending' OR (state='claimed' AND claim_until <= now()))
                    RETURNING *''', (token, int(candidate['id']), domain.domain_id))
                row = cur.fetchone()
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
            cur.execute(f'''UPDATE {_common._table('operation_settlement_cleanup')}
                SET state=%s,completed_at=CASE WHEN %s THEN now() ELSE NULL END,
                    last_error_code=%s,claim_token=NULL,claim_until=NULL,
                    next_attempt_at=now()+(%s * interval '1 second'),
                    disposition=%s::jsonb
                WHERE id=%s AND domain_id=%s AND claim_token=%s AND state='claimed' RETURNING id''',
                (disposition, error_code is None, error_code,
                 max(0.0, min(5.0, float(retry_after_seconds))), _cleanup_detail(job, detail or {}),
                 int(job['id']), domain.domain_id, str(job['claim_token'])))
            return cur.fetchone() is not None


def _cleanup_identity(job):
    return {'cleanup_id': int(job['id']),
            **{name: job[name] for name in _CLEANUP_IDENTITY_FIELDS}}


def cleanup_diagnostics(*, domain, deadline=None, permit_id=None, execution_id=None, limit=32):
    """Bounded persisted diagnostics; status consumers never open a connection."""
    _verify_domain_identity(domain)
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            cur.execute(f'''SELECT id,receipt_id,run_uuid,execution_id,permit_id,action_kind,
                    resource_identity,state,attempts,last_error_code,blocks_permit,disposition,
                    GREATEST(0,EXTRACT(EPOCH FROM (next_attempt_at-now()))) AS retry_after_seconds,
                    GREATEST(0,EXTRACT(EPOCH FROM (now()-created_at))) AS age_seconds
                FROM {_common._table('operation_settlement_cleanup')}
                WHERE domain_id=%s AND completed_at IS NULL AND last_error_code IS NOT NULL
                  AND state IN ('pending','reconciliation_required')
                  AND (%s::text IS NULL OR permit_id=%s)
                  AND (%s::text IS NULL OR execution_id=%s)
                ORDER BY blocks_permit DESC,(state='reconciliation_required') DESC,next_attempt_at,id LIMIT %s''',
                (domain.domain_id, permit_id, permit_id, execution_id, execution_id,
                 max(1, min(32, int(limit)))))
            result = []
            for raw in cur.fetchall():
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
            cur.execute(f'''SELECT 1 FROM {_common._table('operation_settlement_cleanup')}
                WHERE domain_id=%s AND state <> 'done' AND state <> 'superseded'
                  AND blocks_permit LIMIT 1''', (domain.domain_id,))
            return cur.fetchone() is not None


def retry_cleanup(*, domain, identity, deadline=None):
    """Explicitly rearm one original blocked action, never a business execution."""
    _verify_domain_identity(domain)
    if (not isinstance(identity, Mapping) or not identity.get('cleanup_id')
            or any(not identity.get(key) for key in _CLEANUP_IDENTITY_FIELDS)):
        raise _protocol().OperationSettlementFenced('cleanup retry identity incomplete')
    with _common.settlement_scope(domain, deadline=deadline):
        with _common._connect() as conn, conn.cursor() as cur:
            cur.execute(f'''SELECT job.*,receipt.origin,handoff.receipt_id AS handoff_receipt_id
                FROM {_common._table('operation_settlement_cleanup')} job
                JOIN {_common._table('operation_settlement_receipts')} receipt ON receipt.id=job.receipt_id
                LEFT JOIN {_common._table('operation_settlement_handoffs')} handoff ON handoff.receipt_id=receipt.id
                WHERE job.id=%s AND job.domain_id=%s''',
                (int(identity['cleanup_id']), domain.domain_id))
            raw = cur.fetchone()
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
            cur.execute(f'''UPDATE {_common._table('operation_settlement_cleanup')}
                SET state='pending',next_attempt_at=now(),last_error_code=NULL,
                    disposition=%s::jsonb
                WHERE id=%s AND domain_id=%s AND receipt_id=%s AND run_uuid=%s
                  AND execution_id=%s AND permit_id=%s AND action_kind=%s AND resource_identity=%s
                  AND state='reconciliation_required' AND claim_token IS NULL
                  AND disposition->>'retry_blocked'='true' RETURNING id''',
                (_cleanup_detail(job, {'retry_blocked': False, 'explicit_retry': True,
                                       'previous_error_code': job.get('last_error_code')}),
                 int(job['id']), domain.domain_id,
                 *(identity[key] for key in _CLEANUP_IDENTITY_FIELDS)))
            if cur.fetchone() is None:
                raise _protocol().OperationSettlementFenced('cleanup retry claim changed')
        return {'cleanup_id': int(job['id']), 'state': 'pending'}
