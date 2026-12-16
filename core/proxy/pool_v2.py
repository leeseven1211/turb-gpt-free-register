"""代理池 v2：每国一个 producer + 有界队列 + 共享检测 worker。

该引擎负责把候选代理变成 ``proxy_pool_resources.ready``，任务侧通过
``core.proxy.pool.acquire_proxy`` 从统一存储领取租约。线程、停止信号与
调度入口由本模块统一持有，生产与检测模块在运行时取用同一代状态。
"""
from __future__ import annotations

import logging
import queue
import random
import threading
import time

from core.proxy.pool_availability import InventoryReads, NeedCache
# 保留原有候选类型和回调入口，供引擎内部调度与调用方复用。
from core.proxy.pool_producer import (
    PendingEndpoint, ProducerState, _CandidateFailure, _discard_state, _ensure_pending,
    _fail_slots, _produce_once, _producer_loop,
)
from core.proxy.pool_worker import _preflight_ok, _validate_and_publish, _worker_loop
from core.storage.proxy import leases as lease_store
from core.storage.proxy import pool as store

logger = logging.getLogger("core.proxy_pool_v2")

_LOCK = threading.RLock()
_STOP = threading.Event()
_STOP_CALLS = 0
_PRODUCERS: list[threading.Thread] = []
_WORKERS: list[threading.Thread] = []
_MAINTENANCE: threading.Thread | None = None
_STATES: dict[str, "ProducerState"] = {}
_INVENTORY_READS = InventoryReads()
_NEED_CACHE: NeedCache = {}
_NEED_CACHE_LOCK = _INVENTORY_READS.lock
_NEED_CACHE_TTL = 0.2


def _policy() -> dict:
    from config import proxy as cfg

    return {
        "min_ready": max(0, int(getattr(cfg, "PROXY_POOL_MIN_READY", 0) or 0)),
        "max_size": max(1, int(getattr(cfg, "PROXY_POOL_MAX_SIZE", 50) or 50)),
        "batch_size": max(1, int(getattr(cfg, "PROXY_POOL_BATCH_SIZE", 100) or 100)),
        "low_watermark": max(1, int(getattr(cfg, "PROXY_POOL_LOW_WATERMARK", 10) or 10)),
        "workers": max(1, int(getattr(cfg, "PROXY_POOL_WORKERS", 32) or 32)),
        "min_ttl": float(getattr(cfg, "PROXY_POOL_MIN_TTL", 300) or 300),
        "max_idle": float(getattr(cfg, "PROXY_POOL_MAX_IDLE", 300) or 300),
        "preflight_mode": str(getattr(cfg, "PROXY_POOL_PREFLIGHT_MODE", "light") or "light").strip().lower(),
        "pending_min_remaining": max(0.0, float(getattr(cfg, "PROXY_POOL_PENDING_MIN_REMAINING", 600))),
    }


def _pool_module():
    from core.proxy import pool as pool_module

    return pool_module


def _state_cancelled(state: ProducerState) -> bool:
    return _STOP.is_set() or state.cancelled.is_set() or not _pool_module()._profile_is_current(state)


def _configured_states() -> list[ProducerState]:
    """动态合并配置与真实活跃国家，并撤销旧连接配置的未交付候选。"""
    pool_module = _pool_module()
    policy = _policy()
    with _LOCK:
        candidates = {pool_module._profile_key(provider, options): (provider, options)
                      for provider, options in pool_module._configured_profile_options()}
        with pool_module._lock:
            for profile in pool_module._profiles.values():
                active = profile.waiting or time.monotonic() - profile.touched <= policy["max_idle"]
                if active and pool_module._profile_is_current(profile):
                    candidates[profile.key] = (profile.provider, dict(profile.options))
            for key, (provider, options) in candidates.items():
                if key not in pool_module._profiles:
                    profile = pool_module._profile(provider, options)
                    # 预热配置只声明可用国家，没有真实任务时不购买线路。
                    profile.touched = time.monotonic() - policy["max_idle"] - 1
        states = {}
        for key, (provider, options) in candidates.items():
            state = _STATES.get(key)
            if state is None or state.cancelled.is_set():
                state = ProducerState(
                    key=key, provider=provider, options=dict(options),
                    country=str(options.get("region") or "").strip().upper(),
                    queue=queue.Queue(maxsize=max(2, policy["batch_size"] * 2)),
                )
            states[key] = state
        retired = [state for key, state in _STATES.items() if key not in states]
        for state in retired:
            state.cancelled.set()
        _STATES.clear()
        _STATES.update(states)
    for state in retired:
        _discard_state(state)
    return list(states.values())


def _threads() -> list[threading.Thread]:
    return _PRODUCERS + _WORKERS + ([_MAINTENANCE] if _MAINTENANCE else [])


def _start_producers(states: list[ProducerState]) -> None:
    for state in states:
        if state.thread is not None and state.thread.is_alive():
            continue
        if state.cancelled.is_set() or _STOP.is_set():
            continue
        thread = threading.Thread(
            target=_producer_loop, args=(state,),
            name=f"proxy-v2-producer-{state.country or 'manual'}", daemon=True,
        )
        state.thread = thread
        _PRODUCERS.append(thread)
        thread.start()


