"""代理池国家目录、冷启动及每国独立容量。"""
import importlib
import os
from pathlib import Path
import tempfile
import threading
from unittest.mock import patch

import pytest

import config
from config import account as account_cfg, env_loader, proxy as cfg, schema
from config.countries import ISO_3166_ALPHA2
from core.proxy import pool as proxy_pool, pool_v2
from core.storage.proxy import pool as store
from tests.proxy.pool_fixtures import publish_anchor
from tests.support_pg import PostgresTestCase


from tests.storage_support import proxy_record_facts

def test_country_pickers_use_the_same_catalog_as_configuration_validation():
    """国家选择目录与后端校验保持一致，且不改变其他字段的元数据。"""
    field = schema.CONFIG_SCHEMA["PROXY_POOL_COUNTRIES"]
    metadata = field.metadata()
    countries = metadata["country_codes"]
    assert countries == sorted(ISO_3166_ALPHA2)
    assert schema.validate_value("PROXY_POOL_COUNTRIES", countries) == countries
    for key in ("PROXY_POOL_COUNTRIES", "PLAN_CHECK_COUNTRIES"):
        for value in ("NA", "na", ["NA"], '["NA"]'):
            assert schema.validate_value(key, value) == ["NA"]
    assert "options" not in metadata
    assert "Rand" not in countries
    plan_field = schema.CONFIG_SCHEMA["PLAN_CHECK_COUNTRIES"]
    plan_metadata = plan_field.metadata()
    assert plan_metadata["country_codes"] == countries
    assert schema.validate_value("PLAN_CHECK_COUNTRIES", countries) == countries
    assert "options" not in plan_metadata
    assert "country_codes" not in schema.CONFIG_SCHEMA["PROXY_POOL"].metadata()
    countries.clear()
    assert field.metadata()["country_codes"] == sorted(ISO_3166_ALPHA2)
    assert plan_metadata["country_codes"] == sorted(ISO_3166_ALPHA2)
    plan_metadata["country_codes"].clear()
    assert plan_field.metadata()["country_codes"] == sorted(ISO_3166_ALPHA2)


def test_pool_countries_validate_and_reload_without_changing_plan_countries():
    """国家规范化及热加载不能误改查套餐目标。"""
    with tempfile.TemporaryDirectory() as directory:
        env_path = Path(directory) / ".env"
        env_path.write_text("")
        with patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1"}, clear=True), \
             patch.object(env_loader, "_ENV_PATH", env_path), \
             patch.object(schema, "_PUBLISHED_SNAPSHOT", None):
            try:
                config.reload_all()
                env_path.write_text("PROXY_POOL_COUNTRIES=de,jp DE\nPLAN_CHECK_COUNTRIES=VN,IN\n")
                with patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "0"}):
                    config.reload_all()
                snapshot = schema.get_config_snapshot().as_dict()
                assert snapshot["PROXY_POOL_COUNTRIES"] == ["DE", "JP"]
                assert cfg.PROXY_POOL_COUNTRIES == ["DE", "JP"]
                assert snapshot["PLAN_CHECK_COUNTRIES"] == ["VN", "IN"]
                assert schema.validate_value("PROXY_POOL_COUNTRIES", "") == []
                for invalid in ("ZZ", "Rand", "JP USA"):
                    with pytest.raises(schema.ConfigValidationError):
                        schema.validate_value("PROXY_POOL_COUNTRIES", invalid)
            finally:
                importlib.reload(cfg)
                config.reload_all()


def test_configured_states_union_extra_registration_and_plan_countries():
    with patch.object(proxy_pool, "_profiles", {}), patch.object(pool_v2, "_STATES", {}), \
         patch.object(pool_v2, "_STOP", threading.Event()), \
         patch.multiple(cfg, PROXY_POOL_COUNTRIES=["DE", "JP"], PLAN_CHECK_COUNTRIES=["JP", "VN"],
                        PROXY_POOL_SOURCE="1024proxy", PROXY_POOL_DEFAULT_COUNTRY="US",
                        PROXY_1024_API_URL="https://proxy.example.test/api"), \
         patch.object(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "provider:1024proxy"), \
         patch("core.proxy.supply.request_candidate_endpoints") as request:
        states = pool_v2._configured_states()
        assert {(state.provider, state.country) for state in states} == {
            ("1024proxy", country) for country in ("US", "DE", "JP", "VN")
        }
        assert len(states) == 4
        for state in states:
            assert not pool_v2._produce_once(state, pool_v2._policy())
        request.assert_not_called()


