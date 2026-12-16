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
from core.accounts import export as account_export
from webui import config_editor
from core import roxy_registration


class ConfigGeneralDefaultsCases:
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

    def test_protocol_refresh_has_no_editable_version_or_legacy_gate(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        retired = {"OPENAI_PROTOCOL_VERSION", "ACCOUNT_TOKEN_REFRESH_DRIVER", "ACCOUNT_AUTH_V2_ENABLED"}
        self.assertTrue(retired.isdisjoint(fields))
        self.assertFalse(hasattr(openai_protocol_config, "OPENAI_PROTOCOL_VERSION"))
        self.assertFalse(hasattr(account_config, "ACCOUNT_TOKEN_REFRESH_DRIVER"))
        self.assertFalse(hasattr(account_config, "ACCOUNT_AUTH_V2_ENABLED"))
        self.assertEqual("protocol", account_config.ACCOUNT_AT_REFRESH_DRIVER)

    def test_config_api_projects_legacy_twofa_mode_as_auto(self):
        with patch("config.env_loader.load_env"), patch(
            "config.env_loader.read_env_file",
            return_value={"ACCOUNT_2FA_DRIVER": "protocol_direct"},
        ), patch.dict(os.environ, {"ACCOUNT_2FA_DRIVER": ""}, clear=False):
            fields = {item["key"]: item for item in config_editor.get_config()}

        self.assertEqual("auto", fields["ACCOUNT_2FA_DRIVER"]["value"])