def start(*, prewarm: bool = False) -> None:
    """启动统一供给并动态接纳真实等待国家；停止未结束时不创建新一代。"""
    from core.runtime.execution_access import component_start_allowed

    if not component_start_allowed():
        return
    global _MAINTENANCE
    with _LOCK:
        if _STOP_CALLS:
            return
        alive = any(thread.is_alive() for thread in _threads())
        if _STOP.is_set() and alive:
            return
        if not alive:
            for state in _STATES.values():
                state.cancelled.set()
                _discard_state(state)
            _STATES.clear()
            _PRODUCERS.clear()
            _WORKERS.clear()
            _MAINTENANCE = None
            _clear_need_cache()
            _STOP.clear()
        _pool_module()._stop.clear()
        states = _configured_states()
        _start_producers(states)
        policy = _policy()
        if not any(thread.is_alive() for thread in _WORKERS):
            for index in range(policy["workers"]):
                thread = threading.Thread(
                    target=_worker_loop, args=(index,), name=f"proxy-v2-worker-{index}", daemon=True,
                )
                _WORKERS.append(thread)
                thread.start()
        if _MAINTENANCE is None or not _MAINTENANCE.is_alive():
            _MAINTENANCE = threading.Thread(target=_maintenance_loop, name="proxy-v2-maintenance", daemon=True)
            _MAINTENANCE.start()
    if not alive:
        logger.info("代理池 v2 启动：国家=%s workers=%s", [state.country for state in states], policy["workers"])


def stop(timeout: float = 3.0) -> bool:
    """等待生产、检测和维护线程实际退出，超时保留停止状态。"""
    global _MAINTENANCE, _STOP_CALLS
    deadline = time.monotonic() + max(0.0, float(timeout))
    with _LOCK:
        # join 期间释放全局锁，但直到所有并发 stop 收尾前都禁止换代。
        _STOP_CALLS += 1
        _STOP.set()
        _pool_module()._stop.set()
        states = list(_STATES.values())
        for state in states:
            state.cancelled.set()
        threads = tuple(_threads())
    try:
        for thread in threads:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                break
            if thread is not threading.current_thread():
                thread.join(timeout=remaining)
        with _LOCK:
            alive = any(thread.is_alive() for thread in threads)
            if not alive:
                for state in states:
                    _discard_state(state)
                _PRODUCERS.clear()
                _WORKERS.clear()
                _MAINTENANCE = None
                _STATES.clear()
        return not alive
    finally:
        with _LOCK:
            _STOP_CALLS -= 1


def running() -> bool:
    with _LOCK:
        return any(thread.is_alive() for thread in _threads())


def _maintenance_loop() -> None:
    """动态对齐供给状态并回收过期库存，保持每个 profile 的独立容量。"""
    while not _STOP.is_set():
        try:
            pool_module = _pool_module()
            policy = _policy()
            with _LOCK:
                if not _STOP.is_set():
                    _start_producers(_configured_states())
            with pool_module._lock:
                warm = {
                    profile.key for profile in pool_module._profiles.values()
                    if profile.waiting or time.monotonic() - profile.touched <= policy["max_idle"]
                }
            store.maintenance(
                max_idle=policy["max_idle"],
                min_ready=policy["min_ready"], min_ttl=policy["min_ttl"],
                max_size=None, warm_profiles=warm,
            )
        except Exception as exc:
            logger.warning("代理池 v2 维护失败：%s", type(exc).__name__)
        _STOP.wait(1.0)


def _clear_need_cache() -> None:
    _INVENTORY_READS.clear(_NEED_CACHE)


def _need_for_state(state: ProducerState, policy: dict) -> int:
    return _INVENTORY_READS.need(
        state.key, policy, _pool_module(), cache=_NEED_CACHE, ttl=_NEED_CACHE_TTL,
    )


def _pick_state() -> ProducerState | None:
    with _LOCK:
        states = list(_STATES.values())
    queued_states = [state for state in states if not state.queue.empty()]
    if not queued_states:
        return None
    policy = _policy()
    needs = [(state, _need_for_state(state, policy)) for state in queued_states]
    positive = [(state, need) for state, need in needs if need > 0 and not state.queue.empty()]
    if positive:
        best = max(need for _, need in positive)
        return random.choice([state for state, need in positive if need == best])
    # 没有缺口但队列里还有已预留的候选，继续消化，避免槽位悬空。
    queued = [state for state in states if not state.queue.empty()]
    if queued:
        return max(queued, key=lambda state: state.queue.qsize())
    return None


def snapshot() -> dict:
    policy = _policy()
    states = []
    with _LOCK:
        current_states = list(_STATES.values())
    for state in current_states:
        states.append({
            "key": state.key,
            "provider": state.provider,
            "country": state.country,
            "queue": state.queue.qsize(),
            "pending": len(state.pending),
            "need": _need_for_state(state, policy),
            "last_fetch_at": state.last_fetch_at or None,
            "failures": state.failures,
            "retry_after_seconds": max(0.0, state.retry_after - time.monotonic()),
            "last_error": state.last_error,
        })
    return {
        "engine": "v2",
        "running": running(),
        "states": states,
        "producers": sum(thread.is_alive() for thread in _PRODUCERS),
        "workers": sum(thread.is_alive() for thread in _WORKERS),
        "policy": policy,
    }
