"""代理池 v2：每国一个 producer + 有界队列 + 共享检测 worker。

该引擎负责把候选代理变成 ``proxy_pool_resources.ready``；任务侧仍然通过
``core.proxy.pool.acquire_proxy`` 从统一存储领取租约。v2 是唯一引擎。
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import logging
import queue
import random
import threading
import time
import uuid
from urllib.parse import urlsplit

from core.proxy.sources import get_source, is_supply_source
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
_NEED_CACHE: dict[str, tuple[float, int]] = {}
_NEED_CACHE_LOCK = threading.Lock()
_NEED_CACHE_TTL = 0.2


@dataclass
class PendingEndpoint:
    """供应商一次申请里尚未检查的线路；寿命从申请拿到时算起。"""

    endpoint: str
    acquired_at: datetime
    expires_at: datetime


@dataclass
class ProducerState:
    key: str
    provider: str
    options: dict
    country: str
    queue: "queue.Queue[tuple[dict, PendingEndpoint]]" = field(default_factory=queue.Queue)
    pending: "deque[PendingEndpoint]" = field(default_factory=deque)
    last_fetch_at: float = 0.0
    failures: int = 0
    retry_after: float = 0.0
    last_error: str | None = None
    last_error_class: str | None = None
    cancelled: threading.Event = field(default_factory=threading.Event)
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False)
    thread: threading.Thread | None = field(default=None, repr=False)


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


def _fail_slots(slots: list[dict], code: str) -> None:
    for slot in slots:
        store.fail_slot(slot, code)


def _discard_state(state: ProducerState) -> None:
    """仅回收尚未交给检测线程的候选，不碰已发布或正在检测的租约。"""
    with state.lock:
        state.pending.clear()
        slots = []
        while True:
            try:
                slot, _pending = state.queue.get_nowait()
            except queue.Empty:
                break
            slots.append(slot)
            state.queue.task_done()
    _fail_slots(slots, "supply_cancelled")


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
            _NEED_CACHE.clear()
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


def _ensure_pending(state: ProducerState, policy: dict) -> bool:
    """保留供应商整批候选及申请时寿命；没有可用剩余时才补下一批。"""
    from core.proxy import supply

    manual = state.provider == "proxy_pool"
    cutoff = datetime.now() + timedelta(seconds=0 if manual else policy["pending_min_remaining"])
    with state.lock:
        before = len(state.pending)
        state.pending = deque(item for item in state.pending if item.expires_at > cutoff)
        dropped = before - len(state.pending)
        if dropped:
            logger.info("代理池丢弃队列剩余：country=%s dropped=%s remaining=%s",
                        state.country, dropped, len(state.pending))
        if state.pending:
            return False
    if _STOP.is_set() or state.cancelled.is_set():
        return False
    if manual:
        endpoints = list(state.options.get("urls", []))
        lifetime = max(policy["min_ttl"] * 2, policy["max_idle"] * 2, 600)
    else:
        endpoints = supply.request_candidate_endpoints(
            state.options, count=policy["batch_size"], candidate_count=policy["batch_size"],
            cancelled=lambda: _state_cancelled(state), source=state.provider,
        )
        source = get_source(state.provider)
        lifetime = max(1, min(source.max_session_minutes, int(state.options["session_minutes"]))) * 60
    if _STOP.is_set() or state.cancelled.is_set():
        return False
    if not endpoints:
        raise _CandidateFailure("supply_empty")
    acquired_at = datetime.now()
    expires_at = acquired_at + timedelta(seconds=lifetime)
    with state.lock:
        if _STOP.is_set() or state.cancelled.is_set():
            return False
        seen: set[str] = set()
        for endpoint in endpoints:
            text = str(endpoint or "").strip()
            if text and text not in seen:
                seen.add(text)
                state.pending.append(PendingEndpoint(text, acquired_at, expires_at))
    if not state.pending:
        raise _CandidateFailure("supply_empty")
    logger.info("代理池申请队列：country=%s batch=%s expires_at=%s",
                state.country, len(state.pending), expires_at.isoformat(timespec="seconds"))
    return True


def _produce_once(state: ProducerState, policy: dict) -> bool:
    """先在 PostgreSQL 确认容量，再申请并排入检测队列；返回是否成功入队。"""
    pool_module = _pool_module()
    if _state_cancelled(state):
        return False
    with pool_module._lock:
        profile = pool_module._profiles.get(state.key)
        if profile is None:
            return False
        waiting = int(profile.waiting)
        if not waiting and time.monotonic() - profile.touched > policy["max_idle"]:
            return False
    pool_module._validate_lifetime(state.provider, state.options, policy)
    queue_size = state.queue.qsize()
    if queue_size >= policy["low_watermark"]:
        return False
    source = get_source(state.provider if is_supply_source(state.provider) else "1024proxy")
    slots = store.reserve_refill_slots(
        state.key, state.provider, target=policy["min_ready"] + waiting,
        max_size=policy["max_size"], min_ttl=policy["min_ttl"],
        limit=min(policy["batch_size"], max(0, policy["batch_size"] - queue_size)),
        timeout=source.settings()["acquire_timeout"] + 60,
        reclaim_idle=waiting > 0, profile_scope=True,
        **(pool_module._static_claim_scope(state.options) if state.provider == "proxy_pool" else {}),
    )
    if not slots:
        return False
    remaining = list(slots)
    enqueued = False
    try:
        if _state_cancelled(state):
            return False
        if _ensure_pending(state, policy):
            state.last_fetch_at = time.monotonic()
        if _state_cancelled(state):
            with state.lock:
                state.pending.clear()
            return False
        with state.lock:
            for slot in slots:
                if _state_cancelled(state) or not state.pending:
                    break
                pending = state.pending.popleft()
                try:
                    state.queue.put_nowait((slot, pending))
                except queue.Full:
                    state.pending.appendleft(pending)
                    break
                remaining.remove(slot)
                enqueued = True
        state.failures = 0
        state.retry_after = 0.0
        state.last_error = None
        state.last_error_class = None
        return enqueued
    finally:
        _fail_slots(remaining, "supply_cancelled" if _state_cancelled(state) else "supply_unqueued")


def _producer_loop(state: ProducerState) -> None:
    try:
        while not _STOP.is_set() and not state.cancelled.is_set():
            try:
                if _state_cancelled(state):
                    state.cancelled.set()
                    break
                produced = _produce_once(state, _policy())
                state.cancelled.wait(0.05 if produced else 0.3)
            except Exception as exc:
                state.failures += 1
                code = str(getattr(exc, "code", "") or type(exc).__name__)[:80]
                state.last_error = code
                state.last_error_class = code
                delay = min(30.0, 2.0 ** min(state.failures, 5))
                state.retry_after = time.monotonic() + delay
                logger.warning("代理池 v2 producer 失败：country=%s error=%s", state.country, code)
                state.cancelled.wait(delay)
    finally:
        _discard_state(state)


def _need_for_state(state: ProducerState, policy: dict) -> int:
    now = time.monotonic()
    with _NEED_CACHE_LOCK:
        cached = _NEED_CACHE.get(state.key)
        if cached and now - cached[0] < _NEED_CACHE_TTL:
            return cached[1]
    pool_module = _pool_module()
    try:
        with pool_module._lock:
            profile = pool_module._profiles.get(state.key)
        if profile is None:
            need = 0
        elif not profile.waiting and time.monotonic() - profile.touched > policy["max_idle"]:
            need = 0
        else:
            counts = store.availability(
                state.key, min_ttl=policy["min_ttl"],
            )
            need = policy["min_ready"] + int(profile.waiting) - sum(counts.values())
    except Exception:
        need = 0
    with _NEED_CACHE_LOCK:
        _NEED_CACHE[state.key] = (now, need)
    return need


def _pick_state() -> ProducerState | None:
    policy = _policy()
    with _LOCK:
        states = list(_STATES.values())
    if not states:
        return None
    needs = [(state, _need_for_state(state, policy)) for state in states]
    positive = [(state, need) for state, need in needs if need > 0 and not state.queue.empty()]
    if positive:
        best = max(need for _, need in positive)
        return random.choice([state for state, need in positive if need == best])
    # 没有缺口但队列里还有已预留的候选，继续消化，避免槽位悬空。
    queued = [state for state in states if not state.queue.empty()]
    if queued:
        return max(queued, key=lambda state: state.queue.qsize())
    return None


def _worker_loop(index: int) -> None:
    while not _STOP.is_set():
        try:
            state = _pick_state()
            if state is None:
                _STOP.wait(0.2)
                continue
            try:
                slot, pending = state.queue.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                _validate_and_publish(
                    state, slot, pending.endpoint,
                    acquired_at=pending.acquired_at, expires_at=pending.expires_at,
                )
            finally:
                state.queue.task_done()
        except Exception as exc:
            logger.warning("代理池 v2 worker=%s 异常：%s", index, type(exc).__name__)
            _STOP.wait(0.2)


def _preflight_ok(proxy_url: str, mode: str, timeout: float) -> tuple[bool, str]:
    if mode == "off":
        return True, "off"
    if mode == "rust":
        from core.proxy.preflight import registration_target_preflight

        result = registration_target_preflight(proxy_url, timeout=timeout)
        return result.ok, result.code
    from core.proxy.preflight import _http_preflight

    result = _http_preflight(proxy_url, timeout=timeout)
    return result.ok, result.code


class _CandidateFailure(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _validate_and_publish(
    state: ProducerState, slot: dict, endpoint: str,
    *, acquired_at: datetime | None = None, expires_at: datetime | None = None,
) -> None:
    """供应商和手动 URL 共用持久租约准入，仅按实际出口国家发布。"""
    from core.proxy import provider as proxy_provider

    lease_id = uuid.uuid4().hex
    reserved = False
    published = False

    def checkpoint() -> None:
        if _state_cancelled(state):
            raise _CandidateFailure("supply_cancelled")

    try:
        checkpoint()
        policy = _policy()
        manual = state.provider == "proxy_pool"
        source = get_source(state.provider if not manual else "1024proxy")
        source_settings = source.settings()
        if manual:
            proxy_url = endpoint
            parsed = urlsplit(proxy_url)
            if not parsed.hostname or not parsed.port or not parsed.scheme:
                raise _CandidateFailure("proxy_url_invalid")
            endpoint = f"{parsed.hostname}:{parsed.port}"
            lifetime = max(policy["min_ttl"] * 2, policy["max_idle"] * 2, 600)
        else:
            minutes = max(1, min(source.max_session_minutes, int(state.options["session_minutes"])))
            lifetime = minutes * 60
            protocol = source.normalize_protocol(state.options["protocol"])
            proxy_url = f"{protocol}://{endpoint}"
        # 供应商寿命从申请时开始，排队和检测都不能重置原有会话时间。
        acquired_at = acquired_at or datetime.now()
        expires_at = expires_at or (acquired_at + timedelta(seconds=lifetime))
        if expires_at <= datetime.now() + timedelta(seconds=policy["min_ttl"]):
            raise _CandidateFailure("proxy_candidate_expired")
        lease_store.reserve_pending(
            lease_id=lease_id, provider=state.provider, endpoint=endpoint,
            proxy_url=proxy_url, acquired_at=acquired_at.isoformat(),
            expires_at=expires_at.isoformat(), purpose="pool-reserve",
        )
        reserved = True
        checkpoint()
        validate_timeout = min(float(source_settings["api_timeout"]), 12.0)
        exit_ip, region = proxy_provider._validate_proxy_with_retries(
            proxy_url, validate_timeout,
            attempts=1 if manual else int(source_settings["validate_attempts"]),
            deadline=time.monotonic() + validate_timeout,
        )
        checkpoint()
        if not exit_ip:
            raise _CandidateFailure("proxy_exit_ip_missing")
        try:
            actual_region = _pool_module()._normalize_country(region, allow_empty=False)
        except ValueError:
            raise _CandidateFailure("proxy_exit_region_invalid") from None
        if state.country and actual_region != state.country:
            raise _CandidateFailure("proxy_exit_region_mismatch")
        ok, code = _preflight_ok(proxy_url, policy["preflight_mode"], min(10.0, validate_timeout))
        checkpoint()
        if not ok:
            raise _CandidateFailure(code)
        if expires_at <= datetime.now() + timedelta(seconds=policy["min_ttl"]):
            raise _CandidateFailure("proxy_candidate_expired")
        lease_store.activate(
            lease_id=lease_id, exit_ip=exit_ip, region=actual_region,
            expires_at=expires_at.isoformat(),
        )
        checkpoint()
        lease = proxy_provider.ProxyLease(
            lease_id=lease_id, provider=state.provider, proxy_url=proxy_url,
            endpoint=endpoint, acquired_at=acquired_at, expires_at=expires_at,
            exit_ip=exit_ip, region=actual_region, state="leased",
            metadata={"persistent_lease": True},
        )
        if not store.publish(slot, lease):
            raise _CandidateFailure("proxy_pool_slot_expired")
        published = True
    except BaseException as exc:
        if reserved and not published:
            try:
                lease_store.abort(lease_id)
            except Exception:
                logger.warning("代理池 v2 清理未发布租约失败：country=%s", state.country)
        store.fail_slot(slot, str(getattr(exc, "code", "") or type(exc).__name__)[:80])
        if not isinstance(exc, Exception):
            raise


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
