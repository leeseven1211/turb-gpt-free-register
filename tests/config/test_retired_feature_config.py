"""退役模块不再参与配置加载，保留业务继续使用原配置契约。"""

import importlib.util
from pathlib import Path

import pytest

import config
from config import runtime, schema
from config.concurrency import POLICY_KEYS
from config.registration_drivers import normalize_registration_driver
from webui import config_editor


RETIRED_PREFIXES = (
    "EXTRACT_LINK_", "ACCOUNT_INSPECTION_", "BROWSER_USE_", "SKYVERN_", "CLOAK_",
)


def test_retired_features_are_absent_from_all_configuration_registries():
    sources = (
        schema.DEFAULTS, schema.CONFIG_SCHEMA.keys(), schema.LEGACY_ENV_OVERRIDE_TYPES,
        runtime.BOOTSTRAP_KEYS, POLICY_KEYS, config_editor.RESTART_REQUIRED_KEYS,
        (field["key"] for field in config_editor.get_config()),
    )
    for keys in sources:
        assert not {key for key in keys if key.startswith(RETIRED_PREFIXES)}
    assert "config.extract_link" not in config._RELOADABLE_SUBMODULES


@pytest.mark.parametrize("key", (
    "EXTRACT_LINK_CDK", "ACCOUNT_INSPECTION_WORKERS", "BROWSER_USE_API_KEY",
    "SKYVERN_API_KEY", "CLOAK_USER_DATA_DIR",
))
def test_retired_configuration_cannot_be_saved_or_published(key):
    with pytest.raises(schema.ConfigValidationError):
        schema.validate_config_updates({key: "retired-fixture"})
    snapshot = schema.build_non_sensitive_snapshot({key: "retired-fixture"}, strict=True)
    assert key not in snapshot.values


@pytest.mark.parametrize("module", ("extract_link", "browser_use", "skyvern", "cloakbrowser"))
def test_retired_configuration_modules_are_deleted(module):
    assert importlib.util.find_spec(f"config.{module}") is None


def test_automation_and_registration_history_mapping_remain_available():
    for prefix in ("C2A_MONITOR_", "SUB2API_MONITOR_"):
        keys = {key for key in schema.CONFIG_SCHEMA.keys() if key.startswith(prefix)}
        assert keys
        assert {key: schema.schema_default(key) for key in keys} == schema.validate_config_updates(
            {key: schema.schema_default(key) for key in keys}
        )
    assert normalize_registration_driver("protocol") == "protocol_oss_2"
    assert normalize_registration_driver("protocol_oss") == "protocol_oss_2"
    assert normalize_registration_driver("roxy_oss") == "roxy"


def test_environment_example_no_longer_advertises_retired_configuration():
    path = Path(__file__).resolve().parents[2] / ".env.example"
    text = path.read_text(encoding="utf-8")
    assert not any(prefix in text for prefix in RETIRED_PREFIXES)
