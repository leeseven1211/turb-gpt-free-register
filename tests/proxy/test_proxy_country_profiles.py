import json
import threading
from contextlib import contextmanager
from itertools import count
from types import SimpleNamespace
from datetime import datetime
from unittest.mock import patch

import pytest

from config import account as account_cfg
from config import proxy as cfg
from core.proxy import account_routes as account_proxy, pool as proxy_pool, pool_v2
from core.proxy.provider import ProxyLease
from tests.support_pg import PostgresTestCase
from core.storage import records as record_store


def test_country_profiles_are_isolated_by_region():
    with patch.object(proxy_pool, "_profiles", {}):
        jp = proxy_pool._profile("1024proxy", proxy_pool._provider_options(region="JP"))
        vn = proxy_pool._profile("1024proxy", proxy_pool._provider_options(region="VN"))
    assert jp.key != vn.key
    assert jp.options["region"] == "JP"
    assert vn.options["region"] == "VN"


def test_v2_cold_start_creates_configured_country_profiles_without_fetching():
    """配置国家只创建冷 profile，没有任务时不预留或购买线路。"""
    with patch.object(proxy_pool, "_profiles", {}), \
         patch.dict(pool_v2._STATES, {}, clear=True), \
         patch.object(pool_v2, "_STOP", threading.Event()), \
         patch.object(cfg, "PLAN_CHECK_COUNTRIES", ["JP", "VN"]), \
         patch.object(cfg, "PROXY_POOL_DEFAULT_COUNTRY", "JP"), \
         patch.object(cfg, "PROXY_POOL_COUNTRIES", []), \
         patch.object(cfg, "PROXY_POOL_SOURCE", "1024proxy"), \
         patch.object(cfg, "REGISTRATION_PROXY_MODE", "none"), \
         patch.object(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "provider:1024proxy"), \
         patch.object(cfg, "ACCOUNT_ACTION_PROXY_MODE", "provider:1024proxy"), \
         patch.object(cfg, "PROXY_1024_API_URL", "https://proxy.example.test/api"), \
         patch.object(pool_v2.store, "reserve_refill_slots") as reserve, \
         patch("core.proxy.supply.request_candidate_endpoints") as fetch:
        states = pool_v2._configured_states()
        assert {state.country for state in states} == {"JP", "VN"}
        assert all(profile.waiting == 0 for profile in proxy_pool._profiles.values())
        assert all(pool_v2._produce_once(state, pool_v2._policy()) is False for state in states)
    reserve.assert_not_called()
    fetch.assert_not_called()


def test_v2_country_configuration_ignores_legacy_direct_routes():
    """历史直连配置不能覆盖当前统一池的国家及来源。"""
    with patch.object(proxy_pool, "_profiles", {}), \
         patch.dict(pool_v2._STATES, {}, clear=True), \
         patch.object(cfg, "PLAN_CHECK_COUNTRIES", ["JP"]), \
         patch.object(cfg, "PROXY_POOL_DEFAULT_COUNTRY", "JP"), \
         patch.object(cfg, "PROXY_POOL_COUNTRIES", []), \
         patch.object(cfg, "PROXY_POOL_SOURCE", "1024proxy"), \
         patch.object(cfg, "REGISTRATION_PROXY_MODE", "none"), \
         patch.object(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "direct"), \
         patch.object(cfg, "ACCOUNT_ACTION_PROXY_MODE", "direct"), \
         patch.object(cfg, "PROXY_1024_API_URL", "https://proxy.example.test/api"):
        states = pool_v2._configured_states()
        assert {(state.provider, state.country) for state in states} == {("1024proxy", "JP")}
        assert {profile.options.get("region") for profile in proxy_pool._profiles.values()} == {"JP"}


