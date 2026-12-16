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


class ConfigIntegrationDefaultsCases:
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

    def test_email_butler_connection_fields_are_webui_editable(self):
        fields = {item["key"]: item for item in config_editor.EDITABLE_FIELDS}
        expected = {
            "EMAIL_BUTLER_API_BASE",
            "EMAIL_BUTLER_API_KEY",
            "EMAIL_BUTLER_REQUEST_TIMEOUT",
        }
        self.assertTrue(expected.issubset(fields))
        self.assertTrue(fields["EMAIL_BUTLER_API_KEY"]["secret"])

    def test_scheduled_task_fields_are_webui_editable(self):
        """AT 和 Codex 定时刷新的开关与间隔都必须能在 WebUI 改。

        改造前它们只能通过环境变量控制，UI 上完全找不到。
        """
        from webui.config_editor import EDITABLE_FIELDS
        keys = {f["key"] for f in EDITABLE_FIELDS if f.get("group") == "定时任务"}
        self.assertTrue({
            "AT_AUTO_REFRESH_ENABLED", "AT_REFRESH_SCAN_INTERVAL_SECONDS",
            "CODEX_TOKEN_AUTO_REFRESH_ENABLED", "CODEX_TOKEN_REFRESH_SCAN_INTERVAL_SECONDS",
        }.issubset(keys))

    def test_scheduled_task_switches_are_env_overridable(self):
        for key, module in [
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
