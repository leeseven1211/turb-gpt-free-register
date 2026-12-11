"""WebUI 配置保存与 dotenv 读写边界。"""
import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from cryptography.fernet import Fernet

import config
from config import env_loader, runtime
from config import schema as config_schema
from config.schema import CONFIG_SCHEMA, ConfigValidationError, effective_config_metadata
from core.storage import runtime_config as runtime_config_store
from tests.support_pg import PostgresTestCase
from webui import config_editor


class ConfigEditorSchemaTests(unittest.TestCase):
    def test_failed_config_save_restores_file_and_environment(self):
        fd, raw_path = tempfile.mkstemp(prefix="turb-config-schema-")
        os.close(fd)
        path = Path(raw_path)
        path.unlink()
        self.addCleanup(lambda: path.unlink() if path.exists() else None)

        with patch.object(env_loader, "_ENV_PATH", path), patch.object(
            config, "reload_all", side_effect=RuntimeError("simulated reload failure")
        ), patch.dict(os.environ, {
            "UNRELATED_THREAD_ENV": "keep", "PYTHON_DOTENV_DISABLED": "1",
        }, clear=True):
            with self.assertRaisesRegex(RuntimeError, "simulated reload failure"):
                config_editor.update_config({"ACCOUNT_PLAN_CHECK_WORKERS": 4})
            self.assertFalse(path.exists())
            self.assertNotIn("ACCOUNT_PLAN_CHECK_WORKERS", os.environ)
            self.assertEqual("keep", os.environ["UNRELATED_THREAD_ENV"])

    def test_config_workspace_exposes_only_supported_email_settings(self):
        legacy_source_order = "outlook,generic_api,cloudflare_domain,mailnest"
        with tempfile.TemporaryDirectory() as temp_dir:
            path = Path(temp_dir) / ".env"
            path.write_text(f'EMAIL_SOURCE="{legacy_source_order}"\n', encoding="utf-8")
            try:
                with patch.object(env_loader, "_ENV_PATH", path), patch.object(
                    config_schema, "_PUBLISHED_SNAPSHOT", None
                ), patch.dict(os.environ, {
                    "PYTHON_DOTENV_DISABLED": "1", "EMAIL_SOURCE": legacy_source_order,
                }, clear=True):
                    config_editor.update_config({"OTP_MAX_WAIT": 241})
                    metadata = {item["key"]: item for item in config_editor.get_config()}
                    visible = {key for key, item in metadata.items() if item["group"] == "邮箱 / OTP"}
                    self.assertEqual({
                        "USE_EMAIL_SERVICE", "REGISTER_EMAIL", "OTP_MAX_WAIT", "OTP_POLL_INTERVAL", "OTP_RESEND_COUNT",
                        "EMAIL_SOURCE", "EMAIL_BUTLER_API_BASE", "EMAIL_BUTLER_API_KEY",
                        "EMAIL_BUTLER_REQUEST_TIMEOUT", "REMAIL_API_BASE", "REMAIL_API_KEY",
                        "REMAIL_REQUEST_TIMEOUT", "ICLOUD_HME_API_BASE", "ICLOUD_HME_API_TOKEN",
                        "ICLOUD_HME_REQUEST_TIMEOUT", "ICLOUD_HME_INBOX_MODE",
                        "ICLOUD_HME_BUTLER_BRIDGE_ENABLED", "ICLOUD_HME_FORWARD_IMAP_SERVER",
                        "ICLOUD_HME_FORWARD_IMAP_PORT", "ICLOUD_HME_FORWARD_IMAP_EMAIL",
                        "ICLOUD_HME_FORWARD_IMAP_PASSWORD",
                    }, visible)
                    self.assertEqual(legacy_source_order, env_loader.read_env_file()["EMAIL_SOURCE"])
                    self.assertEqual(legacy_source_order, metadata["EMAIL_SOURCE"]["value"])
                    self.assertIn("outlook", metadata["EMAIL_SOURCE"]["csv_options"])
                    self.assertIn("cloudflare_domain", metadata["EMAIL_SOURCE"]["csv_options"])
            finally:
                config.reload_all()

    def test_enum_none_survives_save_reload_and_metadata(self):
        fd, raw_path = tempfile.mkstemp(prefix="turb-config-enum-")
        os.close(fd)
        path = Path(raw_path)
        self.addCleanup(lambda: path.unlink() if path.exists() else None)
        try:
            with patch.object(env_loader, "_ENV_PATH", path), patch.object(
                config_schema, "_PUBLISHED_SNAPSHOT", None
            ), patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1"}, clear=True):
                result = config_editor.update_config({
                    "REGISTRATION_PROXY_MODE": "none",
                    "CLOUDFLARE_AUTH_MODE": "NONE",
                    "ACCOUNT_AT_REFRESH_COUNTRY": "",
                    "REGISTER_NAME": "-",
                })
                self.assertTrue(result["reloaded"])
                saved = env_loader.read_env_file()
                metadata = {item["key"]: item for item in effective_config_metadata()}
                for key in ("REGISTRATION_PROXY_MODE", "CLOUDFLARE_AUTH_MODE"):
                    self.assertEqual("none", saved[key])
                    self.assertEqual("none", metadata[key]["value"])
                    self.assertFalse(metadata[key]["pending_reload"])
                    module = importlib.import_module(CONFIG_SCHEMA[key].module)
                    self.assertEqual("none", getattr(module, key))
                self.assertEqual("", saved["ACCOUNT_AT_REFRESH_COUNTRY"])
                self.assertEqual("", saved["REGISTER_NAME"])
        finally:
            config.reload_all()

    def test_dotenv_disabled_short_circuits_before_file_parser(self):
        fd, raw_path = tempfile.mkstemp(prefix="turb-dotenv-disabled-")
        os.close(fd)
        path = Path(raw_path)
        path.write_text("DOTENV_SHOULD_NOT_LOAD=secret\n", encoding="utf-8")
        self.addCleanup(lambda: path.unlink() if path.exists() else None)

        old_loaded = env_loader._LOADED
        try:
            env_loader._LOADED = False
            with patch.object(env_loader, "_ENV_PATH", path), patch.dict(
                os.environ, {"PYTHON_DOTENV_DISABLED": "1"}, clear=True
            ):
                env_loader.load_env(override=True)
                self.assertNotIn("DOTENV_SHOULD_NOT_LOAD", os.environ)
        finally:
            env_loader._LOADED = old_loaded

    def test_dotenv_disabled_explicit_write_does_not_read_file_and_updates_process(self):
        fd, raw_path = tempfile.mkstemp(prefix="turb-dotenv-write-disabled-")
        os.close(fd)
        path = Path(raw_path)
        path.write_text("DOTENV_SHOULD_NOT_LOAD=secret\n", encoding="utf-8")
        self.addCleanup(lambda: path.unlink() if path.exists() else None)

        old_loaded = env_loader._LOADED
        try:
            env_loader._LOADED = False
            with patch.object(env_loader, "_ENV_PATH", path), patch.object(
                env_loader, "read_env_file", side_effect=AssertionError("dotenv file was read")
            ), patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1"}, clear=True):
                env_loader.write_env_values({"GLOBAL_TASK_WORKERS": "7"})
                self.assertEqual("7", os.environ["GLOBAL_TASK_WORKERS"])
                self.assertNotIn("DOTENV_SHOULD_NOT_LOAD", os.environ)
        finally:
            env_loader._LOADED = old_loaded



