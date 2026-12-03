"""链动小铺商户 Token 的编辑与持久化契约。"""

import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import config
from config import env_loader, schema
from webui import config_editor


class SalesConfigTests(unittest.TestCase):
    def test_liandong_token_is_an_editable_env_secret_without_restart(self):
        key = "SALES_LIANDONG_TOKEN"
        field = schema.CONFIG_SCHEMA.get(key)
        self.assertIsNotNone(field)
        self.assertEqual("", field.default)
        self.assertEqual("config.sales", field.module)
        self.assertEqual("链动小铺", field.group)
        self.assertEqual("str", field.type)
        self.assertEqual("env", field.storage)
        self.assertTrue(field.secret)
        self.assertTrue(field.editable)
        self.assertFalse(field.restart)
        self.assertEqual("safe", field.hot_edit)
        self.assertIn(key, {item["key"] for item in config_editor.EDITABLE_FIELDS})
        self.assertEqual("链动小铺商户 Token", env_loader.SECRET_ENV_KEYS[key])

    def test_liandong_token_save_updates_env_and_exports_without_restart(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / ".env"
            try:
                with patch.object(env_loader, "_ENV_PATH", path), patch.dict(
                    os.environ, {"PYTHON_DOTENV_DISABLED": "1"}, clear=True
                ):
                    saved = config_editor.update_config({"SALES_LIANDONG_TOKEN": "fixture-only"})
                    self.assertEqual([], saved["restart_required"])
                    self.assertEqual(["SALES_LIANDONG_TOKEN"], saved["env_updated"])
                    self.assertEqual("fixture-only", env_loader.read_env_file()["SALES_LIANDONG_TOKEN"])
                    self.assertEqual("fixture-only", config.SALES_LIANDONG_TOKEN)
                    self.assertIn("SALES_LIANDONG_TOKEN", config.__all__)
                    self.assertNotIn(
                        "SALES_LIANDONG_TOKEN",
                        schema.build_non_sensitive_snapshot({"SALES_LIANDONG_TOKEN": "fixture-only"}).values,
                    )
            finally:
                config.reload_all()