def test_snapshot_country_pools_contains_only_safe_aggregates():
    jp = proxy_pool.Profile("jp-key", "1024proxy", {"region": "JP"}, waiting=2)
    vn = proxy_pool.Profile("vn-key", "1024proxy", {"region": "VN"}, waiting=0)
    policy = {
        "min_ready": 2, "max_size": 20, "wait_timeout": 0, "min_ttl": 300,
        "max_idle": 300, "workers": 2,
    }
    with patch.object(proxy_pool, "_profiles", {jp.key: jp, vn.key: vn}), \
         patch.object(proxy_pool, "settings", return_value=policy), \
         patch.object(cfg, "PLAN_CHECK_COUNTRIES", []), \
         patch.object(proxy_pool.store, "counts", side_effect=lambda key=None: {"ready": 1} if key == "jp-key" else {"leased": 2}), \
         patch.object(proxy_pool.store, "public_items", return_value=[]):
        snapshot = proxy_pool.snapshot()
    assert snapshot["country_pools"] == [
            {"provider": "1024proxy", "region": "JP", "counts": {"ready": 1}, "waiting_local": 2, "target_ready": 2, "configured": False,
             "last_supply_error": None, "last_supply_error_class": None, "retry_after_seconds": 0},
            {"provider": "1024proxy", "region": "VN", "counts": {"leased": 2}, "waiting_local": 0, "target_ready": 0, "configured": False,
             "last_supply_error": None, "last_supply_error_class": None, "retry_after_seconds": 0},
    ]
    assert "endpoint" not in json.dumps(snapshot["country_pools"])
    assert "url" not in json.dumps(snapshot["country_pools"])


def test_snapshot_hides_idle_removed_profiles_and_marks_historical_active_profiles():
    current_options = proxy_pool._provider_options(region="JP")
    current_options["api_url"] = "https://proxy.example.test/api"
    current = proxy_pool.Profile(proxy_pool._profile_key("1024proxy", current_options), "1024proxy", current_options, waiting=0)
    old_same_country = proxy_pool.Profile("old-jp", "1024proxy", {"region": "JP", "api_url": "old"}, waiting=0)
    old_waiter = proxy_pool.Profile("old-vn", "1024proxy", {"region": "VN", "api_url": "old"}, waiting=1)
    idle_removed = proxy_pool.Profile("idle-us", "1024proxy", {"region": "US", "api_url": "old"}, waiting=0)
    policy = {
        "min_ready": 2, "max_size": 20, "wait_timeout": 0, "min_ttl": 300,
        "max_idle": 300, "workers": 2,
    }
    counts = {
        current.key: {},
        old_same_country.key: {"ready": 1},
        old_waiter.key: {},
        idle_removed.key: {},
    }
    with patch.object(proxy_pool, "_profiles", {
        current.key: current, old_same_country.key: old_same_country,
        old_waiter.key: old_waiter, idle_removed.key: idle_removed,
    }), patch.object(proxy_pool, "settings", return_value=policy), \
         patch.object(cfg, "PLAN_CHECK_COUNTRIES", ["JP"]), \
         patch.object(cfg, "REGISTRATION_PROXY_MODE", "none"), \
         patch.object(cfg, "PROXY_1024_API_URL", "https://proxy.example.test/api"), \
         patch.object(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "provider:1024proxy"), \
         patch.object(proxy_pool.store, "counts", side_effect=lambda key=None: counts.get(key, {"ready": 1})), \
         patch.object(proxy_pool.store, "public_items", return_value=[]):
        snapshot = proxy_pool.snapshot()

    rows = snapshot["country_pools"]
    assert [(row["region"], row["configured"], row["target_ready"]) for row in rows] == [
        ("JP", True, 2), ("JP", False, 0), ("VN", False, 1),
    ]


def test_snapshot_includes_region_scoped_static_profiles():
    urls = ["http://192.0.2.30:8080", "http://192.0.2.31:8080"]
    options = {"urls": urls, "region": "JP"}
    static = proxy_pool.Profile(
        proxy_pool._profile_key("proxy_pool", options), "proxy_pool", options, waiting=1,
    )
    with patch.object(proxy_pool, "_profiles", {static.key: static}), \
         patch.object(proxy_pool, "settings", return_value={
             "min_ready": 2, "max_size": 20, "wait_timeout": 0, "min_ttl": 300,
             "max_idle": 300, "workers": 1,
         }), \
         patch.object(cfg, "PLAN_CHECK_COUNTRIES", ["JP"]), \
         patch.object(cfg, "PROXY_POOL_SOURCE", "manual", create=True), \
         patch.object(cfg, "ACCOUNT_ACTION_PROXY", ""), \
         patch.object(cfg, "PROXY_POOL", urls), \
         patch.object(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "pool"), \
         patch.object(proxy_pool.store, "counts", return_value={"ready": 1}), \
         patch.object(proxy_pool.store, "public_items", return_value=[]):
        rows = proxy_pool.snapshot()["country_pools"]

    assert rows == [{
        "provider": "proxy_pool", "region": "JP", "counts": {"ready": 1},
        "waiting_local": 1, "target_ready": 3, "configured": True,
        "last_supply_error": None, "last_supply_error_class": None, "retry_after_seconds": 0,
    }]
    assert urls[0] not in json.dumps(rows)


