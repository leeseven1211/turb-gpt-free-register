"""人工导入与后台协调；注册仅领取已导入库存，不调用远端分配。"""
from __future__ import annotations

import logging
import threading
import time
import uuid
from datetime import datetime, timezone

from core.storage import records as record_store
from core.storage.email import butler_manual_imports as store
from core.operations import concurrency
from core.storage.operations.permits import current_owner

logger = logging.getLogger('core.butler_manual_import')
_ITEM_STATES = ('pending', 'submitting', 'unknown', 'imported', 'skipped', 'failed')
_FINISHED_BATCH_EXECUTIONS: set[str] = set()
_DISPATCH_LOCK = threading.RLock()
_DISPATCH_STOP = threading.Event()
_DISPATCH_WAKE = threading.Event()
_DISPATCH_THREAD = None
_BATCH_THREADS: dict[str, threading.Thread] = {}
_OWNER_RELEASE_PENDING: dict[str, dict] = {}
_DISPATCH_ERROR: str | None = None


class RemoteError(RuntimeError):
    """HTTP 边界兼容异常，不保留上游私有正文。"""


def _uuid(value, label):
    try:
        if not isinstance(value, str) or str(uuid.UUID(value)) != value:
            raise ValueError
    except (ValueError, AttributeError):
        raise ValueError('invalid_' + label) from None
    return value


def _config():
    from core.email.email_butler.manual_import_v2 import configuration
    return configuration()


def _filters(data):
    from core.email.email_butler.manual_import_v2 import filters
    return filters(data)


def options():
    from core.email.email_butler.manual_import_v2 import options as v2_options
    return v2_options()


def preview(data):
    from core.email.email_butler.manual_import_v2 import preview as v2_preview
    return v2_preview(data)


def create(data):
    from core.email.email_butler.manual_import_v2 import create as v2_create
    return v2_create(data)


def _public(row, *, conn=None):
    counts = {state: 0 for state in _ITEM_STATES}
    error_counts = {}
    for item in store.items(row['batch_id'], conn=conn):
        counts[item['status']] += 1
        code = item.get('error_code')
        if code:
            error_counts[code] = error_counts.get(code, 0) + 1
    return {'batch_id': row['batch_id'], 'request_id': row['request_id'], 'status': row['status'],
            'total': sum(counts.values()), 'requested': row['filters']['count'],
            **counts, 'counts': counts,
            'completed': counts['imported'] + counts['skipped'] + counts['failed'] + counts['unknown'],
            'can_retry': row['status'] != 'cancelled' and bool(counts['pending'] or counts['submitting'] or counts['unknown']),
            'can_cancel': row['status'] not in {'completed', 'cancelled'},
            'cancelled_at': row.get('cancelled_at'),
            'blocked_by': list(row.get('concurrency_blocked_by') or []),
            'error_counts': error_counts, 'error_code': row.get('error_code'),
            'created_at': row.get('created_at'), 'updated_at': row.get('updated_at')}


def get(batch_id):
    return _public(store.batch(_uuid(batch_id, 'batch_id')))


def retry(batch_id):
    row = store.batch(_uuid(batch_id, 'batch_id'))
    # The worker owns status changes under a database session lock. Merely
    # requesting a retry cannot race a live worker or replace its execution.
    public = _public(row)
    if public['can_retry']:
        _launch(batch_id)
    return public


def cancel(batch_id):
    """终止后续导入；原请求、在途回执和已导入邮箱继续保留，不自动退租。"""
    batch_id = _uuid(batch_id, 'batch_id')
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, 'butler-manual-import:' + batch_id)
        row = store.batch(batch_id, conn=conn)
        if row['status'] not in {'completed', 'cancelled'}:
            changes = {'status': 'cancelled', 'cancelled_at': datetime.now(timezone.utc).isoformat(),
                       'concurrency_blocked_by': [], 'dispatch_requested': False}
            record_store.patch_row(record_store.EMAIL_BUTLER_IMPORT_BATCHES, row['id'], changes, conn=conn)
            row.update(changes)
        return _public(row, conn=conn)


def _patch_active_batch(batch, changes, *, conn=None):
    """晚到的协调者和等待状态不能覆盖用户已终止的批次。"""
    return record_store.claim_row(record_store.EMAIL_BUTLER_IMPORT_BATCHES, batch['id'],
                                  changes=changes, guard="status <> 'cancelled'", conn=conn)


def _launch(batch_id):
    """Compatibility name for durable retry acceptance; never starts a thread."""
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, 'butler-manual-import:' + batch_id)
        current = store.batch(batch_id, conn=conn)
        if not _batch_owner_active(current):
            store.request_execution(batch_id, conn=conn)
    notify_dispatch()


def notify_dispatch():
    _DISPATCH_WAKE.set()


