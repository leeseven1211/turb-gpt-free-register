"""配置字段登记、默认值、兼容解析和校验契约。"""
import importlib
import os
import unittest
from collections.abc import Mapping
from pathlib import Path
from unittest.mock import patch

import pytest

import config
from config import env_loader
from config import schema as config_schema
from config.schema import (
    CONFIG_SCHEMA,
    ConfigValidationError,
    build_non_sensitive_snapshot,
    effective_config_metadata,
    validate_config_updates,
    validate_value,
)
from webui import config_editor


class ConfigSchemaTests(unittest.TestCase):
    def test_protocol_oss_2_is_an_editable_registration_choice(self):
        self.assertEqual(validate_config_updates({"REGISTRATION_DRIVER": "protocol_oss_2"}), {
            "REGISTRATION_DRIVER": "protocol_oss_2",
        })
        field = CONFIG_SCHEMA["REGISTRATION_DRIVER"]
        self.assertEqual({item.value: item.label for item in field.options}["protocol_oss_2"], "开源protocol-2")

    def test_retired_registration_choices_are_rejected(self):
        for driver in ("protocol", "protocol_oss", "roxy_oss"):
            with self.subTest(driver=driver), self.assertRaises(ValueError):
                validate_config_updates({"REGISTRATION_DRIVER": driver})

    def test_schema_owns_unique_fields_and_editor_consumes_it(self):
        fields = CONFIG_SCHEMA.fields
        self.assertEqual(len(fields), len({field.key for field in fields}))
        self.assertTrue(fields)
        canonical = config_schema._legacy_fields()
        self.assertEqual(len(canonical), len({field["key"] for field in canonical}))
        self.assertEqual(
            {field.key for field in CONFIG_SCHEMA.editable_fields},
            {field["key"] for field in config_editor.EDITABLE_FIELDS},
        )
        editor_keys = [field["key"] for field in config_editor.EDITABLE_FIELDS]
        self.assertEqual(len(editor_keys), len(set(editor_keys)))
        runtime_keys = [field["key"] for field in effective_config_metadata()]
        self.assertEqual(editor_keys, runtime_keys)
        schema_source = Path(config_schema.__file__).read_text(encoding="utf-8")
        self.assertNotIn("from webui", schema_source)

        for field in fields:
            with self.subTest(key=field.key):
                self.assertTrue(field.type)
                self.assertIsNotNone(field.file)
                self.assertTrue(field.module)
                self.assertIsInstance(field.default, (str, int, float, bool, list))
                self.assertIsInstance(field.options, tuple)
                self.assertIsInstance(field.range, dict)
                self.assertIsInstance(field.secret, bool)
                self.assertIsInstance(field.aliases, Mapping)
                self.assertIn(field.hot_edit, {"safe", "restart"})
                metadata = field.metadata()
                self.assertIn("default", metadata)
                self.assertEqual(field.module, metadata["module"])
                self.assertIn("type", metadata)
                self.assertIn("secret", metadata)
                self.assertIn("hot_edit", metadata)

    def test_codex_refresh_settings_have_one_complete_scheduled_group(self):
        """定时刷新参数集中维护，开关与调度预算不会散落到其他页面。"""
        refresh_keys = {
            "CODEX_TOKEN_AUTO_REFRESH_ENABLED", "CODEX_TOKEN_REFRESH_BEFORE_HOURS",
            "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS", "CODEX_TOKEN_REFRESH_INITIAL_DELAY_SECONDS",
            "CODEX_TOKEN_REFRESH_MAX_PER_CYCLE", "CODEX_TOKEN_AUTO_SYNC_SUB2API",
        }
        metadata = CONFIG_SCHEMA.editor_metadata()
        for key in refresh_keys:
            entries = [field for field in metadata if field["key"] == key]
            self.assertEqual(len(entries), 1, key)
            self.assertEqual(entries[0]["group"], "定时任务", key)

    def test_retired_email_creation_settings_are_ignored_by_runtime(self):
        from config import email

        removed = {
            "CLOUDFLARE_PATH_DOMAINS", "CLOUDFLARE_PATH_TOKEN", "CLOUDFLARE_PATH_ACCOUNTS",
            "CLOUDFLARE_DEFAULT_DOMAINS", "CLOUDFLARE_NAME_LENGTH",
            "CLOUDMAIL_ADMIN_EMAIL", "CLOUDMAIL_PASSWORD", "CLOUDMAIL_TOKEN_PATH",
            "CLOUDMAIL_DOMAINS", "CLOUDMAIL_AUTO_ADD_USER", "CLOUDMAIL_RANDOM_LOCAL_LENGTH",
            "MAILCODE_PRODUCT_ID", "MAILCODE_CHANNEL_WAIT_SECONDS", "MAIL_NEST_PROJECT_CODE",
            "XIGUA_PROJECT_SLUG", "XIGUA_OFFER_ID",
        }
        for key in removed:
            with self.subTest(key=key):
                self.assertNotIn(key, CONFIG_SCHEMA)
                self.assertNotIn(key, config_schema.DEFAULTS)
                self.assertNotIn(key, config.__all__)
                self.assertFalse(hasattr(email, key))
                self.assertFalse(hasattr(config, key))
        with self.assertRaises(ConfigValidationError):
            validate_config_updates({"CLOUDFLARE_PATH_ACCOUNTS": "/unused"})
        persisted = dict.fromkeys(removed, "legacy-value")
        persisted["CLOUDFLARE_PATH_MESSAGES"] = "/legacy/inbox"
        snapshot = build_non_sensitive_snapshot(persisted, strict=True)
        self.assertTrue(removed.isdisjoint(snapshot.values))
        self.assertEqual("/legacy/inbox", snapshot["CLOUDFLARE_PATH_MESSAGES"])

    def test_schema_defaults_match_loaded_module_defaults(self):
        for field in CONFIG_SCHEMA.fields:
            module = __import__(field.module, fromlist=[field.key])
            with self.subTest(key=field.key):
                self.assertTrue(
                    hasattr(module, field.key),
                    f"schema field {field.key} missing from {field.module}",
                )
                self.assertEqual(field.default, getattr(module, field.key))

    def test_every_editable_module_is_in_reload_boundary(self):
        reloadable = set(config._RELOADABLE_SUBMODULES)
        owners = {field.module for field in CONFIG_SCHEMA.editable_fields if field.module}
        self.assertEqual(set(), owners - reloadable)

    def test_global_concurrency_accepts_positive_integers_without_fixed_upper_bound(self):
        key = "GLOBAL_TASK_WORKERS"
        for workers in (1, 50, 51, 100, 1000, 1000000):
            with self.subTest(workers=workers):
                self.assertEqual({key: workers}, validate_config_updates({key: workers}))
        for invalid in (0, -1, True, None, 1.5, "1.5", "abc"):
            with self.subTest(invalid=invalid), self.assertRaises(ConfigValidationError):
                validate_config_updates({key: invalid})
        metadata = CONFIG_SCHEMA[key].metadata()
        self.assertEqual({"min": 1}, metadata["range"])
        self.assertNotIn("max", metadata)
        self.assertEqual(3, metadata["default"])

    def test_invalid_range_option_unknown_and_cross_field_updates_are_rejected(self):
        with self.assertRaises(ConfigValidationError):
            validate_value("GLOBAL_TASK_WORKERS", 0)
        with self.assertRaises(ConfigValidationError):
            validate_value("REGISTRATION_PROXY_MODE", "not-a-route")
        with self.assertRaises(ConfigValidationError):
            validate_value("ACCOUNT_AT_REFRESH_DRIVER", "unknown")
        self.assertEqual("protocol", validate_value("ACCOUNT_AT_REFRESH_DRIVER", "protocol"))
        with self.assertRaises(ConfigValidationError):
            validate_config_updates({"NOT_IN_SCHEMA": "x"})
        with self.assertRaises(ConfigValidationError):
            validate_config_updates({"ACCOUNT_LIVE_CHECK_DRIVER": "browser_roxy"})
        self.assertEqual(
            {
                "ACCOUNT_LIVE_CHECK_DRIVER": "browser_roxy",
                "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED": True,
            },
            validate_config_updates({
                "ACCOUNT_LIVE_CHECK_DRIVER": "browser_roxy",
                "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED": True,
            }),
        )

    def test_vietnam_locale_profile_is_available_to_the_config_ui(self):
        field = CONFIG_SCHEMA["BROWSER_LOCALE_PROFILE"]

        self.assertIn(
            ("vn", "越南"),
            tuple((option.value, option.label) for option in field.options),
        )
        self.assertEqual("vn", validate_value("BROWSER_LOCALE_PROFILE", "vn"))

    def test_every_schema_default_is_legal_for_its_declared_type_and_options(self):
        for field in CONFIG_SCHEMA.fields:
            with self.subTest(key=field.key):
                self.assertEqual(field.default, validate_value(field.key, field.default))

    def test_retired_refresh_version_settings_are_not_runtime_configuration(self):
        from config import account, openai_protocol

        retired = {
            "OPENAI_PROTOCOL_VERSION": "v2",
            "ACCOUNT_TOKEN_REFRESH_DRIVER": "protocol_v2",
            "ACCOUNT_AUTH_V2_ENABLED": "True",
        }
        for key, value in retired.items():
            with self.subTest(key=key):
                self.assertNotIn(key, CONFIG_SCHEMA)
                self.assertNotIn(key, config_schema.DEFAULTS)
                self.assertNotIn(key, config_schema.LEGACY_ENV_OVERRIDE_TYPES)
                self.assertNotIn(key, config.__all__)
                self.assertFalse(hasattr(config, key))
                self.assertFalse(hasattr(account, key))
                self.assertFalse(hasattr(openai_protocol, key))
                with self.assertRaises(ConfigValidationError):
                    validate_config_updates({key: value})
        snapshot = build_non_sensitive_snapshot({
            **retired, "ACCOUNT_AT_REFRESH_DRIVER": "protocol",
        }, strict=True)
        self.assertTrue(retired.keys().isdisjoint(snapshot.values))
        self.assertEqual("protocol", snapshot["ACCOUNT_AT_REFRESH_DRIVER"])

    def test_real_protocol_module_accepts_only_schema_legal_override(self):
        from config import openai_protocol

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {"OPENAI_CF_PREFLIGHT_ENABLED": "True"}, clear=False):
                reloaded = importlib.reload(openai_protocol)
                self.assertIs(True, reloaded.OPENAI_CF_PREFLIGHT_ENABLED)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(openai_protocol)

    def test_env_example_only_contains_bootstrap_editable_fields(self):
        example = Path(".env.example").read_text(encoding="utf-8")
        generated = config_schema.render_env_example_section()
        for field in CONFIG_SCHEMA.editable_fields:
            with self.subTest(key=field.key):
                if field.storage == "env":
                    self.assertRegex(example, rf"(?m)^{field.key}=")
                    self.assertRegex(generated, rf"(?m)^{field.key}=")
                else:
                    self.assertNotRegex(example, rf"(?m)^{field.key}=")
                    self.assertNotRegex(generated, rf"(?m)^{field.key}=")



def test_legacy_registration_defaults_resolve_without_becoming_editable_choices():
    for previous, current in (("protocol", "protocol_oss_2"), ("protocol_oss", "protocol_oss_2"), ("roxy_oss", "roxy")):
        resolution = config_schema.resolve_field(CONFIG_SCHEMA["REGISTRATION_DRIVER"], {"REGISTRATION_DRIVER": previous}, strict=True)
        assert resolution.value == current
        assert resolution.invalid is False
        assert resolution.source == "env"

def test_registration_password_policy_keeps_legacy_otp_readable_without_an_otp_choice():
    field = CONFIG_SCHEMA["REGISTRATION_AUTH_MODE"]
    assert [item.value for item in field.options] == ["password"]
    assert config_schema.resolve_field(field, {"REGISTRATION_AUTH_MODE": "otp"}, strict=True).value == "password"
    with pytest.raises(ConfigValidationError):
        validate_config_updates({"REGISTRATION_AUTH_MODE": "otp"})
