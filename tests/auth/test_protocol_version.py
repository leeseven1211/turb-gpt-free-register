# -*- coding: utf-8 -*-
"""协议版本退役后，旧环境与迁移输入不得恢复当前选择器。"""
import os
import unittest
from unittest.mock import patch

from config import runtime
from contracts.operation_drivers import REFRESH_AT_HISTORICAL_VERSIONS, REFRESH_AT_LEGACY_ALIASES
from tools.migrations.migrate_runtime_config import MigrationError, _classify


class RetiredProtocolConfigTests(unittest.TestCase):
    def test_history_aliases_are_finite_and_do_not_label_canonical_protocol(self):
        for version in ("v1", "v2", "v3"):
            self.assertEqual(version, REFRESH_AT_HISTORICAL_VERSIONS[version])
            self.assertEqual("protocol", REFRESH_AT_LEGACY_ALIASES[version])
        self.assertNotIn("protocol", REFRESH_AT_HISTORICAL_VERSIONS)
        self.assertNotIn("", REFRESH_AT_HISTORICAL_VERSIONS)

    def test_projection_removes_retired_keys_even_when_database_still_contains_them(self):
        values = {key: "old-selector" for key in runtime.RETIRED_RUNTIME_KEYS}
        values["ACCOUNT_AT_REFRESH_DRIVER"] = "protocol"
        with patch.dict(os.environ, values, clear=True), patch.object(
            runtime, "_known_runtime_keys", return_value=set(),
        ):
            before = runtime.capture_state()
            try:
                runtime._project(values, read_file=False)
                self.assertTrue(runtime.RETIRED_RUNTIME_KEYS.isdisjoint(os.environ))
                self.assertEqual("protocol", os.environ["ACCOUNT_AT_REFRESH_DRIVER"])
            finally:
                runtime.restore_state(before)

    def test_pinned_snapshot_filters_retired_keys_without_reading_database(self):
        values = {"OPENAI_PROTOCOL_VERSION": "v2", "ACCOUNT_AT_REFRESH_DRIVER": "protocol"}
        with patch.dict(os.environ, {}, clear=True), patch.object(
            runtime, "_known_runtime_keys", return_value=set(),
        ), patch.object(runtime, "_repository", side_effect=AssertionError("不得连库")):
            before = runtime.capture_state()
            try:
                with runtime.pinned_values(values):
                    self.assertEqual({"ACCOUNT_AT_REFRESH_DRIVER": "protocol"}, runtime.load_values())
                self.assertNotIn("OPENAI_PROTOCOL_VERSION", os.environ)
            finally:
                runtime.restore_state(before)

    def test_facade_rejects_retired_write_before_reading_database(self):
        with patch.object(runtime, "database_enabled", side_effect=AssertionError("不得连库")):
            for key in runtime.RETIRED_RUNTIME_KEYS:
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "runtime_config_retired_keys"):
                    runtime.write_persisted_values({key: "old-selector"})

    def test_migration_rejects_retired_keys_without_exposing_values(self):
        values = {key: "private-old-selector" for key in runtime.RETIRED_RUNTIME_KEYS}
        with self.assertRaises(MigrationError) as captured:
            _classify(values)
        self.assertEqual("retired_runtime_config", captured.exception.category)
        self.assertEqual(tuple(sorted(runtime.RETIRED_RUNTIME_KEYS)), captured.exception.keys)
        self.assertNotIn("private-old-selector", str(captured.exception))

    def test_migration_keeps_current_driver_and_bootstrap_classification(self):
        self.assertEqual((
            {"DATABASE_URL": "fixture-database"}, {"ACCOUNT_AT_REFRESH_DRIVER": "rust"},
        ), _classify({"DATABASE_URL": "fixture-database", "ACCOUNT_AT_REFRESH_DRIVER": "rust"}))


if __name__ == "__main__":
    unittest.main()
