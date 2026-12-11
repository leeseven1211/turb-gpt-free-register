"""Rust 配置发布与下一次调用的衔接，不启动原生进程。"""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config
from config import env_loader, sentinel_rs
from config.schema import non_sensitive_snapshot
from core.kernels.rust.sentinel_rs import bridge
from webui import config_editor


_VALUES = {
    "SENTINEL_RS_BIN": "/fixture/sentinel-registration",
    "SENTINEL_RS_REFRESH_BIN": "/fixture/sentinel-refresh",
    "SENTINEL_RS_TIMEOUT_SECONDS": "1800",
    "SENTINEL_RS_LOG_LEVEL": "debug",
}
_EXPECTED = ("/fixture/sentinel-registration", "/fixture/sentinel-refresh", 1800, "debug")


def _bridge_settings():
    return bridge.configured_binary(), bridge.configured_refresh_binary(), bridge.timeout_seconds(), bridge.log_level()


class SentinelConfigReloadTests(unittest.TestCase):
    def setUp(self):
        saved = config.capture_reload_state()
        self.addCleanup(config.restore_reload_state, saved)
        environment = patch.dict(os.environ, {"PYTHON_DOTENV_DISABLED": "1"}, clear=True)
        environment.start()
        self.addCleanup(environment.stop)
        config._APPLIED_DB_REVISION = None

    def test_webui_save_reloads_all_rust_settings(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(env_loader, "_ENV_PATH", Path(directory) / ".env"):
            result = config_editor.update_config(_VALUES)
        self.assertIn("config.sentinel_rs", result["reload_modules"])
        self.assertEqual(_EXPECTED, _bridge_settings())

    def test_worker_publication_reloads_rust_settings_and_keeps_deployment_binary_priority(self):
        config.apply_runtime_snapshot(_VALUES, 17)
        self.assertEqual(_EXPECTED, _bridge_settings())
        with patch.dict(os.environ, {
            "TURB_SENTINEL_RS_BIN": "/fixture/deployed-registration",
            "TURB_SENTINEL_RS_REFRESH_BIN": "/fixture/deployed-refresh",
        }):
            self.assertEqual(
                ("/fixture/deployed-registration", "/fixture/deployed-refresh", 1800, "debug"),
                _bridge_settings(),
            )

    def test_failed_rust_reload_restores_settings_and_published_snapshot(self):
        before = _bridge_settings()
        snapshot = non_sensitive_snapshot()
        original_reload = config._importlib.reload

        def fail_after_rust_reload(module):
            loaded = original_reload(module)
            if module is sentinel_rs:
                self.assertEqual(_EXPECTED, _bridge_settings())
                raise RuntimeError("模拟 Rust 模块重载失败")
            return loaded

        with patch.object(config._importlib, "reload", side_effect=fail_after_rust_reload):
            with self.assertRaisesRegex(RuntimeError, "模拟 Rust 模块重载失败"):
                config.apply_runtime_snapshot(_VALUES, 18)
        self.assertEqual(before, _bridge_settings())
        self.assertIs(snapshot, non_sensitive_snapshot())
        self.assertIsNone(config._APPLIED_DB_REVISION)