def test_static_pool_forwards_explicit_plan_country_but_keeps_legacy_path_unchanged():
    lease = ProxyLease("pool-lease", "proxy_pool", "http://192.0.2.1:8080", "192.0.2.1:8080",
                       datetime.now(), exit_ip="198.51.100.1", region="JP")
    with patch("core.proxy.pool.acquire_proxy", return_value=lease) as acquire, \
         patch.multiple(cfg, PROXY_POOL_SOURCE="manual", PROXY_POOL=["http://192.0.2.1:8080"]):
        account_proxy.acquire_account_proxy(account_id=1, purpose="plan-check", source="pool", region="JP")
        plan_call = acquire.call_args
        account_proxy.acquire_account_proxy(account_id=1, purpose="live-check", source="pool")
        legacy_call = acquire.call_args

    assert plan_call.kwargs["country"] == "JP"
    assert "region" not in legacy_call.kwargs


@contextmanager
def _manual_v2(urls, country="JP"):
    """隔离持久层和网络，保留真实 producer 排队及 worker 入库逻辑。"""
    options = {"urls": urls, **({"region": country} if country else {})}
    key = proxy_pool._profile_key("proxy_pool", options)
    profile = proxy_pool.Profile(key, "proxy_pool", options, waiting=1)
    state = pool_v2.ProducerState(key, "proxy_pool", options, country)
    policy = dict(pool_v2._policy(), min_ready=0, max_size=1)
    stop = threading.Event()
    slots = count(1)
    with patch.object(proxy_pool, "_profiles", {key: profile}), \
         patch.multiple(cfg, PROXY_POOL_SOURCE="manual", PROXY_POOL=urls), \
         patch.object(pool_v2, "_STOP", stop), \
         patch.object(pool_v2, "_policy", return_value=policy), \
         patch.object(pool_v2.store, "reserve_refill_slots", side_effect=lambda *_args, **_kwargs: [{"resource_id": f"slot-{next(slots)}"}]) as reserve, \
         patch.object(pool_v2.store, "fail_slot") as fail, \
         patch.object(pool_v2.store, "publish", return_value=True) as publish, \
         patch.object(pool_v2.lease_store, "reserve_pending") as pending, \
         patch.object(pool_v2.lease_store, "activate") as activate, \
         patch.object(pool_v2.lease_store, "abort") as abort, \
         patch.object(pool_v2, "_preflight_ok", return_value=(True, "ok")), \
         patch("core.proxy.supply.request_candidate_endpoints", side_effect=AssertionError("手动地址不应请求供应商")):
        yield SimpleNamespace(state=state, policy=policy, stop=stop, reserve=reserve, fail=fail,
                              publish=publish, pending=pending, activate=activate, abort=abort)


def _publish_next_manual_candidate(state):
    slot, candidate = state.queue.get_nowait()
    try:
        pool_v2._validate_and_publish(state, slot, candidate.endpoint,
                                    acquired_at=candidate.acquired_at, expires_at=candidate.expires_at)
    finally:
        state.queue.task_done()


def test_manual_v2_skips_wrong_country_candidates_in_original_url_order():
    """错误国家不占住单槽位，后续完整 URL 依次检测并发布正确国家。"""
    urls = ["http://user:pass@192.0.2.10:8080", "socks5h://user:pass@192.0.2.11:8080"]
    with _manual_v2(urls) as run, patch(
        "core.proxy.provider._validate_proxy_with_retries",
        side_effect=[("198.51.100.10", "VN"), ("198.51.100.11", "JP")],
    ) as validate:
        for _ in range(2):
            assert pool_v2._produce_once(run.state, run.policy) is True
            _publish_next_manual_candidate(run.state)
        assert [call.args[0] for call in validate.call_args_list] == urls
        run.abort.assert_called_once()
        assert run.fail.call_args.args[1] == "proxy_exit_region_mismatch"
        run.activate.assert_called_once()
        run.publish.assert_called_once()
        lease = run.publish.call_args.args[1]
        assert lease.region == "JP"
        assert lease.proxy_url == urls[1]
        assert all(call.kwargs["profile_scope"] is True for call in run.reserve.call_args_list)
        assert all(call.kwargs["max_size"] == 1 for call in run.reserve.call_args_list)