def test_static_states_follow_the_unified_source_and_plan_countries():
    urls = ["http://static.example.test:1234"]
    with patch.object(proxy_pool, "_profiles", {}), patch.object(pool_v2, "_STATES", {}), \
         patch.multiple(cfg, PROXY_POOL_COUNTRIES=["US"], PLAN_CHECK_COUNTRIES=["JP", "VN"],
                        PROXY_POOL_DEFAULT_COUNTRY="", PROXY_POOL_SOURCE="manual", PROXY_POOL=urls,
                        REGISTRATION_PROXY_MODE="none"), \
         patch.object(account_cfg, "ACCOUNT_PLAN_CHECK_PROXY_MODE", "pool"):
        states = pool_v2._configured_states()

    assert {(state.provider, state.country) for state in states} == {
        ("proxy_pool", country) for country in ("", "US", "JP", "VN")
    }
    assert len(states) == 4
    assert all(state.options["urls"] == urls for state in states)


class ProxyCountrySupplyTests(PostgresTestCase):
    def test_new_supply_is_published_with_old_ready_inventory_in_another_country(self):
        with patch.object(proxy_pool, "_profiles", {}), patch.object(pool_v2, "_STATES", {}), \
             patch.object(pool_v2, "_STOP", threading.Event()), \
             patch.multiple(cfg, PROXY_POOL_COUNTRIES=["VN"], PLAN_CHECK_COUNTRIES=[],
                            PROXY_POOL_SOURCE="1024proxy", PROXY_POOL_DEFAULT_COUNTRY="JP",
                            PROXY_1024_API_URL="https://proxy.example.test/api",
                            PROXY_1024_PROTOCOL="http", PROXY_1024_SESSION_MINUTES=30,
                            PROXY_POOL_MIN_READY=1, PROXY_POOL_MAX_SIZE=2,
                            PROXY_POOL_PREFLIGHT_MODE="off"), \
             patch("core.proxy.supply.request_candidate_endpoints", return_value=["192.0.2.2:8080"]) as request, \
             patch("core.proxy.provider._validate_proxy_with_retries", return_value=("198.51.100.2", "VN")) as validate:
            states = {state.country: state for state in pool_v2._configured_states()}
            existing, _ = publish_anchor(states["JP"].key, 1, region="JP")
            old_check = store._stamp(-600)
            proxy_record_facts.update_proxy_pool_resources(existing["id"], {"checked_at": old_check})
            state = states["VN"]
            proxy_pool._profiles[state.key].waiting = 1
            self.assertTrue(pool_v2._produce_once(state, pool_v2._policy()))
            slot, pending = state.queue.get_nowait()
            pool_v2._validate_and_publish(state, slot, pending.endpoint,
                                          acquired_at=pending.acquired_at, expires_at=pending.expires_at)
            state.queue.task_done()

        request.assert_called_once()
        self.assertEqual(request.call_args.args[0]["region"], "VN")
        validate.assert_called_once()
        self.assertEqual(validate.call_args.args[0], "http://192.0.2.2:8080")
        self.assertEqual(store.counts(), {"ready": 2, "failed": 1})
        failed = proxy_record_facts.list_proxy_pool_resources_failed()
        self.assertEqual(failed[0]["last_error_code"], "supply_unqueued")
        self.assertEqual(proxy_record_facts.snapshot_proxy_pool_resources(existing["id"])["checked_at"], old_check)


def test_snapshot_applies_capacity_per_country_and_masks_supplier_api():
    with patch.multiple(cfg, PROXY_POOL_COUNTRIES=["VN"], PLAN_CHECK_COUNTRIES=[],
                        PROXY_POOL_SOURCE="1024proxy", PROXY_POOL_DEFAULT_COUNTRY="JP",
                        PROXY_1024_API_URL="https://private.example.test/api",
                        PROXY_POOL_MIN_READY=3, PROXY_POOL_MAX_SIZE=4), \
         patch.object(proxy_pool, "_profiles", {}), patch.object(pool_v2, "_STATES", {}), \
         patch.object(pool_v2, "running", return_value=False), \
         patch.object(store, "counts", return_value={}), patch.object(store, "public_items", return_value=[]):
        pool_v2._configured_states()
        snapshot = proxy_pool.snapshot()

    assert snapshot["min_ready_total"] == 6
    assert snapshot["capacity_warning"] is None
    assert [(item["region"], item["target_ready"]) for item in snapshot["country_pools"]] == [("JP", 3), ("VN", 3)]
    assert "private.example" not in str(snapshot)
