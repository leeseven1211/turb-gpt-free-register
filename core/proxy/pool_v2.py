"""代理池 v2：每国一个 producer + 有界队列 + 共享检测 worker。

该引擎只负责把候选代理变成 ``proxy_pool_resources.ready``；任务侧仍然通过
``core.proxy.pool.acquire_proxy`` 从统一存储领取租约。默认不启用，只有
``PROXY_POOL_ENGINE=v2`` 时才由 ``pool.start`` 切换。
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

from core.proxy.sources import get_source, is_supply_source
from core.storage import records as record_store
from core.storage.proxy import leases as lease_store
from core.storage.proxy import pool as store

logger = logging.getLogger("core.proxy_pool_v2")

_LOCK = threading.RLock()
_STOP = threading.Event()
_PRODUCERS: list[threading.Thread] = []
_WORKERS: list[threading.Thread] = []
_CHECKER: threading.Thread | None = None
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


def _policy() -> dict:
    from config import proxy as cfg

    return {
        "min_ready": max(0, int(getattr(cfg, "PROXY_POOL_MIN_READY", 0) or 0)),
        "max_size": max(1, int(getattr(cfg, "PROXY_POOL_MAX_SIZE", 50) or 50)),
        "batch_size": max(1, int(getattr(cfg, "PROXY_POOL_BATCH_SIZE", 100) or 100)),
        "low_watermark": max(1, int(getattr(cfg, "PROXY_POOL_LOW_WATERMARK", 10) or 10)),
        "workers": max(1, int(getattr(cfg, "PROXY_POOL_WORKERS", 32) or 32)),
        "min_ttl": float(getattr(cfg, "PROXY_POOL_MIN_TTL", 300) or 300),
        "max_age": float(getattr(cfg, "PROXY_POOL_CHECK_INTERVAL", 60) or 60),
        "max_idle": float(getattr(cfg, "PROXY_POOL_MAX_IDLE", 300) or 300),
        "preflight_mode": str(getattr(cfg, "PROXY_POOL_PREFLIGHT_MODE", "light") or "light").strip().lower(),
        "pending_min_remaining": max(0.0, float(getattr(cfg, "PROXY_POOL_PENDING_MIN_REMAINING", 600) or 600)),
    }


def _pool_module():
    from core.proxy import pool as pool_module

    return pool_module


def _configured_states() -> list[ProducerState]:
    pool_module = _pool_module()
    policy = _policy()
    states: dict[str, ProducerState] = {}
    for provider, options in pool_module._configured_profile_options():
        if not is_supply_source(provider):
            continue
        country = str(options.get("region") or "").strip().upper()
        if not country:
            continue
        key = pool_module._profile_key(provider, options)
        state = _STATES.get(key)
        if state is None:
            state = ProducerState(
                key=key,
                provider=provider,
                options=dict(options),
                country=country,
                queue=queue.Queue(maxsize=max(2, policy["batch_size"] * 2)),
            )
        states[key] = state
    with _LOCK:
        _STATES.clear()
        _STATES.update(states)
    return list(states.values())


def start(*, prewarm: bool = False) -> None:
    """Start one producer per configured supply country and a shared worker pool."""
    from core.runtime.execution_access import component_start_allowed

    if not component_start_allowed():
        return
    with _LOCK:
        if _STOP.is_set():
            _STOP.clear()
        if any(thread.is_alive() for thread in _PRODUCERS + _WORKERS):
            return
        states = _configured_states()
        if not states:
            logger.warning("代理池 v2 没有可用的供应国家 profile")
            return
        pool_module = _pool_module()
        policy = _policy()
        for state in states:
            profile = pool_module._profile(state.provider, state.options)
            # v2 一律冷启动：web 进程 historically 用 prewarm=True 预热点套餐
            # 国家 profile，但那会让注册 buffer 在空闲时也常驻。这里统一等
            # 第一个真实任务领取时再变热，保持“没人就 0”。
            profile.touched = time.monotonic() - policy["max_idle"] - 1
        _PRODUCERS.clear()
        _WORKERS.clear()
        for state in states:
            thread = threading.Thread(
                target=_producer_loop, args=(state,), name=f"proxy-v2-producer-{state.country}", daemon=True,
            )
            _PRODUCERS.append(thread)
            thread.start()
        for index in range(policy["workers"]):
            thread = threading.Thread(
                target=_worker_loop, args=(index,), name=f"proxy-v2-worker-{index}", daemon=True,
            )
            _WORKERS.append(thread)
            thread.start()
        global _MAINTENANCE
        _MAINTENANCE = threading.Thread(target=_maintenance_loop, name="proxy-v2-maintenance", daemon=True)
        _MAINTENANCE.start()
    logger.info("代理池 v2 启动：国家=%s workers=%s", [s.country for s in states], policy["workers"])


def stop(timeout: float = 3.0) -> bool:
    _STOP.set()
    deadline = time.monotonic() + max(0.0, float(timeout))
    threads = tuple(_PRODUCERS + _WORKERS + ([_CHECKER] if _CHECKER else []) + ([_MAINTENANCE] if _MAINTENANCE else []))
    for thread in threads:
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        thread.join(timeout=remaining)
    with _LOCK:
        alive = any(thread.is_alive() for thread in threads)
        if not alive:
            _PRODUCERS.clear()
            _WORKERS.clear()
            _CHECKER = None
            _MAINTENANCE = None
    return not alive


def running() -> bool:
    with _LOCK:
        return any(thread.is_alive() for thread in _PRODUCERS + _WORKERS)


def _maintenance_loop() -> None:
    """Retire expired/idle inventory without imposing a global capacity cap."""
    while not _STOP.is_set():
        try:
            pool_module = _pool_module()
            policy = _policy()
            with pool_module._lock:
                warm = {
                    profile.key for profile in pool_module._profiles.values()
                    if profile.waiting or time.monotonic() - profile.touched <= policy["max_idle"]
                }
            store.maintenance(
                max_age=policy["max_age"], max_idle=policy["max_idle"],
                min_ready=policy["min_ready"], min_ttl=policy["min_ttl"],
                max_size=None, warm_profiles=warm,
            )
        except Exception as exc:
            logger.warning("代理池 v2 维护失败：%s", type(exc).__name__)
        _STOP.wait(1.0)


def _ensure_pending(state: ProducerState, policy: dict) -> bool:
    """确保队列里有一批未检查线路；只有没有可用剩余时才申请新的一百条。

    返回是否真的向供应商发起了申请。一次申请拿到的线路全部入队，绝不再按
    当前缺口截断；剩余寿命低于 ``pending_min_remaining`` 的条目直接丢弃。
    """
    from core.proxy import supply

    now = datetime.now()
    cutoff = now + timedelta(seconds=policy["pending_min_remaining"])
    if any(item.expires_at <= cutoff for item in state.pending):
        before = len(state.pending)
        state.pending = deque(item for item in state.pending if item.expires_at > cutoff)
        dropped = before - len(state.pending)
        if dropped:
            logger.info(
                "代理池丢弃队列剩余：country=%s dropped=%s remaining=%s",
                state.country, dropped, len(state.pending),
            )
    if state.pending:
        return False

    endpoints = supply.request_candidate_endpoints(
        state.options, count=policy["batch_size"],
        candidate_count=policy["batch_size"],
        cancelled=_STOP.is_set, source=state.provider,
    )
    if not endpoints:
        if _STOP.is_set():
            return False
        raise RuntimeError("supply_empty")

    source = get_source(state.provider)
    minutes = max(1, min(source.max_session_minutes, int(state.options["session_minutes"])))
    acquired_at = datetime.now()
    expires_at = acquired_at + timedelta(minutes=minutes)
    seen: set[str] = set()
    for endpoint in endpoints:
        text = str(endpoint or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        state.pending.append(PendingEndpoint(text, acquired_at, expires_at))
    if state.pending:
        logger.info(
            "代理池申请队列：country=%s batch=%s expires_at=%s",
            state.country, len(state.pending), expires_at.isoformat(timespec="seconds"),
        )
    return True


def _producer_loop(state: ProducerState) -> None:
    pool_module = _pool_module()
    while not _STOP.is_set():
        try:
            policy = _policy()
            with pool_module._lock:
                profile = pool_module._profiles.get(state.key)
            if profile is None:
                _STOP.wait(0.5)
                continue
            if not profile.waiting and time.monotonic() - profile.touched > policy["max_idle"]:
                _STOP.wait(0.5)
                continue
            counts = store.availability(
                state.key, min_ttl=policy["min_ttl"], max_age=policy["max_age"],
            )
            prepared = sum(counts.values())
            target = policy["min_ready"] + int(profile.waiting)
            # 申请前先看真实可建槽位：池子到 MAX_SIZE 后即使有任务等待，
            # 也不能因为“缺口”字样去多申请一批线路。
            capacity_need = min(target, policy["max_size"]) - prepared
            queue_size = state.queue.qsize()
            if queue_size >= policy["low_watermark"] or capacity_need <= 0:
                _STOP.wait(0.3)
                continue
            limit = min(policy["batch_size"], capacity_need, policy["batch_size"] - queue_size)
            if limit <= 0:
                _STOP.wait(0.2)
                continue

            if _ensure_pending(state, policy):
                state.last_fetch_at = time.monotonic()
            if not state.pending:
                _STOP.wait(0.5)
                continue
            take = min(limit, len(state.pending))
            if take <= 0:
                _STOP.wait(0.2)
                continue
            acquire_timeout = get_source(state.provider).settings()["acquire_timeout"]
            slots = store.reserve_refill_slots(
                state.key, state.provider, target=target, max_size=policy["max_size"],
                min_ttl=policy["min_ttl"], max_age=policy["max_age"],
                limit=take, timeout=acquire_timeout + 60,
                reclaim_idle=int(profile.waiting) > 0,
                profile_scope=True,
            )
            if not slots:
                _STOP.wait(0.3)
                continue
            enqueued = 0
            for slot in slots:
                if not state.pending:
                    break
                pending = state.pending.popleft()
                try:
                    state.queue.put((slot, pending), timeout=1.0)
                    enqueued += 1
                except queue.Full:
                    state.pending.appendleft(pending)
                    store.fail_slot(slot, "supply_queue_full")
            for slot in slots[enqueued:]:
                store.fail_slot(slot, "supply_empty")
            state.failures = 0
            state.retry_after = 0.0
            state.last_error = None
            state.last_error_class = None
        except Exception as exc:
            state.failures += 1
            state.last_error = type(exc).__name__
            state.last_error_class = type(exc).__name__
            state.retry_after = time.monotonic() + min(60.0, 2.0 ** min(state.failures, 6))
            logger.warning(
                "代理池 v2 producer 失败：country=%s error=%s", state.country, type(exc).__name__,
            )
            _STOP.wait(min(30.0, 2.0 ** min(state.failures, 5)))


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
                state.key, min_ttl=policy["min_ttl"], max_age=policy["max_age"],
            )
            need = policy["min_ready"] + int(profile.waiting) - sum(counts.values())
    except Exception:
        need = 0
    with _NEED_CACHE_LOCK:
        _NEED_CACHE[state.key] = (now, need)
    return need


def _pick_state() -> ProducerState | None:
    policy = _policy()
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
            _validate_and_publish(
                state, slot, pending.endpoint,
                acquired_at=pending.acquired_at, expires_at=pending.expires_at,
            )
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


def _validate_and_publish(
    state: ProducerState, slot: dict, endpoint: str,
    *, acquired_at: datetime | None = None, expires_at: datetime | None = None,
) -> None:
    from core.proxy import provider as proxy_provider

    policy = _policy()
    source = get_source(state.provider)
    source_settings = source.settings()
    minutes = max(1, min(source.max_session_minutes, int(state.options["session_minutes"])))
    protocol = source.normalize_protocol(state.options["protocol"])
    # 供应商的粘性会话从申请拿到时开始计时；队列里等待的时间必须计入，
    # 不能在校验开始时重新发一张 30 分钟的租约。
    acquired_at = acquired_at or datetime.now()
    expires_at = expires_at or (acquired_at + timedelta(minutes=minutes))
    proxy_url = f"{protocol}://{endpoint}"
    lease_id = uuid.uuid4().hex
    reserved = False
    activated = False
    try:
        lease_store.reserve_pending(
            lease_id=lease_id, provider=state.provider, endpoint=endpoint,
            proxy_url=proxy_url, acquired_at=acquired_at.isoformat(),
            expires_at=expires_at.isoformat(), purpose="pool-reserve",
        )
        reserved = True
        validate_timeout = min(float(source_settings["api_timeout"]), 12.0)
        exit_ip, region = proxy_provider._validate_proxy_with_retries(
            proxy_url, validate_timeout,
            attempts=int(source_settings["validate_attempts"]),
            deadline=time.monotonic() + validate_timeout,
        )
        if not exit_ip:
            raise RuntimeError("代理检测未返回出口 IP")
        if state.country and str(region or "").upper() != state.country:
            raise RuntimeError("代理出口地区与目标国家不符")
        ok, code = _preflight_ok(proxy_url, policy["preflight_mode"], min(10.0, validate_timeout))
        if not ok:
            raise RuntimeError(code)
        lease_store.activate(
            lease_id=lease_id, exit_ip=exit_ip, region=region or state.country,
            expires_at=expires_at.isoformat(),
        )
        activated = True
        lease = proxy_provider.ProxyLease(
            lease_id=lease_id, provider=state.provider, proxy_url=proxy_url,
            endpoint=endpoint, acquired_at=acquired_at, expires_at=expires_at,
            exit_ip=exit_ip, region=region or state.country, state="leased",
            metadata={"persistent_lease": True},
        )
        if not store.publish(slot, lease):
            raise RuntimeError("代理槽位已失效")
    except Exception as exc:
        if activated:
            try:
                lease_store.abort(lease_id)
            except Exception:
                logger.debug("代理池 v2 清理已激活租约失败", exc_info=True)
        elif reserved:
            try:
                lease_store.abort(lease_id)
            except Exception:
                logger.debug("代理池 v2 清理预留租约失败", exc_info=True)
        store.fail_slot(slot, str(getattr(exc, "code", "") or type(exc).__name__)[:80])
    finally:
        pass


def snapshot() -> dict:
    policy = _policy()
    states = []
    for state in list(_STATES.values()):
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