def _execution_allowed():
    from core.runtime import process
    context = process.get_runtime_context()
    return context is None or process.execution_admitted()


def dispatch_pending_once(*, limit=20, max_batches=4):
    """Bounded worker-only polling; the Event is an optional local hint."""
    if _DISPATCH_STOP.is_set() or not _execution_allowed():
        return 0
    scheduled = 0
    for row in store.pending_batches(limit=limit):
        if _DISPATCH_STOP.is_set() or not _execution_allowed():
            break
        batch_id = row['batch_id']
        with _DISPATCH_LOCK:
            if _DISPATCH_STOP.is_set() or not _execution_allowed():
                break
            if len(_BATCH_THREADS) >= max(1, int(max_batches)):
                break
            if batch_id in _BATCH_THREADS:
                continue

            def run(value=batch_id):
                try:
                    _run_batch(value)
                finally:
                    with _DISPATCH_LOCK:
                        _BATCH_THREADS.pop(value, None)
                    notify_dispatch()

            thread = threading.Thread(target=run, name='butler-import-' + batch_id[:8], daemon=True)
            _BATCH_THREADS[batch_id] = thread
            try:
                thread.start()
            except BaseException:
                _BATCH_THREADS.pop(batch_id, None)
                raise
            scheduled += 1
    return scheduled


def _flush_owner_releases():
    with _DISPATCH_LOCK:
        pending = list(_OWNER_RELEASE_PENDING.values())
    for batch in pending:
        try:
            _release_batch_owner_record(batch)
        except Exception:
            continue
        with _DISPATCH_LOCK:
            _OWNER_RELEASE_PENDING.pop(batch['worker_execution_id'], None)
            _FINISHED_BATCH_EXECUTIONS.discard(batch['worker_execution_id'])


def start_dispatcher(*, interval_seconds=1.0):
    """Explicit composition hook; importing/accepting never calls this."""
    global _DISPATCH_THREAD, _DISPATCH_ERROR
    from core.runtime import process
    context = process.get_runtime_context()
    if context is not None and not context.executes:
        return False
    with _DISPATCH_LOCK:
        if _DISPATCH_THREAD is not None and _DISPATCH_THREAD.is_alive():
            return False
        _DISPATCH_STOP.clear()
        _DISPATCH_ERROR = None
        def loop():
            global _DISPATCH_ERROR
            while True:
                _DISPATCH_WAKE.clear()
                _flush_owner_releases()
                with _DISPATCH_LOCK:
                    draining = _DISPATCH_STOP.is_set()
                    if draining and not _BATCH_THREADS and not _OWNER_RELEASE_PENDING:
                        return
                try:
                    if not draining:
                        dispatch_pending_once()
                    _DISPATCH_ERROR = None
                except Exception:
                    _DISPATCH_ERROR = 'import_dispatch_unavailable'
                    logger.warning('Butler 持久导入队列暂不可用，原请求保留')
                _DISPATCH_WAKE.wait(max(0.05, float(interval_seconds)))
        _DISPATCH_THREAD = threading.Thread(target=loop, name='butler-import-dispatcher', daemon=True)
        _DISPATCH_THREAD.start()
        return True


def stop_dispatcher(*, timeout=2.0):
    """Close admission and wait within one budget; never cancel a batch."""
    deadline = time.monotonic() + max(0.0, float(timeout))
    with _DISPATCH_LOCK:
        _DISPATCH_STOP.set()
        _DISPATCH_WAKE.set()
        threads = [*_BATCH_THREADS.values(), _DISPATCH_THREAD]
    for thread in threads:
        if thread is not None and thread is not threading.current_thread():
            thread.join(max(0.0, deadline - time.monotonic()))
    # Failed releases remain explicit ownership cleanup, not detached threads.
    with _DISPATCH_LOCK:
        return not _OWNER_RELEASE_PENDING and not any(thread and thread.is_alive() for thread in threads)


def dispatcher_status():
    with _DISPATCH_LOCK:
        alive = bool(_DISPATCH_THREAD and _DISPATCH_THREAD.is_alive())
        return {'started': _DISPATCH_THREAD is not None, 'alive': alive,
                'stopping': _DISPATCH_STOP.is_set(), 'active_batches': len(_BATCH_THREADS),
                'pending_owner_releases': len(_OWNER_RELEASE_PENDING), 'error_code': _DISPATCH_ERROR}


from .manual_import_execution import (
    reconcile_interrupted as reconcile_interrupted,
    _batch_owner_active as _batch_owner_active,
    _claim_batch_owner as _claim_batch_owner,
    _release_batch_owner_record as _release_batch_owner_record,
    _release_batch_owner as _release_batch_owner,
    _patch_item as _patch_item,
    _batch_error_code as _batch_error_code,
    _record_item_error as _record_item_error,
    _wait_import_execution as _wait_import_execution,
    _run_batch as _run_batch,
)
