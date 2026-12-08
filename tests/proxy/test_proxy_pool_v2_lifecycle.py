"""代理池动态供给和停止契约；网络与持久边界均使用受控替身。"""
import queue
import threading
from datetime import datetime, timedelta
from unittest.mock import patch

import pytest

from config import proxy as cfg
from core.proxy import pool, pool_v2


@pytest.fixture(autouse=True)
def isolated_engine(monkeypatch):
    monkeypatch.setattr(pool_v2, "_STOP", threading.Event())
    monkeypatch.setattr(pool_v2, "_STOP_CALLS", 0)
    monkeypatch.setattr(pool_v2, "_PRODUCERS", [])
    monkeypatch.setattr(pool_v2, "_WORKERS", [])
    monkeypatch.setattr(pool_v2, "_MAINTENANCE", None)
    monkeypatch.setattr(pool_v2, "_STATES", {})
    monkeypatch.setattr(pool_v2, "_NEED_CACHE", {})
    monkeypatch.setattr(pool, "_profiles", {})
    monkeypatch.setattr(pool, "_stop", threading.Event())
    yield
    pool_v2._STOP.set()
    for state in pool_v2._STATES.values():
        if hasattr(state, "cancelled"):
            state.cancelled.set()
    for thread in pool_v2._PRODUCERS + pool_v2._WORKERS + ([pool_v2._MAINTENANCE] if pool_v2._MAINTENANCE else []):
        thread.join(timeout=1)


def supply_config(monkeypatch):
    monkeypatch.setattr(cfg, "PROXY_POOL_SOURCE", "711proxy")
    monkeypatch.setattr(cfg, "PROXY_711_API_URL", "https://supplier.invalid/list?key=private")
    monkeypatch.setattr(cfg, "PROXY_711_PROTOCOL", "http")
    monkeypatch.setattr(cfg, "PROXY_711_SESSION_MINUTES", 30)
    monkeypatch.setattr(cfg, "PROXY_POOL_DEFAULT_COUNTRY", "IN")
    monkeypatch.setattr(cfg, "PROXY_POOL_COUNTRIES", [])
    monkeypatch.setattr(cfg, "PLAN_CHECK_COUNTRIES", [])
    monkeypatch.setattr(cfg, "PROXY_POOL_WORKERS", 1)


def state_with_waiter():
    options = {"api_url": "https://supplier.invalid/list", "protocol": "http", "session_minutes": 30, "region": "IN"}
    profile = pool._profile("711proxy", options)
    profile.waiting = 2
    return pool_v2.ProducerState(profile.key, "711proxy", options, "IN")


def policy():
    return {"min_ready": 0, "max_size": 3, "batch_size": 100, "low_watermark": 10,
            "max_idle": 300, "min_ttl": 30, "pending_min_remaining": 0, "preflight_mode": "off"}


def test_zero_pending_threshold_keeps_short_lived_supplier_candidate(monkeypatch):
    monkeypatch.setattr(cfg, "PROXY_POOL_PENDING_MIN_REMAINING", 0)
    state = state_with_waiter()
    state.pending.append(pool_v2.PendingEndpoint("1.2.3.4:80", datetime.now(), datetime.now() + timedelta(seconds=40)))
    with patch("core.proxy.supply.request_candidate_endpoints", side_effect=AssertionError("不应重新申请")):
        assert pool_v2._ensure_pending(state, pool_v2._policy()) is False
    assert len(state.pending) == 1


def test_configured_states_include_manual_source(monkeypatch):
    monkeypatch.setattr(cfg, "PROXY_POOL_SOURCE", "manual")
    monkeypatch.setattr(cfg, "PROXY_POOL", ["http://name:secret@proxy.invalid:80"])
    monkeypatch.setattr(cfg, "PROXY_POOL_DEFAULT_COUNTRY", "JP")
    monkeypatch.setattr(cfg, "PROXY_POOL_COUNTRIES", [])
    monkeypatch.setattr(cfg, "PLAN_CHECK_COUNTRIES", [])
    states = pool_v2._configured_states()
    assert {state.provider for state in states} == {"proxy_pool"}
    assert {state.country for state in states} == {"", "JP"}


def test_waiting_non_prewarm_country_is_discovered(monkeypatch):
    supply_config(monkeypatch)
    profile = pool._profile("711proxy", pool._provider_options("711proxy", region="VN"))
    profile.waiting = 1
    assert "VN" in {state.country for state in pool_v2._configured_states()}


