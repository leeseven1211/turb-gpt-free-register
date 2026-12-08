"""验证不可能满足的池策略在访问供应商之前失败。"""
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor, wait
from datetime import datetime, timedelta
import threading
from types import SimpleNamespace

import pytest

from config import proxy as cfg
from core.proxy import pool as proxy_pool, pool_v2
from core.operations.runtime import CancellationToken, OperationCancelled, operation_context
from core.storage.proxy.leases import ProxyReuseLimitError


@pytest.mark.parametrize("provider", ["1024proxy", "proxy_pool"])
def test_zero_configured_timeout_waits_past_sixty_seconds_for_inventory(provider):
    clock = [0.0]
    lease = object()
    progress = []

    def wait_for_supply(_seconds):
        clock[0] += 65.0

    with patch.object(cfg, "PROXY_POOL_WAIT_TIMEOUT", 0), \
         patch.object(proxy_pool, "start"), patch.object(proxy_pool, "_profiles", {}), \
         patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
         patch.object(proxy_pool._stop, "wait", side_effect=wait_for_supply), \
         patch.object(proxy_pool.store, "claim", side_effect=[None, None, lease]):
        received = proxy_pool.acquire(
            provider=provider, api_url="https://example.test/proxies",
            static_urls=["http://192.0.2.1:8080"], progress_callback=progress.append,
        )
        assert all(profile.waiting == 0 for profile in proxy_pool._profiles.values())

    assert received is lease
    assert clock[0] == 130.0
    assert any("等待" in message and "65" in message for message in progress)


def test_waiting_for_inventory_obeys_operation_cancellation_without_explicit_callback():
    token = CancellationToken(run_id=1, token="test", checker=lambda *_args: False)

    def no_inventory(*_args, **_kwargs):
        token.request_local()
        return None

    with operation_context(token), patch.object(cfg, "PROXY_POOL_WAIT_TIMEOUT", 0), \
         patch.object(proxy_pool, "start"), patch.object(proxy_pool, "_profiles", {}), \
         patch.object(proxy_pool._stop, "wait"), \
         patch.object(proxy_pool.store, "claim", side_effect=no_inventory) as claim:
        with pytest.raises(OperationCancelled):
            proxy_pool.acquire(api_url="https://example.test/proxies")
        assert all(profile.waiting == 0 for profile in proxy_pool._profiles.values())
    claim.assert_called_once()


def test_operation_cancellation_returns_just_claimed_route_without_delivery():
    token = CancellationToken(run_id=1, token="test", checker=lambda *_args: False)
    lease = object()

    def late_claim(*_args, **_kwargs):
        token.request_local()
        return lease

    with operation_context(token), patch.object(cfg, "PROXY_POOL_WAIT_TIMEOUT", 0), \
         patch.object(proxy_pool, "start"), \
         patch.object(proxy_pool.store, "claim", side_effect=late_claim), \
         patch.object(proxy_pool.store, "release") as release:
        with pytest.raises(OperationCancelled):
            proxy_pool.acquire(api_url="https://example.test/proxies")
    release.assert_called_once_with(lease, reason="allocation_cancelled", cooldown=0)


def test_stopped_pool_ends_unbounded_wait():
    with patch.object(cfg, "PROXY_POOL_WAIT_TIMEOUT", 0), patch.object(proxy_pool, "start"), \
         patch.object(proxy_pool._stop, "is_set", return_value=True), \
         patch.object(proxy_pool.store, "claim", return_value=None):
        with pytest.raises(proxy_pool.ProxyPoolTimeout, match="已停止"):
            proxy_pool.acquire(api_url="https://example.test/proxies")


def test_explicit_zero_timeout_still_ends_immediately():
    with patch.object(cfg, "PROXY_POOL_WAIT_TIMEOUT", 0), patch.object(proxy_pool, "start"), \
         patch.object(proxy_pool.store, "claim") as claim:
        with pytest.raises(proxy_pool.ProxyPoolTimeout):
            proxy_pool.acquire(api_url="https://example.test/proxies", timeout=0)
    claim.assert_not_called()


def test_positive_configured_timeout_keeps_its_wait_budget():
    clock = [0.0]

    def no_inventory(*_args, **_kwargs):
        clock[0] = 2.0
        return None

    with patch.object(cfg, "PROXY_POOL_WAIT_TIMEOUT", 1), patch.object(proxy_pool, "start"), \
         patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
         patch.object(proxy_pool._stop, "wait"), \
         patch.object(proxy_pool.store, "claim", side_effect=no_inventory) as claim:
        with pytest.raises(proxy_pool.ProxyPoolTimeout, match="等待超时"):
            proxy_pool.acquire(api_url="https://example.test/proxies")
    claim.assert_called_once()