def test_manual_v2_continues_after_ordinary_candidate_error():
    """普通候选异常清理后，下一轮继续检测剩余候选。"""
    urls = ["http://192.0.2.44:8080", "http://192.0.2.45:8080"]
    with _manual_v2(urls) as run, patch(
        "core.proxy.provider._validate_proxy_with_retries",
        side_effect=[RuntimeError("检测失败"), ("198.51.100.45", "JP")],
    ) as validate:
        for _ in range(2):
            assert pool_v2._produce_once(run.state, run.policy) is True
            _publish_next_manual_candidate(run.state)
        assert [call.args[0] for call in validate.call_args_list] == urls
        run.abort.assert_called_once()
        assert run.fail.call_args.args[1] == "RuntimeError"
        run.activate.assert_called_once()
        assert run.publish.call_args.args[1].proxy_url == urls[1]


def test_manual_v2_without_region_validates_one_candidate_with_bounded_timeout():
    """无目标国家时每轮检测一条，普通异常不提前消耗下一条候选。"""
    urls = ["http://192.0.2.46:8080", "http://192.0.2.47:8080"]
    with _manual_v2(urls, country="") as run, patch.object(cfg, "PROXY_1024_API_TIMEOUT", 12), patch(
        "core.proxy.provider._validate_proxy_with_retries", side_effect=ValueError("候选检测失败"),
    ) as validate:
        assert pool_v2._produce_once(run.state, run.policy) is True
        _publish_next_manual_candidate(run.state)
        validate.assert_called_once()
        assert validate.call_args.args[1] == 12
        assert validate.call_args.kwargs["attempts"] == 1
        assert [candidate.endpoint for candidate in run.state.pending] == [urls[1]]
        run.abort.assert_called_once()
        run.publish.assert_not_called()


def test_manual_v2_gives_each_candidate_a_bounded_api_timeout():
    """v2 使用逐候选 API 预算，独立领取预算由统一领取入口约束。"""
    urls = ["http://192.0.2.40:8080", "http://192.0.2.41:8080"]
    with _manual_v2(urls) as run, patch.multiple(
        cfg, PROXY_1024_API_TIMEOUT=10, PROXY_1024_ACQUIRE_TIMEOUT=1,
    ), patch.object(pool_v2.time, "monotonic", return_value=100), patch(
        "core.proxy.provider._validate_proxy_with_retries",
        side_effect=[("198.51.100.40", "VN"), ("198.51.100.41", "JP")],
    ) as validate:
        for _ in range(2):
            assert pool_v2._produce_once(run.state, run.policy) is True
            _publish_next_manual_candidate(run.state)
        assert [call.args[0] for call in validate.call_args_list] == urls
        assert [call.args[1] for call in validate.call_args_list] == [10, 10]
        assert all(call.kwargs["deadline"] == 110 for call in validate.call_args_list)
        assert all(call.kwargs["attempts"] == 1 for call in validate.call_args_list)
        run.abort.assert_called_once()
        run.publish.assert_called_once()


def test_manual_v2_does_not_start_validation_or_supply_after_pool_stop():
    """停止后既不开始新供给，也不检测已排队但尚未开始的候选。"""
    with _manual_v2(["http://192.0.2.42:8080"]) as run, patch(
        "core.proxy.provider._validate_proxy_with_retries",
    ) as validate:
        assert pool_v2._produce_once(run.state, run.policy) is True
        run.stop.set()
        assert pool_v2._produce_once(run.state, run.policy) is False
        _publish_next_manual_candidate(run.state)
        assert run.reserve.call_count == 1
        run.pending.assert_not_called()
        validate.assert_not_called()
        run.publish.assert_not_called()
        assert run.fail.call_args.args[1] == "supply_cancelled"