def test_config_change_discards_old_pending_and_queued_slots(monkeypatch):
    supply_config(monkeypatch)
    old = pool_v2._configured_states()[0]
    old.pending.append(pool_v2.PendingEndpoint("1.2.3.4:80", datetime.now(), datetime.now() + timedelta(minutes=30)))
    old.queue.put(({"resource_id": "old-slot"}, old.pending[0]))
    released = []
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda slot, code: released.append(slot["resource_id"]))
    monkeypatch.setattr(cfg, "PROXY_711_PROTOCOL", "socks5")
    states = pool_v2._configured_states()
    assert all(state.key != old.key for state in states)
    assert not old.pending and old.queue.empty()
    assert released == ["old-slot"]


def test_reserves_capacity_before_requesting_supplier_and_keeps_batch(monkeypatch):
    state = state_with_waiter()
    slots = [{"resource_id": "slot-a"}, {"resource_id": "slot-b"}]
    steps = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True, raising=False)
    def reserve(*args, **kwargs):
        assert kwargs["profile_scope"] is True
        steps.append("reserved")
        return slots
    def request(*args, **kwargs):
        assert steps == ["reserved"]
        return [f"10.0.0.{index}:80" for index in range(100)]
    monkeypatch.setattr(pool_v2.store, "reserve_refill_slots", reserve)
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda *_args: None)
    monkeypatch.setattr("core.proxy.supply.request_candidate_endpoints", request)
    assert pool_v2._produce_once(state, policy()) is True
    assert state.queue.qsize() == 2
    assert len(state.pending) == 98


def test_full_capacity_does_not_request_supplier(monkeypatch):
    state = state_with_waiter()
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True, raising=False)
    monkeypatch.setattr(pool_v2.store, "reserve_refill_slots", lambda *_args, **_kwargs: [])
    with patch("core.proxy.supply.request_candidate_endpoints", side_effect=AssertionError("满池不得请求供应商")):
        assert pool_v2._produce_once(state, policy()) is False
    assert not state.pending and state.queue.empty()


def test_request_error_releases_all_reserved_slots(monkeypatch):
    state = state_with_waiter()
    released = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True, raising=False)
    monkeypatch.setattr(pool_v2.store, "reserve_refill_slots", lambda *_args, **_kwargs: [{"resource_id": "a"}, {"resource_id": "b"}])
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda slot, code: released.append(slot["resource_id"]))
    with patch("core.proxy.supply.request_candidate_endpoints", side_effect=RuntimeError("供应商失败")):
        with pytest.raises(RuntimeError):
            pool_v2._produce_once(state, policy())
    assert released == ["a", "b"]


def test_stop_during_request_cannot_queue_candidates(monkeypatch):
    state = state_with_waiter()
    released = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True, raising=False)
    monkeypatch.setattr(pool_v2.store, "reserve_refill_slots", lambda *_args, **_kwargs: [{"resource_id": "a"}])
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda slot, code: released.append(slot["resource_id"]))
    def request(*args, **kwargs):
        pool_v2._STOP.set()
        return ["1.2.3.4:80"]
    monkeypatch.setattr("core.proxy.supply.request_candidate_endpoints", request)
    assert pool_v2._produce_once(state, policy()) is False
    assert state.queue.empty() and not state.pending
    assert released == ["a"]


def test_queue_full_releases_only_unqueued_slots(monkeypatch):
    state = state_with_waiter()
    state.queue = queue.Queue(maxsize=1)
    released = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True, raising=False)
    monkeypatch.setattr(pool_v2.store, "reserve_refill_slots", lambda *_args, **_kwargs: [{"resource_id": "a"}, {"resource_id": "b"}, {"resource_id": "c"}])
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda slot, code: released.append(slot["resource_id"]))
    monkeypatch.setattr("core.proxy.supply.request_candidate_endpoints", lambda *_args, **_kwargs: ["1.2.3.4:80", "2.3.4.5:80", "3.4.5.6:80"])
    assert pool_v2._produce_once(state, policy()) is True
    assert state.queue.get_nowait()[0]["resource_id"] == "a"
    assert released == ["b", "c"]
    assert len(state.pending) == 2