class ConfigPersistenceTests(PostgresTestCase):
    def setUp(self):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        self.path = Path(temp_dir.name) / ".env"
        self.path.write_text("WEBUI_AUTH_CODE=fixture\n", encoding="utf-8")
        config_state = config.capture_reload_state()
        self.addCleanup(config.restore_reload_state, config_state)
        for context in (
            patch.object(env_loader, "_ENV_PATH", self.path),
            patch.dict(os.environ, {
                "PYTHON_DOTENV_DISABLED": "1",
                "TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode("ascii"),
            }),
        ):
            context.start()
            self.addCleanup(context.stop)
        runtime.reset_cache()

    def test_full_candidate_is_validated_before_database_write(self):
        # 同一来源的旧无效配置仍须进入整份候选校验。
        legacy = {"GLOBAL_TASK_WORKERS": "0", "ACCOUNT_BATCH_WORKERS": "19"}
        runtime_config_store.write_values(legacy, activate=True, source="test")
        revision = runtime_config_store.current_revision()
        previous_file = self.path.read_bytes()
        before = config_schema.non_sensitive_snapshot()
        with patch.object(runtime, "_automatic_database_allowed", return_value=True):
            with self.assertRaises(ConfigValidationError) as caught:
                config_editor.update_config({"OTP_MAX_WAIT": 600})
        self.assertIn("GLOBAL_TASK_WORKERS", caught.exception.errors)
        self.assertEqual(legacy, runtime_config_store.read_values())
        self.assertEqual(revision, runtime_config_store.current_revision())
        self.assertEqual(previous_file, self.path.read_bytes())
        self.assertIs(before, config_schema.non_sensitive_snapshot())
        self.assertNotIn("OTP_MAX_WAIT", os.environ)

    def test_unmigrated_runtime_configuration_preserves_bootstrap_file(self):
        previous_file = self.path.read_bytes()
        with patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "0", "TURB_CONFIG_ENCRYPTION_KEY": ""}):
            with self.assertRaisesRegex(RuntimeError, "运行配置尚未迁移"):
                config_editor.update_config({"OTP_MAX_WAIT": 600})
        self.assertIsNone(runtime_config_store.read_values())
        self.assertEqual(0, runtime_config_store.current_revision())
        self.assertEqual(previous_file, self.path.read_bytes())
        self.assertNotIn("OTP_MAX_WAIT", os.environ)
