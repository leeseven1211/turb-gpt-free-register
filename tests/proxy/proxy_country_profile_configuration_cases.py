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
from tests.storage_support import proxy_record_facts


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