def test_stop_waits_for_maintenance_and_reports_timeout_without_restart(monkeypatch):
    entered = threading.Event()
    release = threading.Event()
    def maintenance():
        entered.set()
        release.wait(2)
    thread = threading.Thread(target=maintenance)
    pool_v2._MAINTENANCE = thread
    thread.start()
    assert entered.wait(1)
    try:
        assert pool_v2.running() is True
        assert pool_v2.stop(timeout=0) is False
        with patch("core.runtime.execution_access.component_start_allowed", return_value=True):
            pool_v2.start()
        assert pool_v2._STOP.is_set()
        assert pool_v2._MAINTENANCE is thread
    finally:
        release.set()
        thread.join(1)
    assert pool_v2.stop(timeout=1) is True


def test_facade_stop_reports_engine_failure(monkeypatch):
    monkeypatch.setattr(pool_v2, "running", lambda: True)
    monkeypatch.setattr(pool_v2, "stop", lambda **_kwargs: (_ for _ in ()).throw(RuntimeError("停止失败")))
    assert pool.stop() is False


def test_start_discovers_new_waiter_while_threads_are_running(monkeypatch):
    supply_config(monkeypatch)
    entered = threading.Event()
    countries = []
    def producer(state):
        countries.append(state.country)
        if state.country == "VN":
            entered.set()
        pool_v2._STOP.wait(2)
    monkeypatch.setattr(pool_v2, "_producer_loop", producer)
    monkeypatch.setattr(pool_v2, "_worker_loop", lambda _index: pool_v2._STOP.wait(2))
    monkeypatch.setattr(pool_v2, "_maintenance_loop", lambda: pool_v2._STOP.wait(2))
    with patch("core.runtime.execution_access.component_start_allowed", return_value=True):
        pool_v2.start(prewarm=True)
        profile = pool._profile("711proxy", pool._provider_options("711proxy", region="VN"))
        profile.waiting = 1
        pool_v2.start()
    assert entered.wait(1)
    assert countries.count("VN") == 1
    assert profile.waiting == 1


def test_manual_candidate_uses_full_url_and_actual_exit_country(monkeypatch):
    url = "http://name:secret@proxy.invalid:80"
    state = pool_v2.ProducerState("manual", "proxy_pool", {"urls": [url]}, "")
    published = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True, raising=False)
    monkeypatch.setattr(pool_v2.lease_store, "reserve_pending", lambda **kwargs: published.append(kwargs))
    monkeypatch.setattr(pool_v2.lease_store, "activate", lambda **_kwargs: None)
    monkeypatch.setattr(pool_v2.lease_store, "abort", lambda *_args: None)
    monkeypatch.setattr(pool_v2.store, "publish", lambda slot, lease: published.append(lease) or True)
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda *_args: None)
    monkeypatch.setattr(pool_v2, "_preflight_ok", lambda *_args: (True, "off"))
    monkeypatch.setattr("core.proxy.provider._validate_proxy_with_retries", lambda proxy_url, *_args, **_kwargs: ("1.2.3.4", "JP") if proxy_url == url else (None, None))
    pool_v2._validate_and_publish(state, {"resource_id": "manual-slot"}, url)
    assert published[0]["proxy_url"] == url
    assert published[0]["endpoint"] == "proxy.invalid:80"
    assert published[-1].region == "JP"


def test_cancelled_validation_aborts_own_lease_before_publication(monkeypatch):
    state = state_with_waiter()
    effects = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True, raising=False)
    monkeypatch.setattr(pool_v2.lease_store, "reserve_pending", lambda **_kwargs: effects.append("reserved"))
    monkeypatch.setattr(pool_v2.lease_store, "activate", lambda **_kwargs: effects.append("activated"))
    monkeypatch.setattr(pool_v2.lease_store, "abort", lambda *_args: effects.append("aborted"))
    monkeypatch.setattr(pool_v2.store, "publish", lambda *_args: effects.append("published") or True)
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda *_args: effects.append("failed"))
    monkeypatch.setattr(pool_v2, "_preflight_ok", lambda *_args: (True, "off"))
    def validate(*_args, **_kwargs):
        pool_v2._STOP.set()
        return "1.2.3.4", "IN"
    monkeypatch.setattr("core.proxy.provider._validate_proxy_with_retries", validate)
    pool_v2._validate_and_publish(state, {"resource_id": "slot"}, "1.2.3.4:80")
    assert effects == ["reserved", "aborted", "failed"]