def test_reuse_limit_exhaustion_waits_for_other_inventory_in_same_budget():
    clock = [0.0]
    lease = object()
    progress = []
    attempts = [ProxyReuseLimitError("198.51.100.1", 3), lease]
    with patch.object(proxy_pool, "start"), \
         patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
         patch.object(proxy_pool._stop, "wait"), \
         patch.object(proxy_pool.store, "claim", side_effect=attempts):
        received = proxy_pool.acquire(
            api_url="https://example.test/proxies", purpose="plan-check", allow_reuse=True,
            reuse_limit=3, timeout=1, progress_callback=progress.append,
        )
    assert received is lease
    assert any("查询次数上限" in message for message in progress)


def test_reuse_limit_exhaustion_remains_visible_when_wait_budget_ends():
    clock = [0.0]

    def exhausted(*_args, **_kwargs):
        clock[0] = 2.0
        raise ProxyReuseLimitError("198.51.100.1", 3)

    with patch.object(proxy_pool, "start"), \
         patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
         patch.object(proxy_pool._stop, "wait"), \
         patch.object(proxy_pool.store, "claim", side_effect=exhausted):
        with pytest.raises(proxy_pool.ProxyPoolTimeout, match="查询次数上限"):
            proxy_pool.acquire(
                api_url="https://example.test/proxies", purpose="plan-check", allow_reuse=True,
                reuse_limit=3, timeout=1,
            )


def _queued_state(key):
    state = pool_v2.ProducerState(key, "1024proxy", {"session_minutes": 30}, "JP")
    pending = pool_v2.PendingEndpoint(
        "192.0.2.1:80", datetime.now(), datetime.now() + timedelta(minutes=30),
    )
    state.queue.put(({"resource_id": key}, pending))
    return state


def test_equal_demand_profiles_both_receive_worker_service():
    """同需求国家的已预留候选都能被共享检测 worker 消化。"""
    first, second = _queued_state("first"), _queued_state("second")
    seen = []
    with patch.dict(pool_v2._STATES, {"first": first, "second": second}, clear=True), \
         patch.object(pool_v2, "_need_for_state", return_value=1):
        for _ in range(2):
            state = pool_v2._pick_state()
            seen.append(state.key)
            state.queue.get_nowait()
    assert set(seen) == {"first", "second"}


def test_two_workers_validate_different_waiting_profiles_concurrently():
    """一个国家的慢网络检测不能阻止另一国家并行检测。"""
    first, second = _queued_state("first"), _queued_state("second")
    stop = threading.Event()
    barrier = threading.Barrier(2)
    seen = []

    def validate(state, *_args, **_kwargs):
        seen.append(state.key)
        barrier.wait(timeout=3)
        stop.set()

    with patch.dict(pool_v2._STATES, {"first": first, "second": second}, clear=True), \
         patch.object(pool_v2, "_STOP", stop), \
         patch.object(pool_v2, "_need_for_state", return_value=1), \
         patch.object(pool_v2, "_validate_and_publish", side_effect=validate), \
         ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(pool_v2._worker_loop, index) for index in range(2)]
        try:
            for future in futures:
                future.result(timeout=5)
        finally:
            stop.set()
    assert set(seen) == {"first", "second"}


def test_twenty_concurrent_maintenance_calls_merge_before_database_work():
    """存储维护仍合并重复调用，不让重复调用占住数据库连接。"""
    started = threading.Barrier(20)
    entered = threading.Event()
    release = threading.Event()

    def maintain(**_kwargs):
        entered.set()
        assert release.wait(5)
        return []

    def run(_):
        started.wait(timeout=5)
        return proxy_pool.store.maintenance(max_idle=300, min_ready=0)

    with patch.object(proxy_pool.store.record_store, "init"), \
         patch.object(proxy_pool.store, "_maintain_active", side_effect=maintain) as active, \
         patch.object(proxy_pool.store, "_maintain_terminal_history"), \
         ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(run, index) for index in range(20)]
        try:
            assert entered.wait(3)
            finished, _ = wait(futures, timeout=0.5)
            assert len(finished) == 19
        finally:
            release.set()
        assert all(future.result(timeout=5) == [] for future in futures)
    active.assert_called_once()


