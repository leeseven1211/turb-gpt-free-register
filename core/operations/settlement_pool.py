"""结算工作池，并发执行已到期的本地收尾与许可归还。"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import threading
import time

_WORKER_COUNT = 8
_POOL_LOCK = threading.Lock()
_EXECUTOR: ThreadPoolExecutor | None = None
_CLOSING_POOLS: list[ThreadPoolExecutor] = []
_INFLIGHT_ITEMS: set = set()


def _item_ready(owner, item, now: float) -> bool:
    if item.released or item.inflight or item.next_attempt > now or item._blocked_error:
        return False
    if item._reconcile_required or owner._precleanup_pending(item):
        return bool(item.callback_exited and not item.callback_active)
    if item.intent is not None and not owner._has_authority(item):
        return True
    return bool(owner._has_authority(item) and item.callback_exited and not item.callback_active)


def in_flight_count() -> int:
    with _POOL_LOCK:
        return len(_INFLIGHT_ITEMS)


def has_ready(owner) -> bool:
    """检查是否存在尚未入池的到期结算项；调用方需持有 owner._CONDITION。"""
    now = owner.time.monotonic()
    with _POOL_LOCK:
        inflight = frozenset(_INFLIGHT_ITEMS)
    return any(item not in inflight and _item_ready(owner, item, now) for item in owner._REGISTRY.values())


def select_ready(owner) -> tuple[list, float]:
    """筛出到期且未在池中的结算项，并返回下次空闲唤醒间隔。"""
    now = owner.time.monotonic()
    with _POOL_LOCK:
        inflight = frozenset(_INFLIGHT_ITEMS)
    ready = []
    next_due = None
    for item in owner._REGISTRY.values():
        if item.released or item.inflight or item._blocked_error or item in inflight:
            continue
        if item.next_attempt > now:
            if _item_ready(owner, item, item.next_attempt):
                next_due = item.next_attempt if next_due is None else min(next_due, item.next_attempt)
            continue
        if _item_ready(owner, item, now):
            ready.append(item)
    wait_seconds = 0.05 if next_due is None else min(0.05, max(0.001, next_due - now))
    return ready, wait_seconds


def _run_item(owner, item) -> None:
    try:
        owner._progress(item)
    finally:
        with _POOL_LOCK:
            _INFLIGHT_ITEMS.discard(item)
        with owner._CONDITION:
            owner._CONDITION.notify_all()


def dispatch(owner, items: list) -> None:
    global _EXECUTOR
    if not items:
        return
    with _POOL_LOCK:
        inline = len(items) == 1 and not _INFLIGHT_ITEMS
    if inline:
        owner._progress(items[0])
        return
    with _POOL_LOCK:
        if owner._STOP:
            return
        if _EXECUTOR is None:
            _EXECUTOR = ThreadPoolExecutor(
                max_workers=_WORKER_COUNT,
                thread_name_prefix="operation-settlement-worker",
            )
        executor = _EXECUTOR
        for item in items:
            if item in _INFLIGHT_ITEMS:
                continue
            _INFLIGHT_ITEMS.add(item)
            try:
                executor.submit(_run_item, owner, item)
            except Exception:
                _INFLIGHT_ITEMS.discard(item)


def shutdown(deadline: float) -> bool:
    global _EXECUTOR
    with _POOL_LOCK:
        if _EXECUTOR is not None:
            _EXECUTOR.shutdown(wait=False, cancel_futures=False)
            if _EXECUTOR not in _CLOSING_POOLS:
                _CLOSING_POOLS.append(_EXECUTOR)
            _EXECUTOR = None
        pools = tuple(_CLOSING_POOLS)
    for pool in pools:
        for thread in tuple(getattr(pool, "_threads", ())):
            if thread is threading.current_thread():
                return False
            remaining = float(deadline) - time.monotonic()
            if remaining > 0:
                thread.join(remaining)
    with _POOL_LOCK:
        _CLOSING_POOLS[:] = [
            pool for pool in _CLOSING_POOLS
            if any(thread.is_alive() for thread in getattr(pool, "_threads", ()))
        ]
        return not _CLOSING_POOLS and not _INFLIGHT_ITEMS