def test_manual_target_mismatch_releases_slot_for_next_candidate(monkeypatch):
    state = pool_v2.ProducerState("manual", "proxy_pool", {"urls": ["http://proxy.invalid:80"], "region": "US"}, "US")
    effects = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(pool_v2.lease_store, "reserve_pending", lambda **_kwargs: effects.append("reserved"))
    monkeypatch.setattr(pool_v2.lease_store, "activate", lambda **_kwargs: effects.append("activated"))
    monkeypatch.setattr(pool_v2.lease_store, "abort", lambda *_args: effects.append("aborted"))
    monkeypatch.setattr(pool_v2.store, "publish", lambda *_args: effects.append("published") or True)
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda _slot, code: effects.append(code))
    monkeypatch.setattr(pool_v2, "_preflight_ok", lambda *_args: (True, "off"))
    monkeypatch.setattr("core.proxy.provider._validate_proxy_with_retries", lambda *_args, **_kwargs: ("1.2.3.4", "JP"))
    pool_v2._validate_and_publish(state, {"resource_id": "slot"}, "http://proxy.invalid:80")
    assert effects == ["reserved", "aborted", "proxy_exit_region_mismatch"]


def test_manual_produce_queues_urls_without_supplier_request(monkeypatch):
    urls = ["http://first.invalid:80", "socks5://name:secret@second.invalid:1080"]
    profile = pool._profile("proxy_pool", {"urls": urls, "region": "JP"})
    profile.waiting = 1
    state = pool_v2.ProducerState(profile.key, profile.provider, profile.options, "JP")
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(pool_v2.store, "reserve_refill_slots", lambda *_args, **_kwargs: [{"resource_id": "one"}])
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda *_args: None)
    with patch("core.proxy.supply.request_candidate_endpoints", side_effect=AssertionError("手动来源不得请求供应商")):
        assert pool_v2._produce_once(state, policy()) is True
    assert state.queue.get_nowait()[1].endpoint == "http://first.invalid:80"
    assert [item.endpoint for item in state.pending] == ["socks5://name:secret@second.invalid:1080"]


def test_cancelled_after_activation_aborts_before_publication(monkeypatch):
    state = state_with_waiter()
    effects = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(pool_v2.lease_store, "reserve_pending", lambda **_kwargs: effects.append("reserved"))
    monkeypatch.setattr(pool_v2.lease_store, "abort", lambda *_args: effects.append("aborted"))
    monkeypatch.setattr(pool_v2.store, "publish", lambda *_args: effects.append("published") or True)
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda *_args: effects.append("failed"))
    monkeypatch.setattr(pool_v2, "_preflight_ok", lambda *_args: (True, "off"))
    monkeypatch.setattr("core.proxy.provider._validate_proxy_with_retries", lambda *_args, **_kwargs: ("1.2.3.4", "IN"))
    def activate(**_kwargs):
        effects.append("activated")
        state.cancelled.set()
    monkeypatch.setattr(pool_v2.lease_store, "activate", activate)
    pool_v2._validate_and_publish(state, {"resource_id": "one"}, "1.2.3.4:80")
    assert effects == ["reserved", "activated", "aborted", "failed"]


def test_stop_timeout_keeps_inflight_worker_until_cleanup_then_allows_restart(monkeypatch):
    state = state_with_waiter()
    state.queue.put(({"resource_id": "one"}, pool_v2.PendingEndpoint("1.2.3.4:80", datetime.now(), datetime.now() + timedelta(minutes=30))))
    pool_v2._STATES[state.key] = state
    entered, release = threading.Event(), threading.Event()
    effects = []
    monkeypatch.setattr(pool, "_profile_is_current", lambda *_args, **_kwargs: True)
    monkeypatch.setattr(pool_v2, "_need_for_state", lambda *_args: 1)
    monkeypatch.setattr(pool_v2.lease_store, "reserve_pending", lambda **_kwargs: effects.append("reserved"))
    monkeypatch.setattr(pool_v2.lease_store, "abort", lambda *_args: effects.append("aborted"))
    monkeypatch.setattr(pool_v2.lease_store, "activate", lambda **_kwargs: effects.append("activated"))
    monkeypatch.setattr(pool_v2.store, "publish", lambda *_args: effects.append("published") or True)
    monkeypatch.setattr(pool_v2.store, "fail_slot", lambda *_args: effects.append("failed"))
    monkeypatch.setattr(pool_v2, "_preflight_ok", lambda *_args: (True, "off"))
    def validate(*_args, **_kwargs):
        entered.set()
        assert release.wait(2)
        return "1.2.3.4", "IN"
    monkeypatch.setattr("core.proxy.provider._validate_proxy_with_retries", validate)
    worker = threading.Thread(target=pool_v2._worker_loop, args=(0,))
    pool_v2._WORKERS.append(worker)
    worker.start()
    assert entered.wait(1)
    try:
        assert pool_v2.stop(timeout=0) is False
        assert effects == ["reserved"]
        with patch("core.runtime.execution_access.component_start_allowed", return_value=True):
            pool_v2.start()
        assert pool_v2._WORKERS == [worker]
        assert pool._stop.is_set() and pool_v2._STOP.is_set()
    finally:
        release.set()
        worker.join(1)
    assert effects == ["reserved", "aborted", "failed"]
    assert pool_v2.stop(timeout=1) is True
    monkeypatch.setattr(pool_v2, "_configured_states", lambda: [])
    monkeypatch.setattr(pool_v2, "_worker_loop", lambda _index: pool_v2._STOP.wait(2))
    monkeypatch.setattr(pool_v2, "_maintenance_loop", lambda: pool_v2._STOP.wait(2))
    monkeypatch.setattr(cfg, "PROXY_POOL_WORKERS", 1)
    with patch("core.runtime.execution_access.component_start_allowed", return_value=True):
        pool_v2.start()
    assert not pool._stop.is_set() and not pool_v2._STOP.is_set()
    assert pool_v2.running()