def test_storage_maintenance_does_not_block_v2_worker_delivery():
    """独立维护等待时，已预留候选仍能被 worker 检测并交付。"""
    entered, release, delivered, stop = (threading.Event() for _ in range(4))
    state = _queued_state("jp")

    def maintain(**_kwargs):
        entered.set()
        assert release.wait(5)
        return []

    def validate(*_args, **_kwargs):
        delivered.set()
        stop.set()

    with patch.dict(pool_v2._STATES, {state.key: state}, clear=True), \
         patch.object(pool_v2, "_STOP", stop), \
         patch.object(pool_v2, "_need_for_state", return_value=1), \
         patch.object(pool_v2, "_validate_and_publish", side_effect=validate), \
         patch.object(proxy_pool.store.record_store, "init"), \
         patch.object(proxy_pool.store, "_maintain_active", side_effect=maintain), \
         patch.object(proxy_pool.store, "_maintain_terminal_history"), \
         ThreadPoolExecutor(max_workers=2) as executor:
        maintenance = executor.submit(proxy_pool.store.maintenance, max_idle=300, min_ready=0)
        worker = None
        try:
            assert entered.wait(3)
            worker = executor.submit(pool_v2._worker_loop, 0)
            assert delivered.wait(3)
            assert not maintenance.done()
        finally:
            stop.set()
            release.set()
        maintenance.result(timeout=5)
        if worker is not None:
            worker.result(timeout=5)


def test_impossible_lifetime_fails_before_start_or_supplier_request():
    with patch.object(proxy_pool, "start") as start, patch.object(cfg, "PROXY_POOL_MIN_TTL", 300):
        with pytest.raises(proxy_pool.ProxyPoolConfigurationError):
            proxy_pool.acquire(api_url="https://example.test/proxies", session_minutes=5)
    start.assert_not_called()


def test_incompatible_v2_profile_does_not_spend_supplier_requests():
    """动态供给入口同样必须在访问供应商之前拒绝不可能的寿命。"""
    options = proxy_pool._provider_options(region="JP", session_minutes=5)
    options["api_url"] = "https://example.test/proxies"
    key = proxy_pool._profile_key("1024proxy", options)
    profile = proxy_pool.Profile(key, "1024proxy", options, waiting=1)
    state = pool_v2.ProducerState(key, "1024proxy", options, "JP")
    with patch.object(proxy_pool, "_profiles", {key: profile}), \
         patch.object(proxy_pool, "_profile_is_current", return_value=True), \
         patch.object(cfg, "PROXY_POOL_MIN_TTL", 300), \
         patch.object(pool_v2.store, "reserve_refill_slots") as reserve, \
         patch("core.proxy.supply.request_candidate_endpoints") as fetch:
        with pytest.raises(proxy_pool.ProxyPoolConfigurationError):
            pool_v2._produce_once(state, pool_v2._policy())
    reserve.assert_not_called()
    fetch.assert_not_called()


def test_late_database_claim_is_returned_without_delivery():
    clock = [0.0]
    lease = object()
    def slow_claim(*args, **kwargs):
        clock[0] = 2.0
        return lease
    with patch.object(proxy_pool, "start"), patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
         patch.object(proxy_pool.store, "claim", side_effect=slow_claim), \
         patch.object(proxy_pool.store, "release") as release:
        with pytest.raises(proxy_pool.ProxyPoolTimeout):
            proxy_pool.acquire(api_url="https://example.test/proxies", session_minutes=30, timeout=1)
    release.assert_called_once_with(lease, reason="allocation_cancelled", cooldown=0)


@pytest.mark.parametrize("cancel_during_confirmation", [False, True])
def test_slow_delivery_confirmation_returns_unhanded_lease(cancel_during_confirmation):
    clock = [0.0]
    token = CancellationToken(run_id=1, token="test", checker=lambda *_args: False)
    lease = SimpleNamespace(metadata={"pool_resource_id": "test-resource"})

    def confirm(_lease):
        clock[0] = 3.0
        if cancel_during_confirmation:
            token.request_local()
        return True

    expected_error = OperationCancelled if cancel_during_confirmation else proxy_pool.ProxyPoolTimeout
    with operation_context(token), patch.object(proxy_pool, "start"), \
         patch.object(proxy_pool.time, "monotonic", side_effect=lambda: clock[0]), \
         patch.object(proxy_pool.store, "claim", return_value=lease), \
         patch.object(proxy_pool.store, "mark_delivered", side_effect=confirm), \
         patch.object(proxy_pool.store, "release") as release:
        with pytest.raises(expected_error):
            proxy_pool.acquire(api_url="https://example.test/proxies", timeout=1)
    release.assert_called_once_with(lease, reason="allocation_cancelled", cooldown=0, before_delivery=True)
