"""有界并行推进原执行的结算责任，显式持有 Future 与真实工作线程。"""
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar

_MANAGED_PROGRESS = ContextVar("settlement_managed_progress", default=False)
_REFILLING = ContextVar("settlement_refilling_workers", default=False)


def managed_progress():
    return _MANAGED_PROGRESS.get()


def pending(owner):
    return len(owner._CLEANUP_FUTURES)


def start(owner):
    """调用方持有登记锁；旧池未完全退出时禁止建立新代。"""
    if owner._CLEANUP_POOL is not None:
        return not owner._CLEANUP_STOPPING
    owner._CLEANUP_STOPPING = False
    owner._CLEANUP_POOL = ThreadPoolExecutor(max_workers=8, thread_name_prefix="operation-settlement-work")
    return True


def ready(owner, item):
    return (not item.released and not item.inflight and not item._release_inflight
            and not item._blocked_error and item.next_attempt <= owner.time.monotonic()
            and item.callback_exited and not item.callback_active
            and (item._reconcile_required or owner._precleanup_pending(item) or owner._has_authority(item)))


def dispatch(owner, item):
    """未提交回执仍由原线程重试，已移交的清理与补偿交给有限工作槽。"""
    with owner._LOCK:
        if item in owner._CLEANUP_FUTURES:
            return True
        pooled = (item.callback_exited and not item.callback_active
                  and (item._reconcile_required or owner._precleanup_pending(item) or owner._has_authority(item)))
    if pooled:
        schedule(owner, item)
    return pooled


def _execute(owner, item):
    with owner._LOCK:
        if owner._STOP:
            return
    token = _MANAGED_PROGRESS.set(True)
    try:
        owner._progress(item)
    finally:
        _MANAGED_PROGRESS.reset(token)


def _completed(owner, item, future):
    with owner._CONDITION:
        if owner._CLEANUP_FUTURES.get(item) is not future:
            owner._CARRIER_ERROR = "settlement_worker_identity_conflict"
        else:
            owner._CLEANUP_FUTURES.pop(item)
        if not future.cancelled() and future.exception() is not None:
            owner._CARRIER_ERROR = "settlement_worker_failed"
        elif future.cancelled() and not owner._STOP:
            owner._CARRIER_ERROR = "settlement_worker_cancelled"
        owner._update_admission()
        owner._CONDITION.notify_all()
        _refill(owner)


def _refill(owner):
    """只接续显式待办，防止无进展责任在完成回调中反复自排。"""
    if _REFILLING.get() or owner._STOP or owner._CLEANUP_STOPPING or owner._CARRIER_ERROR:
        return
    token = _REFILLING.set(True)
    try:
        # add_done_callback 可同步重入；本轮逐项消费需求，不递归补槽。
        for candidate in tuple(owner._REGISTRY.values()):
            if pending(owner) >= 8:
                break
            if candidate._worker_requested:
                schedule(owner, candidate)
    finally:
        _REFILLING.reset(token)


def request_progress(owner, item):
    """移交事件保留一次推进需求，正在执行或满槽时由完成回调接续。"""
    with owner._CONDITION:
        if item.released or owner._STOP or owner._CLEANUP_STOPPING or owner._CARRIER_ERROR:
            return False
        item._worker_requested = True
        return schedule(owner, item)


def schedule(owner, item):
    """占队与 Future 登记共用 owner 锁，同一责任不能重复排队。"""
    with owner._CONDITION:
        if (owner._STOP or owner._CLEANUP_STOPPING or owner._CLEANUP_POOL is None
                or not ready(owner, item)):
            return False
        if item in owner._CLEANUP_FUTURES:
            return False
        if pending(owner) >= 8:
            item._worker_requested = True
            return False
        try:
            future = owner._CLEANUP_POOL.submit(_execute, owner, item)
        except Exception:
            owner._CARRIER_ERROR = "settlement_worker_submit_failed"
            owner._update_admission()
            owner._CONDITION.notify_all()
            return False
        owner._CLEANUP_FUTURES[item] = future
        item._worker_requested = False
        future.add_done_callback(lambda done: _completed(owner, item, done))
        return True


def queued(owner):
    """已运行项由 item.inflight 计数，其余已排队项独立计入排空。"""
    return sum(not future.done() and not item.inflight and not item._release_inflight
               for item, future in owner._CLEANUP_FUTURES.items())


def alive(owner):
    pool = owner._CLEANUP_POOL
    return bool(pool is not None and any(thread.is_alive() for thread in tuple(pool._threads)))


def stop(owner, deadline):
    """不持登记锁等待线程，超时保留池与在途责任供后续显式 join。"""
    with owner._CONDITION:
        pool = owner._CLEANUP_POOL
        if pool is None:
            return True
        owner._CLEANUP_STOPPING = True
    pool.shutdown(wait=False, cancel_futures=True)
    for thread in tuple(pool._threads):
        if thread is not owner.threading.current_thread():
            thread.join(max(0.0, deadline - owner.time.monotonic()))
    with owner._CONDITION:
        stopped = not alive(owner) and not owner._CLEANUP_FUTURES
        if stopped and owner._CLEANUP_POOL is pool:
            owner._CLEANUP_POOL = None
        owner._CONDITION.notify_all()
        return stopped
