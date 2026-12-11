"""保留本地永久服务事实；仅退租通过 Butler v2 持久发送。"""
from __future__ import annotations

import logging
import os
import re
import threading

from core.email.email_butler.service_fact_publication import (
    _address,
    _new_route as _new_route,
    enqueue_import as enqueue_import,
    enqueue_import_many as enqueue_import_many,
    enqueue_return as enqueue_return,
    enqueue_return_many as enqueue_return_many,
    permanent_tags as permanent_tags,
    publish_import_delivered,
    publish_import_local,
)
from core.storage import records as store
from core.storage.email import butler_service_queue as queue
from core.storage.email.butler_service_queue import claim_next as _claim_next, summary as summary

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_worker = None
_stop = threading.Event()


def validate_fact(value, *, expected_address=None):
    if (not isinstance(value, dict) or value.get('service') != 'openai'
            or value.get('ever_imported') is not True or value.get('permanent') is not True):
        raise ValueError('service_fact_receipt_invalid: Butler 未确认永久 OpenAI 导入事实')
    if expected_address and value.get('address') != _address(expected_address):
        raise ValueError('service_fact_receipt_mismatch: Butler 永久事实完整地址不一致')
    return {'service': 'openai', 'ever_imported': True, 'permanent': True,
            **({'address': _address(expected_address)} if expected_address else {})}


def _public(row):
    error = row.get('error_code')
    retained = row['kind'] == 'return' and error in {
        'registration_confirmed', 'registration_result_unverified', 'registration_active'}
    messages = {
        'registration_confirmed': '本地已移除，注册成功已确认，已保留原租约',
        'registration_result_unverified': '本地已移除，注册结果未确认，已保留原租约',
        'registration_active': '本地已移除，任务仍在执行，暂不退还原租约',
    }
    message = messages.get(error, '') if row['kind'] == 'return' else ''
    if row['kind'] == 'return' and not message:
        message = {'pending': '本地已移除，原租约退还处理中',
                   'sending': '本地已移除，原租约退还处理中',
                   'delivered': '本地已移除，原租约已退还',
                   'blocked': '本地已移除，原租约尚未退还'}.get(row['state'], '')
    return {'source': row['source'], 'email': row['address_norm'], 'kind': row['kind'],
            'state': row['state'], 'error_code': error, 'lease_retained': retained, 'message': message,
            'permanent': row['kind'] == 'return' or row['state'] in {'delivered', 'local_only'},
            'scope': 'local' if row['state'] == 'local_only' else 'remote',
            'updated_at': row.get('updated_at')}


def sync_status(source, email):
    row = queue.read_latest_event(source, _address(email))
    return _public(row) if row else {'state': 'not_required', 'kind': 'return', 'error_code': None, 'permanent': True}


def list_sync(limit=100):
    return [_public(row) for row in queue.list_events(max(1, min(int(limit), 500)))]


def pending_count(source, emails):
    with store.transaction() as conn, conn.cursor() as cur:
        return queue.pending_count(source, sorted({_address(value) for value in emails}), cur=cur)


def retry(source, email, kind):
    if kind not in {'import', 'return'}:
        raise ValueError('service_sync_kind_invalid: 同步类型无效')
    return queue.retry_event(source, _address(email), kind)


def _finish(event, *, delivered=False, blocked=False, local_only=False, error=None, status_code=None):
    with store.transaction() as conn, conn.cursor() as cur:
        owned, row = queue.lock_finish_target(event, conn=conn, cur=cur)
        if not owned:
            return
        state = 'local_only' if local_only else 'delivered' if delivered else 'blocked' if blocked else 'pending'
        if local_only and event['kind'] == 'import':
            publish_import_local(event, row, conn=conn)
        if delivered and event['kind'] == 'import':
            publish_import_delivered(event, row, conn=conn)
        queue.finish_event(event, state, error, status_code, delivered=delivered, conn=conn)


def _delivery_error(exc, kind):
    """按故障层归类，只保存错误码，不持久化远端正文或带凭据地址。"""
    import requests
    prefix = 'service_fact' if kind == 'import' else 'return'
    code = str(getattr(exc, 'error_code', '') or '')
    if not code and isinstance(exc, ValueError):
        code = str(exc).split(':', 1)[0]
    if re.fullmatch(r'[a-z][a-z0-9_]{1,100}', code):
        return code
    cause = exc.__cause__ or exc
    if isinstance(cause, requests.Timeout):
        return prefix + '_timeout'
    if isinstance(cause, requests.ConnectionError):
        return prefix + '_connection_failed'
    status = getattr(exc, 'status_code', None)
    if isinstance(status, int):
        return prefix + '_http_' + str(status)
    return prefix + '_response_invalid' if isinstance(cause, ValueError) else prefix + '_delivery_failed'