def test_manual_v2_aborts_before_propagating_keyboard_interrupt():
    """不可吞掉 KeyboardInterrupt，抛出前先清理锚点和持久槽位。"""
    cleanup = []
    with _manual_v2(["http://192.0.2.43:8080"]) as run, patch(
        "core.proxy.provider._validate_proxy_with_retries", side_effect=KeyboardInterrupt,
    ):
        run.abort.side_effect = lambda *_args: cleanup.append("abort")
        run.fail.side_effect = lambda *_args: cleanup.append("fail_slot")
        assert pool_v2._produce_once(run.state, run.policy) is True
        with pytest.raises(KeyboardInterrupt):
            _publish_next_manual_candidate(run.state)
        assert cleanup == ["abort", "fail_slot"]
        run.pending.assert_called_once()
        run.publish.assert_not_called()


class StaticCountryProxyPoolPostgresTests(PostgresTestCase):
    def test_mixed_static_pool_publishes_and_claims_matching_country_profiles(self):
        """同源完整 URL 库存按实际国家领取，并遵守已占用槽位容量。"""
        urls = ["http://user:pass@192.0.2.20:8080", "socks5h://user:pass@192.0.2.21:8080"]
        expected = {urls[0]: ("198.51.100.20", "JP"), urls[1]: ("198.51.100.21", "VN")}
        options = {"urls": urls}
        with patch.object(proxy_pool, "_profiles", {}), \
             patch.object(pool_v2, "_STOP", threading.Event()), \
             patch.object(proxy_pool, "_stop", threading.Event()), \
             patch.multiple(cfg, PROXY_POOL_SOURCE="manual", PROXY_POOL=urls,
                            PROXY_POOL_DEFAULT_COUNTRY="JP", PROXY_POOL_COUNTRIES=["JP", "VN"],
                            PROXY_POOL_MIN_READY=0, PROXY_POOL_MAX_SIZE=2), \
             patch.object(pool_v2, "_preflight_ok", return_value=(True, "ok")), \
             patch("core.proxy.supply.request_candidate_endpoints", side_effect=AssertionError("手动池不应请求供应商")), \
             patch("core.proxy.provider._validate_proxy_with_retries",
                   side_effect=lambda url, _timeout, **_kwargs: expected[url]) as validate:
            base = proxy_pool._profile("proxy_pool", options)
            base.waiting = 2
            state = pool_v2.ProducerState(base.key, "proxy_pool", options, "")
            jp_key = proxy_pool._profile("proxy_pool", {"urls": urls, "region": "JP"}).key
            vn_key = proxy_pool._profile("proxy_pool", {"urls": urls, "region": "VN"}).key
            self.assertTrue(pool_v2._produce_once(state, pool_v2._policy()))
            self.assertEqual({"fetching": 2}, proxy_pool.store.counts())
            for _ in range(2):
                _publish_next_manual_candidate(state)
            self.assertEqual({"ready": 2}, proxy_pool.store.counts())
            with patch.object(proxy_pool, "start"):
                jp = proxy_pool.acquire(provider="proxy_pool", static_urls=urls, region="JP",
                                        purpose="plan-check", allow_reuse=True, timeout=5)
                vn = proxy_pool.acquire(provider="proxy_pool", static_urls=urls, region="VN",
                                        purpose="plan-check", allow_reuse=True, timeout=5)
            self.assertFalse(pool_v2._produce_once(state, pool_v2._policy()))
            self.assertEqual({"shared": 2}, proxy_pool.store.counts())
            self.assertEqual(urls, [call.args[0] for call in validate.call_args_list])
            self.assertNotEqual(jp_key, vn_key)
            self.assertEqual("JP", jp.region)
            self.assertEqual("VN", vn.region)
            self.assertEqual(urls[0], jp.proxy_url)
            self.assertEqual(urls[1], vn.proxy_url)
            for child in (jp, vn):
                anchor = record_store.get_row_by(proxy_pool.store.LEASES, "lease_id", child.metadata["pool_anchor_id"])
                self.assertEqual(child.proxy_url, anchor["proxy_url"])
                self.assertEqual(child.region, anchor["region"])
                proxy_pool.release(child, reason="test-completed")
            self.assertEqual({"ready": 2}, proxy_pool.store.counts())