@pytest.mark.parametrize("changed", ["PROXY_711_API_URL", "PROXY_711_PROTOCOL", "PROXY_711_SESSION_MINUTES", "PROXY_POOL_SOURCE"])
def test_old_connection_profile_is_rejected_after_hot_change(monkeypatch, changed):
    supply_config(monkeypatch)
    state = pool_v2._configured_states()[0]
    next_values = {"PROXY_711_API_URL": "https://other.invalid/list", "PROXY_711_PROTOCOL": "socks5",
                   "PROXY_711_SESSION_MINUTES": 20, "PROXY_POOL_SOURCE": "manual"}
    monkeypatch.setattr(cfg, changed, next_values[changed])
    assert pool._profile_is_current(state) is False
    with patch.object(pool_v2.store, "reserve_refill_slots", side_effect=AssertionError("旧配置不得预留")):
        assert pool_v2._produce_once(state, policy()) is False


def test_start_cannot_replace_generation_before_stop_final_cleanup(monkeypatch):
    created = []
    class FinishedThread:
        def is_alive(self):
            return False
        def join(self, timeout=None):
            pool_v2.start()
    class NewThread:
        def __init__(self, **_kwargs):
            created.append(self)
            self.alive = False
        def start(self):
            self.alive = True
        def is_alive(self):
            return self.alive
        def join(self, timeout=None):
            self.alive = False
    pool_v2._WORKERS.append(FinishedThread())
    monkeypatch.setattr(pool_v2, "_configured_states", lambda: [])
    monkeypatch.setattr(pool_v2.threading, "Thread", NewThread)
    monkeypatch.setattr(cfg, "PROXY_POOL_WORKERS", 1)
    with patch("core.runtime.execution_access.component_start_allowed", return_value=True):
        assert pool_v2.stop(timeout=1) is True
        assert created == []
        pool_v2.start()
    assert len(created) == 2
    assert pool_v2.running()


def test_non_prewarm_profile_keeps_pending_until_active_idle_window_expires(monkeypatch):
    supply_config(monkeypatch)
    monkeypatch.setattr(cfg, "PROXY_POOL_MAX_IDLE", 10)
    clock = [100.0]
    monkeypatch.setattr(pool_v2.time, "monotonic", lambda: clock[0])
    profile = pool._profile("711proxy", pool._provider_options("711proxy", region="US"))
    profile.waiting = 1
    state = next(state for state in pool_v2._configured_states() if state.key == profile.key)
    candidate = pool_v2.PendingEndpoint("1.2.3.4:80", datetime.now(), datetime.now() + timedelta(minutes=30))
    state.pending.append(candidate)
    profile.waiting = 0
    profile.touched = 100.0

    clock[0] = 105.0
    warm = {state.key: state for state in pool_v2._configured_states()}
    assert warm.get(profile.key) is state
    assert not state.cancelled.is_set()
    assert list(state.pending) == [candidate]

    clock[0] = 111.0
    expired = {state.key: state for state in pool_v2._configured_states()}
    assert profile.key not in expired
    assert state.cancelled.is_set()
    assert not state.pending
