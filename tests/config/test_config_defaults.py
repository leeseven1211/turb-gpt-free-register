# -*- coding: utf-8 -*-
import os
import importlib
import unittest
from unittest.mock import patch

from config import codex as codex_config
from config import register as register_config
from config import twofa as twofa_config
from config import account as account_config
from config import openai_protocol as openai_protocol_config
from config import operations as operations_config
from config import proxy as proxy_config
from config import schema as config_schema
from config import env_loader
from config import extract_link as extract_link_config
from core.accounts import export as account_export
from webui import config_editor
from core import roxy_registration


class ConfigDefaultFallbackTests(unittest.TestCase):
    def test_plan_auto_refresh_at_is_enabled_and_webui_editable(self):
        key = "PLAN_CHECK_AUTO_REFRESH_AT_ENABLED"
        field = next(item for item in config_editor.EDITABLE_FIELDS if item["key"] == key)
        self.assertTrue(proxy_config.PLAN_CHECK_AUTO_REFRESH_AT_ENABLED)
        self.assertTrue(field["default"])
        self.assertEqual("bool", field["type"])
        self.assertEqual("database", field["storage"])
        self.assertFalse(field["restart"])
        self.assertEqual("AT 失效时自动刷新", field["label"])
        self.assertEqual({key: False}, config_schema.validate_config_updates({key: False}))
        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {key: "false"}, clear=False):
                self.assertFalse(importlib.reload(proxy_config).PLAN_CHECK_AUTO_REFRESH_AT_ENABLED)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(proxy_config)

    def test_codex_oauth_sub2api_automation_is_optional_and_webui_editable(self):
        key = "CODEX_OAUTH_AUTO_UPLOAD_SUB2API"
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertTrue(key in fields, f"缺少配置字段：{key}")
        field = fields[key]
        self.assertFalse(field["default"])
        self.assertEqual("bool", field["type"])
        self.assertEqual("Codex", field["group"])
        self.assertEqual("database", field["storage"])
        self.assertFalse(field["restart"])
        self.assertEqual("授权后自动上传并启用 sub2api", field["label"])
        self.assertEqual({key: True}, config_schema.validate_config_updates({key: True}))
        try:
            with patch.dict(os.environ, {key: "True"}, clear=False):
                self.assertTrue(importlib.reload(codex_config).CODEX_OAUTH_AUTO_UPLOAD_SUB2API)
        finally:
            importlib.reload(codex_config)

    def test_task_center_retention_strategy_is_webui_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}

        self.assertEqual(7, fields["TASK_CENTER_RETENTION_DAYS"]["default"])
        self.assertEqual("任务中心", fields["TASK_CENTER_RETENTION_DAYS"]["group"])
        self.assertEqual(30, fields["TASK_CENTER_ARCHIVE_RETENTION_DAYS"]["default"])
        self.assertEqual("任务中心", fields["TASK_CENTER_ARCHIVE_RETENTION_DAYS"]["group"])

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "TASK_CENTER_RETENTION_DAYS": "14",
                "TASK_CENTER_ARCHIVE_RETENTION_DAYS": "60",
            }, clear=False):
                reloaded = importlib.reload(operations_config)
                self.assertEqual(14, reloaded.TASK_CENTER_RETENTION_DAYS)
                self.assertEqual(60, reloaded.TASK_CENTER_ARCHIVE_RETENTION_DAYS)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(operations_config)

    def test_outlook_pool_has_no_file_configuration(self):
        import config.email as email_config
        import config as config_package

        self.assertFalse(hasattr(email_config, "OUTLOOK_ACCOUNTS_FILE"))
        self.assertFalse(hasattr(config_package, "OUTLOOK_ACCOUNTS_FILE"))

    def test_extract_link_uses_documented_service_by_default(self):
        self.assertEqual(
            extract_link_config.EXTRACT_LINK_API_BASE,
            "https://ple.bzb.qzz.io",
        )

    def test_extract_workbench_defaults_keep_legacy_and_disable_payment(self):
        self.assertTrue(extract_link_config.EXTRACT_LINK_ENABLED)
        self.assertEqual("legacy", extract_link_config.EXTRACT_LINK_DEFAULT_PROVIDER)
        self.assertEqual("extract_only", extract_link_config.EXTRACT_LINK_DEFAULT_MODE)
        self.assertTrue(extract_link_config.EXTRACT_LINK_LEGACY_ENABLED)
        self.assertEqual(1, extract_link_config.EXTRACT_LINK_LEGACY_CONCURRENCY)
        self.assertFalse(extract_link_config.EXTRACT_LINK_AUTO_PAYMENT_ENABLED)
        self.assertFalse(extract_link_config.EXTRACT_LINK_LEGACY_AUTO_PAYMENT_ENABLED)
        self.assertFalse(extract_link_config.EXTRACT_LINK_LUMEN_FLOW_ENABLED)
        self.assertFalse(extract_link_config.EXTRACT_LINK_HUANGUANG_ENABLED)
        self.assertFalse(extract_link_config.EXTRACT_LINK_HUANGUANG_SCAN_FALLBACK_ENABLED)
        self.assertEqual("", extract_link_config.EXTRACT_LINK_HUANGUANG_XXSYUN_API_KEY)

    def test_extract_preflight_settings_are_enabled_by_default_and_env_editable(self):
        keys = ("EXTRACT_LINK_PREFLIGHT_ENABLED", "EXTRACT_LINK_PREFLIGHT_REFRESH_AT_ENABLED")
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        for key in keys:
            with self.subTest(key=key):
                self.assertTrue(getattr(extract_link_config, key))
                self.assertTrue(fields[key]["default"])
                self.assertEqual("bool", fields[key]["type"])
                self.assertEqual("提链", fields[key]["group"])

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {key: "false" for key in keys}, clear=False):
                reloaded = importlib.reload(extract_link_config)
                for key in keys:
                    self.assertFalse(getattr(reloaded, key))
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(extract_link_config)

    def test_blank_env_value_uses_default_for_all_supported_types(self):
        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "BOOL_KEY": "",
                "INT_KEY": "",
                "FLOAT_KEY": "",
                "STR_KEY": "",
                "LIST_KEY": "",
            }, clear=True):
                self.assertTrue(env_loader.env_bool("BOOL_KEY", True))
                self.assertEqual(env_loader.env_int("INT_KEY", 90), 90)
                self.assertEqual(env_loader.env_float("FLOAT_KEY", 1.5), 1.5)
                self.assertEqual(env_loader.env_str("STR_KEY", "default"), "default")
                self.assertEqual(env_loader.env_list("LIST_KEY", ["a"]), ["a"])
        finally:
            env_loader._LOADED = old_loaded

    def test_proxy_pool_blank_env_value_means_empty_list(self):
        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        namespace = {"PROXY_POOL": ["socks5://127.0.0.1:7897"]}
        try:
            with patch.dict(os.environ, {"PROXY_POOL": ""}, clear=True):
                env_loader.apply_env_overrides(namespace, {"PROXY_POOL": "list_str_multiline"})
        finally:
            env_loader._LOADED = old_loaded

        self.assertEqual(namespace["PROXY_POOL"], [])

    def test_independent_proxy_pool_policy_defaults_and_bounds(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertEqual(2, fields["PROXY_POOL_MIN_READY"]["default"])
        self.assertEqual(20, fields["PROXY_POOL_MAX_SIZE"]["default"])
        self.assertEqual(0, fields["PROXY_POOL_WAIT_TIMEOUT"]["default"])
        self.assertEqual(300, fields["PROXY_POOL_MIN_TTL"]["default"])
        self.assertNotIn("PROXY_POOL_CHECK_INTERVAL", fields)
        self.assertEqual(600, fields["PROXY_POOL_PENDING_MIN_REMAINING"]["default"])
        self.assertEqual(300, fields["PROXY_POOL_MAX_IDLE"]["default"])
        self.assertEqual(2, fields["PROXY_POOL_WORKERS"]["default"])
        values = config_schema.validate_config_updates({"PROXY_POOL_PENDING_MIN_REMAINING": 0})
        self.assertEqual(0, values["PROXY_POOL_PENDING_MIN_REMAINING"])
        with self.assertRaises(config_schema.ConfigValidationError):
            config_schema.validate_config_updates({"PROXY_POOL_MIN_READY": 21, "PROXY_POOL_MAX_SIZE": 20})
        values = config_schema.validate_config_updates({"PROXY_POOL_MIN_READY": 3, "PROXY_POOL_MAX_SIZE": 5})
        self.assertEqual(values["PROXY_POOL_MIN_READY"], 3)
        with self.assertRaises(config_schema.ConfigValidationError):
            config_schema.validate_config_updates({"PROXY_1024_SESSION_MINUTES": 5, "PROXY_POOL_MIN_TTL": 300})

    def test_config_editor_formats_empty_list_as_literal_empty_list(self):
        self.assertEqual(config_editor._format_env_value([], "list_str_multiline"), "[]")

    def test_apply_env_overrides_does_not_let_blank_values_mask_defaults(self):
        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        namespace = {"FEATURE_ENABLED": True, "BASE_URL": "https://example.test"}
        try:
            with patch.dict(os.environ, {"FEATURE_ENABLED": "", "BASE_URL": ""}, clear=True):
                env_loader.apply_env_overrides(namespace, {"FEATURE_ENABLED": "bool", "BASE_URL": "str"})
        finally:
            env_loader._LOADED = old_loaded

        self.assertTrue(namespace["FEATURE_ENABLED"])
        self.assertEqual(namespace["BASE_URL"], "https://example.test")

    def test_config_editor_parses_env_str_default_from_source(self):
        source = 'API_KEY: str = env_str("API_KEY", "fallback-key")\n'
        self.assertEqual(
            config_editor._parse_value_from_source(source, "API_KEY", "str"),
            "fallback-key",
        )

    def test_config_editor_blank_env_value_falls_back_to_source_default(self):
        self.assertEqual(
            config_editor._coerce_raw_value("", "wss://connect.browser-use.com", "str"),
            "wss://connect.browser-use.com",
        )
        self.assertTrue(config_editor._coerce_raw_value("", True, "bool"))

    def test_sms_max_price_is_env_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertIn("SMS_MAX_PRICE", fields)
        self.assertEqual(fields["SMS_MAX_PRICE"]["group"], "接码平台")
        self.assertIn("CPA_CREDENTIAL_CONFIRM_TIMEOUT", fields)
        self.assertEqual(fields["CPA_CREDENTIAL_CONFIRM_TIMEOUT"]["group"], "Codex")

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {"SMS_MAX_PRICE": "0.13"}, clear=False):
                reloaded = importlib.reload(codex_config)
                self.assertEqual(reloaded.SMS_MAX_PRICE, "0.13")
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(codex_config)

    def test_twofa_driver_is_webui_editable_and_env_driven(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertEqual(fields["TWOFA_DRIVER"]["group"], "注册主链路")
        self.assertEqual(fields["TWOFA_DRIVER"]["type"], "str")
        self.assertEqual(twofa_config.get_twofa_driver("roxy"), "browser")

        completion_help = fields["ACCOUNT_2FA_DRIVER"]["help"]
        self.assertIn("自动选择", completion_help)
        self.assertNotIn("protocol_direct=", completion_help)

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {"TWOFA_DRIVER": "browser"}, clear=False):
                reloaded = importlib.reload(twofa_config)
                self.assertEqual(reloaded.TWOFA_DRIVER, "browser")
                self.assertEqual(reloaded.get_twofa_driver(), "browser")
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(twofa_config)

    def test_protocol_version_is_webui_editable_and_env_driven(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertIn("OPENAI_PROTOCOL_VERSION", fields)
        self.assertEqual("账号补全", fields["OPENAI_PROTOCOL_VERSION"]["group"])
        self.assertEqual("str", fields["OPENAI_PROTOCOL_VERSION"]["type"])
        self.assertEqual("刷新 AT 协议版本", fields["OPENAI_PROTOCOL_VERSION"]["label"])
        help_text = fields["OPENAI_PROTOCOL_VERSION"]["help"]
        for version in ("v1", "v2", "v3"):
            self.assertIn(version, help_text)
        self.assertIn("仅影响协议刷新 AT", help_text)
        self.assertIn("Roxy、注册、2FA、套餐和普通查活不读取此配置", help_text)
        self.assertNotIn("ACCOUNT_TOKEN_REFRESH_DRIVER", fields)
        self.assertNotIn("ACCOUNT_AUTH_V2_ENABLED", fields)
        self.assertEqual("v1", openai_protocol_config.OPENAI_PROTOCOL_VERSION)

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {"OPENAI_PROTOCOL_VERSION": "v2"}, clear=False):
                reloaded = importlib.reload(openai_protocol_config)
                self.assertEqual("v2", reloaded.OPENAI_PROTOCOL_VERSION)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(openai_protocol_config)

    def test_config_api_projects_legacy_twofa_mode_as_auto(self):
        with patch("config.env_loader.load_env"), patch(
            "config.env_loader.read_env_file",
            return_value={"ACCOUNT_2FA_DRIVER": "protocol_direct"},
        ), patch.dict(os.environ, {"ACCOUNT_2FA_DRIVER": ""}, clear=False):
            fields = {item["key"]: item for item in config_editor.get_config()}

        self.assertEqual("auto", fields["ACCOUNT_2FA_DRIVER"]["value"])

    def test_registration_and_account_completion_switches_are_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        registration_keys = {
            "ENABLE_CODEX_AUTO",
            "REGISTRATION_DRIVER",
            "REGISTRATION_AUTH_MODE",
            "REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS",
            "REGISTRATION_PLAN_CHECK_ENABLED",
            "ENABLE_2FA",
            "TWOFA_DRIVER",
            "ENABLE_FLOW_TRIGGER",
            "CODEX_OAUTH_DRIVER",
        }
        self.assertTrue(registration_keys.issubset(fields))
        self.assertTrue(all(fields[key]["group"] == "注册主链路" for key in registration_keys))
        completion_keys = {
            "ACCOUNT_COMPLETION_PASSWORD_ENABLED",
            "ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED",
            "ACCOUNT_COMPLETION_2FA_ENABLED",
            "ACCOUNT_COMPLETION_CODEX_ENABLED",
            "ACCOUNT_COMPLETION_REFRESH_AT_ENABLED",
            "ACCOUNT_PASSWORD_RESET_ENABLED",
            "OPENAI_PROTOCOL_VERSION",
            "ACCOUNT_2FA_DRIVER",
            "ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED",
            "ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED",
        }
        self.assertTrue(completion_keys.issubset(fields))
        self.assertTrue(all(fields[key]["group"] == "账号补全" for key in completion_keys))
        auth_keys = {
            "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK",
            "ACCOUNT_AUTH_PROFILE_MODE",
            "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED",
            "ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS",
        }
        self.assertTrue(auth_keys.issubset(fields))
        self.assertTrue(all(fields[key]["group"] == "账号补全" for key in auth_keys))
        self.assertEqual("legacy", account_config.ACCOUNT_TOKEN_REFRESH_DRIVER)
        self.assertFalse(account_config.ACCOUNT_AUTH_V2_ENABLED)
        self.assertFalse(account_config.ACCOUNT_PASSWORD_RESET_ENABLED)
        self.assertFalse(account_config.ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK)
        self.assertEqual("current", account_config.ACCOUNT_AUTH_PROFILE_MODE)
        self.assertFalse(account_config.ACCOUNT_AUTH_RAW_CONTEXT_ENABLED)
        self.assertEqual(30, account_config.ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS)
        self.assertEqual("auto", account_config.ACCOUNT_2FA_DRIVER)
        self.assertTrue(account_config.ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED)
        self.assertTrue(account_config.ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED)

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "ACCOUNT_COMPLETION_CODEX_ENABLED": "False",
                "ACCOUNT_COMPLETION_REFRESH_AT_ENABLED": "True",
                "ACCOUNT_PASSWORD_RESET_ENABLED": "True",
                "ACCOUNT_TOKEN_REFRESH_DRIVER": "protocol_v2",
                "ACCOUNT_AUTH_V2_ENABLED": "True",
                "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK": "True",
                "ACCOUNT_AUTH_PROFILE_MODE": "account_stable",
                "ACCOUNT_AUTH_RAW_CONTEXT_ENABLED": "True",
                "ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS": "14",
                "ACCOUNT_2FA_DRIVER": "protocol_direct",
                "ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED": "False",
                "ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED": "False",
            }, clear=False):
                reloaded = importlib.reload(account_config)
                self.assertFalse(reloaded.ACCOUNT_COMPLETION_CODEX_ENABLED)
                self.assertTrue(reloaded.ACCOUNT_COMPLETION_REFRESH_AT_ENABLED)
                self.assertTrue(reloaded.ACCOUNT_PASSWORD_RESET_ENABLED)
                self.assertEqual("protocol_v2", reloaded.ACCOUNT_TOKEN_REFRESH_DRIVER)
                self.assertTrue(reloaded.ACCOUNT_AUTH_V2_ENABLED)
                self.assertTrue(reloaded.ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK)
                self.assertEqual("account_stable", reloaded.ACCOUNT_AUTH_PROFILE_MODE)
                self.assertTrue(reloaded.ACCOUNT_AUTH_RAW_CONTEXT_ENABLED)
                self.assertEqual(14, reloaded.ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS)
                self.assertEqual("protocol_direct", reloaded.ACCOUNT_2FA_DRIVER)
                self.assertFalse(reloaded.ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED)
                self.assertFalse(reloaded.ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(account_config)

    def test_account_action_proxy_modes_keep_fixed_defaults_without_webui_editing(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        expected = {
            "ACCOUNT_PASSWORD_PROXY_MODE": "registration",
            "ACCOUNT_2FA_PROXY_MODE": "registration",
            "ACCOUNT_PLAN_CHECK_PROXY_MODE": "direct",
            "ACCOUNT_LIVE_CHECK_PROXY_MODE": "direct",
            "ACCOUNT_REFRESH_AT_PROXY_MODE": "registration",
            "ACCOUNT_CODEX_PROXY_MODE": "registration",
        }
        self.assertTrue(set(expected).isdisjoint(fields))
        for key, default in expected.items():
            self.assertEqual(default, getattr(account_config, key))

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "ACCOUNT_PASSWORD_PROXY_MODE": "provider:1024proxy",
                "ACCOUNT_2FA_PROXY_MODE": "pool",
                "ACCOUNT_PLAN_CHECK_PROXY_MODE": "direct",
                "ACCOUNT_LIVE_CHECK_PROXY_MODE": "registration",
                "ACCOUNT_REFRESH_AT_PROXY_MODE": "provider:other",
                "ACCOUNT_CODEX_PROXY_MODE": "pool",
            }, clear=False):
                reloaded = importlib.reload(account_config)
                self.assertEqual("registration", reloaded.ACCOUNT_PASSWORD_PROXY_MODE)
                self.assertEqual("registration", reloaded.ACCOUNT_2FA_PROXY_MODE)
                self.assertEqual("direct", reloaded.ACCOUNT_PLAN_CHECK_PROXY_MODE)
                self.assertEqual("direct", reloaded.ACCOUNT_LIVE_CHECK_PROXY_MODE)
                self.assertEqual("registration", reloaded.ACCOUNT_REFRESH_AT_PROXY_MODE)
                self.assertEqual("registration", reloaded.ACCOUNT_CODEX_PROXY_MODE)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(account_config)

    def test_config_reports_fields_that_need_restart(self):
        self.assertTrue({
            "WEBUI_AUTH_CODE",
            "WEBUI_SESSION_SECRET",
        }.issubset(config_editor.RESTART_REQUIRED_KEYS))
        self.assertNotIn("PLAN_CHECK_WORKERS", config_editor.RESTART_REQUIRED_KEYS)
        self.assertNotIn("ACCOUNT_BATCH_WORKERS", config_editor.RESTART_REQUIRED_KEYS)
        self.assertNotIn("EXTRACT_LINK_WORKERS", config_editor.RESTART_REQUIRED_KEYS)
        self.assertEqual("并发控制", config_schema.CONFIG_SCHEMA["EXTRACT_LINK_WORKERS"].group)
        result = config_editor.update_config({})
        self.assertEqual([], result["restart_required"])

    def test_live_check_driver_is_env_editable_and_defaults_to_current_protocol(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertIn("ACCOUNT_LIVE_CHECK_DRIVER", fields)
        self.assertIn("ACCOUNT_LIVE_CHECK_BROWSER_ENABLED", fields)
        self.assertEqual(fields["ACCOUNT_LIVE_CHECK_DRIVER"]["file"], "account.py")
        self.assertEqual(account_config.ACCOUNT_LIVE_CHECK_DRIVER, "protocol_current")
        self.assertFalse(account_config.ACCOUNT_LIVE_CHECK_BROWSER_ENABLED)

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "ACCOUNT_LIVE_CHECK_DRIVER": "protocol_current",
                "ACCOUNT_LIVE_CHECK_BROWSER_ENABLED": "True",
            }, clear=False):
                reloaded = importlib.reload(account_config)
                self.assertEqual("protocol_current", reloaded.ACCOUNT_LIVE_CHECK_DRIVER)
                self.assertTrue(reloaded.ACCOUNT_LIVE_CHECK_BROWSER_ENABLED)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(account_config)

    def test_legacy_roxy_fallback_is_webui_editable_and_env_driven(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertIn("LIVE_CHECK_ROXY_FALLBACK_ENABLED", fields)
        self.assertEqual(fields["LIVE_CHECK_ROXY_FALLBACK_ENABLED"]["group"], "账号补全")
        self.assertTrue(proxy_config.LIVE_CHECK_ROXY_FALLBACK_ENABLED)

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {"LIVE_CHECK_ROXY_FALLBACK_ENABLED": "False"}, clear=False):
                reloaded = importlib.reload(proxy_config)
                self.assertFalse(reloaded.LIVE_CHECK_ROXY_FALLBACK_ENABLED)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(proxy_config)

    def test_protocol_twofa_checkpoints_secret_before_activation(self):
        events = []
        secret = "JBSWY3DPEHPK3PXP"
        with patch.object(
            account_export,
            "_enroll_totp",
            side_effect=lambda *_: (events.append("enroll") or (secret, "session-1")),
        ), patch.object(
            account_export,
            "_activate_totp",
            side_effect=lambda *_: events.append("activate"),
        ), patch.object(account_export.time, "time", return_value=100.0):
            result = account_export.setup_2fa_protocol(
                object(),
                "fresh-token",
                on_secret=lambda _secret: events.append("checkpoint"),
            )

        self.assertEqual(result, secret)
        self.assertEqual(events, ["enroll", "checkpoint", "activate"])

    def test_reauth_twofa_callbacks_persist_new_token_before_secret(self):
        events = []
        secret = "JBSWY3DPEHPK3PXP"
        with patch.object(
            account_export,
            "_trigger_reauth_with_retry",
            return_value="https://auth.example/reauth",
        ) as trigger, patch.object(
            account_export, "_follow_reauth_with_retry"
        ) as follow, patch.object(
            account_export,
            "_validate_reauth_otp_with_retry",
            return_value="https://auth.example/callback",
        ) as validate, patch.object(
            account_export,
            "_exchange_new_token_with_retry",
            return_value="fresh-token",
        ) as exchange, patch.object(
            account_export, "_validate_reauth_otp", return_value="https://auth.example/callback"
        ), patch.object(
            account_export, "_exchange_new_token", return_value="fresh-token"
        ), patch.object(
            account_export, "_enroll_totp", side_effect=lambda *_: (events.append("enroll") or (secret, "session-1"))
        ), patch.object(
            account_export, "_activate_totp", side_effect=lambda *_: events.append("activate")
        ), patch.object(account_export, "human_delay"):
            result = account_export.setup_2fa(
                object(),
                "a@example.com",
                otp_code="123456",
                on_access_token=lambda token: events.append(("token", token)),
                on_secret=lambda value: events.append(("secret", value)),
            )

        self.assertEqual(result, secret)
        trigger.assert_called_once()
        follow.assert_called_once()
        validate.assert_called_once()
        exchange.assert_called_once()
        self.assertEqual(events, [
            ("token", "fresh-token"),
            "enroll",
            ("secret", secret),
            "activate",
        ])

    def test_grizzly_auto_country_fields_are_env_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertIn("SMS_AUTO_SELECT_COUNTRY", fields)
        self.assertIn("SMS_AUTO_COUNTRY_MIN_RATIO", fields)
        self.assertEqual(fields["SMS_AUTO_SELECT_COUNTRY"]["group"], "接码平台")

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "SMS_AUTO_SELECT_COUNTRY": "False",
                "SMS_AUTO_COUNTRY_MIN_RATIO": "50",
            }, clear=False):
                reloaded = importlib.reload(codex_config)
                self.assertFalse(reloaded.SMS_AUTO_SELECT_COUNTRY)
                self.assertEqual(reloaded.SMS_AUTO_COUNTRY_MIN_RATIO, 50)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(codex_config)

    def test_codex_phone_total_timeout_is_env_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertIn("CODEX_PHONE_TOTAL_TIMEOUT", fields)
        self.assertEqual(fields["CODEX_PHONE_TOTAL_TIMEOUT"]["group"], "接码平台")

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {"CODEX_PHONE_TOTAL_TIMEOUT": "240"}, clear=False):
                reloaded = importlib.reload(codex_config)
                self.assertEqual(reloaded.CODEX_PHONE_TOTAL_TIMEOUT, 240)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(codex_config)

    def test_account_batch_workers_are_migrated_to_concurrency_config(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertNotIn("ACCOUNT_BATCH_WORKERS", fields)
        for key in ("GLOBAL_TASK_WORKERS", "ACCOUNT_LIVE_CHECK_WORKERS", "ACCOUNT_TOKEN_REFRESH_WORKERS", "ACCOUNT_PLAN_CHECK_WORKERS"):
            self.assertEqual("并发控制", fields[key]["group"])
        with self.assertRaises(config_schema.ConfigValidationError) as error:
            config_schema.validate_config_updates({"ACCOUNT_BATCH_WORKERS": 7})
        self.assertEqual("concurrency_config_migrated", error.exception.code)
        self.assertEqual(3, codex_config.ACCOUNT_BATCH_WORKERS)

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {"ACCOUNT_BATCH_WORKERS": "7"}, clear=False):
                reloaded = importlib.reload(codex_config)
                self.assertEqual(3, reloaded.ACCOUNT_BATCH_WORKERS)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(codex_config)

    def test_codex_token_refresh_fields_are_webui_editable_and_env_driven(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        expected = {
            "CODEX_TOKEN_AUTO_REFRESH_ENABLED",
            "CODEX_TOKEN_REFRESH_BEFORE_HOURS",
            "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS",
            "CODEX_TOKEN_REFRESH_INITIAL_DELAY_SECONDS",
            "CODEX_TOKEN_REFRESH_MAX_PER_CYCLE",
            "CODEX_TOKEN_AUTO_SYNC_SUB2API",
        }
        self.assertTrue(expected.issubset(fields))
        self.assertTrue(all(fields[key]["group"] == "定时任务" for key in expected))

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "CODEX_TOKEN_AUTO_REFRESH_ENABLED": "False",
                "CODEX_TOKEN_REFRESH_BEFORE_HOURS": "36",
            }, clear=False):
                reloaded = importlib.reload(codex_config)
                self.assertFalse(reloaded.CODEX_TOKEN_AUTO_REFRESH_ENABLED)
                self.assertEqual(reloaded.CODEX_TOKEN_REFRESH_BEFORE_HOURS, 36)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(codex_config)

    def test_registration_password_mode_is_webui_editable_and_env_driven(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertEqual(fields["REGISTRATION_AUTH_MODE"]["group"], "注册主链路")
        self.assertEqual(
            fields["REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS"]["group"],
            "注册主链路",
        )
        self.assertNotIn("REGISTER_PASSWORD", fields)

        old_loaded = env_loader._LOADED
        env_loader._LOADED = True
        try:
            with patch.dict(os.environ, {
                "REGISTRATION_AUTH_MODE": "password",
                "REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS": "75",
            }, clear=False):
                reloaded = importlib.reload(register_config)
                self.assertEqual(reloaded.REGISTRATION_AUTH_MODE, "password")
                self.assertEqual(reloaded.REGISTRATION_PASSWORD_TRANSITION_TIMEOUT_SECONDS, 75)
        finally:
            env_loader._LOADED = old_loaded
            importlib.reload(register_config)

    def test_password_mode_always_generates_independent_random_passwords(self):
        first = roxy_registration._registration_password()
        second = roxy_registration._registration_password()
        self.assertEqual(len(first), 14)
        self.assertEqual(len(second), 14)
        self.assertNotEqual(first, second)

    def test_registration_auth_mode_defaults_safely_and_accepts_password(self):
        with patch.object(register_config, "REGISTRATION_AUTH_MODE", "password"):
            self.assertEqual(roxy_registration._registration_auth_mode(), "password")
        with patch.object(register_config, "REGISTRATION_AUTH_MODE", "unexpected"):
            self.assertEqual(roxy_registration._registration_auth_mode(), "otp")

    def test_1024proxy_fields_are_webui_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        expected = {
            "REGISTRATION_PROXY_MODE", "PROXY_1024_API_URL", "PROXY_1024_PROTOCOL",
            "PROXY_1024_SESSION_MINUTES", "PROXY_1024_API_TIMEOUT",
            "PROXY_1024_MAX_ATTEMPTS", "PROXY_1024_ACQUIRE_TIMEOUT", "PROXY_1024_VALIDATE",
            "PROXY_1024_VALIDATE_ATTEMPTS",
            "PROXY_1024_RECENT_TTL", "PROXY_1024_ACQUIRE_INTERVAL",
            "REGISTRATION_PROXY_RETRIES", "REGISTRATION_PROXY_RETRY_DELAY",
            "ACCOUNT_ACTION_PROXY_RETRIES", "ACCOUNT_ACTION_PROXY_RETRY_DELAY",
        }
        self.assertTrue(expected.issubset(fields))
        retired = {"PROXY_1024_REGION", "PROXY_1024_ROTATE_SESSION_TIME", "ACCOUNT_ACTION_PROXY_MODE", "ACCOUNT_ACTION_PROXY"}
        self.assertTrue(retired.isdisjoint(fields))
        self.assertEqual(fields["PROXY_1024_API_URL"]["group"], "代理与网络")
        self.assertTrue(fields["PROXY_1024_API_URL"]["secret"])

    def test_registration_proxy_retries_default_to_three_rotations(self):
        self.assertEqual(3, proxy_config.REGISTRATION_PROXY_RETRIES)

    def test_retired_browser_driver_fields_are_not_webui_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        for key in ("CLOAK_HUMAN_PRESET", "BROWSER_USE_API_KEY", "SKYVERN_API_KEY",
                    "SKYVERN_BROWSER_SESSION_TIMEOUT"):
            self.assertNotIn(key, fields)

    def test_retired_browser_configuration_still_reads_legacy_environment(self):
        for module_name, key, value, expected in (
            ("config.browser_use", "BROWSER_USE_PROXY_COUNTRY_CODE", "gb", "gb"),
            ("config.cloakbrowser", "CLOAK_USE_PROXY", "false", False),
            ("config.skyvern", "SKYVERN_BROWSER_SESSION_TIMEOUT", "42", 42),
        ):
            module = importlib.import_module(module_name)
            with self.subTest(key=key):
                try:
                    with patch.dict(os.environ, {key: value}):
                        self.assertEqual(expected, getattr(importlib.reload(module), key))
                finally:
                    importlib.reload(module)

    def test_roxy_capacity_wait_fields_are_webui_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        self.assertIn("ROXY_WINDOW_WAIT_TIMEOUT", fields)
        self.assertIn("ROXY_WINDOW_WAIT_INTERVAL", fields)
        self.assertIn("ROXY_CREATE_INTERVAL", fields)
        self.assertEqual("float", fields["ROXY_CREATE_INTERVAL"]["type"])
        self.assertEqual(1.5, fields["ROXY_CREATE_INTERVAL"]["default"])
        self.assertEqual(fields["ROXY_WINDOW_WAIT_TIMEOUT"]["group"], "RoxyBrowser")

    def test_registration_debug_limits_are_webui_editable_and_env_driven(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        expected = {
            "REGISTRATION_FAILURE_DIAGNOSTICS_ENABLED",
            "REGISTRATION_FAILURE_DIAGNOSTICS_RESOURCE_LIMIT",
            "REGISTRATION_FAILURE_DIAGNOSTICS_TEXT_MAX_KB",
            "REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS",
            "REGISTRATION_DEBUG_MAX_HELD_SESSIONS",
            "REGISTRATION_DEBUG_BODY_MAX_KB",
            "REGISTRATION_DEBUG_BODY_BUDGET_MB",
            "REGISTRATION_DEBUG_GLOBAL_BUDGET_MB",
            "REGISTRATION_DEBUG_RETENTION_DAYS",
            "REGISTRATION_DEBUG_QUEUE_SIZE",
        }
        self.assertTrue(expected.issubset(fields))
        self.assertTrue(all(fields[key]["group"] == "注册调试" for key in expected))
        with patch.dict(os.environ, {"REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS": "45"}):
            module = importlib.reload(importlib.import_module("config.registration_debug"))
            self.assertEqual(module.REGISTRATION_DEBUG_HOLD_TIMEOUT_SECONDS, 45)
        importlib.reload(importlib.import_module("config.registration_debug"))

    def test_icloud_hme_inbox_fields_are_editable_and_supply_fields_are_retired(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        expected = {
            "ICLOUD_HME_API_BASE", "ICLOUD_HME_API_TOKEN", "ICLOUD_HME_REQUEST_TIMEOUT",
            "ICLOUD_HME_INBOX_MODE", "ICLOUD_HME_FORWARD_IMAP_SERVER",
            "ICLOUD_HME_BUTLER_BRIDGE_ENABLED",
            "ICLOUD_HME_FORWARD_IMAP_PORT", "ICLOUD_HME_FORWARD_IMAP_EMAIL",
            "ICLOUD_HME_FORWARD_IMAP_PASSWORD",
        }
        self.assertTrue(expected.issubset(fields))
        retired = {
            "ICLOUD_HME_ACCOUNT_ID", "ICLOUD_HME_SYNC_TTL",
            "ICLOUD_HME_AUTO_CREATE", "ICLOUD_HME_CREATE_LABEL_PREFIX",
        }
        self.assertTrue(retired.isdisjoint(fields))
        self.assertEqual(fields["ICLOUD_HME_API_BASE"]["group"], "邮箱 / OTP")
        self.assertTrue(fields["ICLOUD_HME_API_TOKEN"]["secret"])
        self.assertTrue(fields["ICLOUD_HME_FORWARD_IMAP_PASSWORD"]["secret"])

    def test_deactivation_mail_provider_fields_are_webui_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        expected = {
            "EMAIL_BUTLER_API_BASE",
            "EMAIL_BUTLER_API_KEY",
            "EMAIL_BUTLER_REQUEST_TIMEOUT",
            "CLOUDFLARE_SIGNAL_API_KEY",
            "CLOUDFLARE_SIGNAL_PATH",
        }
        self.assertTrue(expected.issubset(fields))
        self.assertTrue(fields["EMAIL_BUTLER_API_KEY"]["secret"])
        self.assertTrue(fields["CLOUDFLARE_SIGNAL_API_KEY"]["secret"])

    def test_scheduled_task_fields_are_webui_editable(self):
        """三个定时任务的开关与间隔都必须能在 WebUI 改。

        改造前它们只能通过环境变量控制，UI 上完全找不到。
        """
        from webui.config_editor import EDITABLE_FIELDS
        keys = {f["key"] for f in EDITABLE_FIELDS if f.get("group") == "定时任务"}
        self.assertTrue({
            "EMAIL_BUTLER_RISK_SCAN_ENABLED", "EMAIL_BUTLER_RISK_SCAN_INTERVAL_SECONDS",
            "AT_AUTO_REFRESH_ENABLED", "AT_REFRESH_SCAN_INTERVAL_SECONDS",
            "CODEX_TOKEN_AUTO_REFRESH_ENABLED", "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS",
        }.issubset(keys))

    def test_scheduled_task_switches_are_env_overridable(self):
        for key, module in [
            ("EMAIL_BUTLER_RISK_SCAN_ENABLED", "config.email"),
            ("AT_AUTO_REFRESH_ENABLED", "config.codex"),
            ("CODEX_TOKEN_AUTO_REFRESH_ENABLED", "config.codex"),
        ]:
            with self.subTest(key=key):
                with patch.dict(os.environ, {key: "False"}):
                    module_obj = importlib.reload(importlib.import_module(module))
                    self.assertFalse(getattr(module_obj, key))
                importlib.reload(importlib.import_module(module))

    def test_scheduler_reads_config_at_call_time_not_import_time(self):
        """间隔必须每轮重新读，否则 WebUI 改完要重启才生效。"""
        from core.accounts import token_refresh as svc
        from config import codex as codex_cfg
        with patch.object(codex_cfg, "AT_REFRESH_SCAN_INTERVAL_SECONDS", 7200):
            self.assertEqual(svc.scheduler_interval_seconds(), 7200)
        with patch.object(codex_cfg, "AT_AUTO_REFRESH_ENABLED", False):
            self.assertFalse(svc.scheduler_enabled())

    def test_scheduler_interval_is_clamped_to_a_sane_range(self):
        from core.accounts import token_refresh as svc
        from config import codex as codex_cfg
        with patch.object(codex_cfg, "AT_REFRESH_SCAN_INTERVAL_SECONDS", 1):
            self.assertGreaterEqual(svc.scheduler_interval_seconds(), 300)
        with patch.object(codex_cfg, "AT_REFRESH_SCAN_INTERVAL_SECONDS", 10 ** 9):
            self.assertLessEqual(svc.scheduler_interval_seconds(), 86400)


if __name__ == "__main__":
    unittest.main()
