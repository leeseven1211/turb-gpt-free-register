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


class ConfigAccountDefaultsCases:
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
        self.assertFalse(account_config.ACCOUNT_PASSWORD_RESET_ENABLED)
        self.assertFalse(account_config.ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK)
        self.assertEqual("device_profile", account_config.ACCOUNT_AUTH_PROFILE_MODE)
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
