"""代理池每个国家的候选队列、容量预留和生产线程。"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta
import queue
import threading
import time

from core.proxy.sources import get_source, is_supply_source
from core.storage.proxy import pool as store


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


class _CandidateFailure(RuntimeError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def _fail_slots(slots: list[dict], code: str) -> None:
    for slot in slots:
        store.fail_slot(slot, code)


def _discard_state(state: ProducerState) -> None:
    """仅回收尚未交给检测线程的候选，不碰已发布或正在检测的租约。"""
    from core.proxy import pool_v2 as engine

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
    engine._fail_slots(slots, "supply_cancelled")


def _ensure_pending(state: ProducerState, policy: dict) -> bool:
    """保留供应商整批候选及申请时寿命；没有可用剩余时才补下一批。"""
    from core.proxy import pool_v2 as engine, supply

    manual = state.provider == "proxy_pool"
    cutoff = datetime.now() + timedelta(seconds=0 if manual else policy["pending_min_remaining"])
    with state.lock:
        before = len(state.pending)
        state.pending = deque(item for item in state.pending if item.expires_at > cutoff)
        dropped = before - len(state.pending)
        if dropped:
            engine.logger.info(
                "代理池丢弃队列剩余：country=%s dropped=%s remaining=%s",
                state.country, dropped, len(state.pending),
            )
        if state.pending:
            return False
    if engine._STOP.is_set() or state.cancelled.is_set():
        return False
    if manual:
        endpoints = list(state.options.get("urls", []))
        lifetime = max(policy["min_ttl"] * 2, policy["max_idle"] * 2, 600)
    else:
        endpoints = supply.request_candidate_endpoints(
            state.options, count=policy["batch_size"], candidate_count=policy["batch_size"],
            cancelled=lambda: engine._state_cancelled(state), source=state.provider,
        )
        source = get_source(state.provider)
        lifetime = max(1, min(source.max_session_minutes, int(state.options["session_minutes"]))) * 60
    if engine._STOP.is_set() or state.cancelled.is_set():
        return False
    if not endpoints:
        raise _CandidateFailure("supply_empty")
    acquired_at = datetime.now()
    expires_at = acquired_at + timedelta(seconds=lifetime)
    with state.lock:
        if engine._STOP.is_set() or state.cancelled.is_set():
            return False
        seen: set[str] = set()
        for endpoint in endpoints:
            text = str(endpoint or "").strip()
            if text and text not in seen:
                seen.add(text)
                state.pending.append(PendingEndpoint(text, acquired_at, expires_at))
    if not state.pending:
        raise _CandidateFailure("supply_empty")
    engine.logger.info(
        "代理池申请队列：country=%s batch=%s expires_at=%s",
        state.country, len(state.pending), expires_at.isoformat(timespec="seconds"),
    )
    return True


def _produce_once(state: ProducerState, policy: dict) -> bool:
    """先在 PostgreSQL 确认容量，再申请并排入检测队列；返回是否成功入队。"""
    from core.proxy import pool_v2 as engine

    pool_module = engine._pool_module()
    if engine._state_cancelled(state):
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
        if engine._state_cancelled(state):
            return False
        if engine._ensure_pending(state, policy):
            state.last_fetch_at = time.monotonic()
        if engine._state_cancelled(state):
            with state.lock:
                state.pending.clear()
            return False
        with state.lock:
            for slot in slots:
                if engine._state_cancelled(state) or not state.pending:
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
        engine._fail_slots(remaining, "supply_cancelled" if engine._state_cancelled(state) else "supply_unqueued")


def _producer_loop(state: ProducerState) -> None:
    from core.proxy import pool_v2 as engine

    try:
        while not engine._STOP.is_set() and not state.cancelled.is_set():
            try:
                if engine._state_cancelled(state):
                    state.cancelled.set()
                    break
                produced = engine._produce_once(state, engine._policy())
                state.cancelled.wait(0.05 if produced else 0.3)
            except Exception as exc:
                state.failures += 1
                code = str(getattr(exc, "code", "") or type(exc).__name__)[:80]
                state.last_error = code
                state.last_error_class = code
                delay = min(30.0, 2.0 ** min(state.failures, 5))
                state.retry_after = time.monotonic() + delay
                engine.logger.warning("代理池 v2 producer 失败：country=%s error=%s", state.country, code)
                state.cancelled.wait(delay)
    finally:
        engine._discard_state(state)