def dispatch_once():
    from core.runtime.execution_access import execution_support_allowed
    if not execution_support_allowed():
        return False
    event = _claim_next()
    if not event:
        return False
    if event['kind'] == 'import':
        _finish(event, local_only=True, error='service_facts_unsupported')
        return True
    try:
        from config.runtime import read_persisted_values
        from core.email.email_butler import client
        from core.storage.email.deletion import lease_return_block_reason

        # 删除可先隐藏素材；与成功落库共享地址锁，退租前再次核对。
        # _finish 会获取池行锁，必须在退出本事务后调用，保持统一取锁顺序。
        with store.transaction() as conn:
            pool = queue.lock_return_pool(event, conn=conn)
            evidence = event.get('return_evidence') or {}
            unused = (isinstance(evidence, dict) and evidence.get('version') == 1
                and evidence.get('pool_status') == 'available' and not evidence.get('used_at'))
            safety_reason = lease_return_block_reason(event['address_norm'], conn=conn, pool=pool,
                account_id=(pool or {}).get('registered_account_id'), unused_inventory=unused)
            if safety_reason:
                result = None
            else:
                result = _return_original_lease(event, client, read_persisted_values)
        if safety_reason:
            _finish(event, local_only=safety_reason != 'registration_active', error=safety_reason)
            return True
        if result.get('ok') is False:
            code = str(result.get('error_code') or 'return_response_invalid')
            if not re.fullmatch(r'[a-z][a-z0-9_]{1,100}', code):
                code = 'return_response_invalid'
            unknown = result.get('request_unknown') is True
            retryable = result.get('retryable') is True
            _finish(event, blocked=not unknown and not retryable, error=code, status_code=result.get('status_code'))
            return True
        if (result.get('email') != event['address_norm'] or result.get('service') != 'openai'
                or result.get('released') is not True):
            raise ValueError('return_receipt_mismatch')
        _finish(event, delivered=True)
    except Exception as exc:
        status = getattr(exc, 'status_code', None)
        code = _delivery_error(exc, event['kind'])
        _finish(event, blocked=isinstance(status, int) and 400 <= status < 500 and status not in {408, 425, 429},
                error=code, status_code=status)
    return True


def _return_original_lease(event, client, read_persisted_values):
    key = str(read_persisted_values().get(event.get('credential_ref')) or os.environ.get(event.get('credential_ref') or '', '') or '')
    if not key or not event.get('api_base'):
        return {'ok': False, 'error_code': 'original_credential_missing'}
    return client.return_account(event['address_norm'], service='openai',
        api_base=event['api_base'], api_key=key,
        acquisition_id=event['payload'].get('acquisition_id') or '',
        lease_id=event['payload'].get('lease_id') or '',
        client_id=event['payload'].get('client_id') or '')


def worker_status():
    return {**worker_runtime_status(), 'counts': summary()}


def _run():
    while not _stop.is_set():
        try:
            if dispatch_once():
                continue
        except Exception as exc:
            logger.warning('邮箱服务同步暂不可用：%s', type(exc).__name__)
        _stop.wait(3)


def start_worker():
    from core.runtime.execution_access import component_start_allowed
    if not component_start_allowed():
        return False
    global _worker
    with _lock:
        if _worker and _worker.is_alive():
            return False
        store.init()
        _stop.clear()
        _worker = threading.Thread(target=_run, name='email-service-sync', daemon=True)
        _worker.start()
        return True


def stop_worker(timeout: float = 3.0) -> bool:
    from core.runtime.periodic import StopBudget, join_stopped
    global _worker
    budget = StopBudget(timeout)
    _stop.set()
    if not _lock.acquire(timeout=budget.remaining()):
        return False
    try:
        thread = _worker
    finally:
        _lock.release()
    if not join_stopped(thread, budget):
        return False
    if not _lock.acquire(timeout=budget.remaining()):
        return False
    try:
        if _worker is thread:
            _worker = None
        return not bool(_worker and _worker.is_alive())
    finally:
        _lock.release()


def worker_runtime_status() -> dict:
    """Local lifecycle facts; readiness must not query outbox payloads."""
    with _lock:
        thread = _worker
        alive = bool(thread and thread.is_alive())
        stopping = alive and _stop.is_set()
        return {"started": thread is not None, "alive": alive,
                "running": alive and not stopping, "idle": False,
                "stopping": stopping,
                "state": "stopping" if stopping else "running" if alive else "stopped"}
