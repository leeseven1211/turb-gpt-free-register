# -*- coding: utf-8 -*-
"""邮箱库存表达式索引 v2 的隔离迁移测试。"""
import tempfile
from pathlib import Path
import json
import subprocess
import sys
from urllib.parse import urlsplit, urlunsplit
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from tests.storage_support import email_inventory_indexes_scenario


class EmailInventoryIndexMigrationTests(PostgresTestCase):
    def _source_root(self, directory: str, *, database_url: str | None = None, schema: str | None = None) -> Path:
        source_root = Path(directory)
        source_root.joinpath(".env").write_text(
            "\n".join((
                f"DATABASE_URL={database_url or email_inventory_indexes_scenario.database_url()}",
                f"TURB_DB_SCHEMA={schema or self.schema}",
            )) + "\n",
            encoding="utf-8",
        )
        return source_root

    def test_v2_creates_nine_non_unique_expression_indexes(self):
        email_inventory_indexes_scenario.initialize()

        observed = email_inventory_indexes_scenario.inspect_indexes()

        self.assertEqual(len(observed), 9)
        self.assertTrue(all(item["exists"] for item in observed))
        self.assertTrue(all(item["relkind"] == "i" for item in observed))
        self.assertTrue(all(item["amname"] == "btree" for item in observed))
        self.assertTrue(all(not item["indisunique"] for item in observed))
        self.assertTrue(all(item["indisvalid"] and item["indisready"] and item["indislive"] for item in observed))
        self.assertTrue(all(item["indnkeyatts"] == 1 and item["indnatts"] == 1 for item in observed))
        self.assertTrue(all(item["predicate"] == spec["predicate"] for item, spec in zip(
            observed, email_inventory_indexes_scenario.index_definitions()
        )))
        self.assertTrue(all(item["expression"] == spec["expression"] for item, spec in zip(
            observed, email_inventory_indexes_scenario.index_definitions()
        )))

    def test_existing_v1_marker_is_upgraded_without_reapplying_v1_schema(self):
        email_inventory_indexes_scenario.initialize()
        email_inventory_indexes_scenario.existing_v1_marker_is_upgraded_without_reapplying_v1_schema_database_2()

        email_inventory_indexes_scenario.reset_ready()
        with email_inventory_indexes_scenario.observe_schema_apply() as apply_v1:
            email_inventory_indexes_scenario.initialize()
        apply_v1.assert_not_called()

        observed_1 = email_inventory_indexes_scenario.existing_v1_marker_is_upgraded_without_reapplying_v1_schema_database_6()

        self.assertIsNotNone(observed_1)

    def test_wrong_existing_index_definition_is_rejected(self):
        email_inventory_indexes_scenario.initialize()
        email_inventory_indexes_scenario.replace_wrong_index()
        with self.assertRaisesRegex(RuntimeError, "定义或状态不符合预期"):
            email_inventory_indexes_scenario.ensure_indexes()

    def test_repeated_v2_initialization_does_not_rebuild_indexes(self):
        email_inventory_indexes_scenario.initialize()
        with email_inventory_indexes_scenario.observe_index_creation() as create:
            email_inventory_indexes_scenario.initialize(reset=True)
        create.assert_not_called()

    def test_maintenance_apply_uses_real_autocommit_online_path(self):
        email_inventory_indexes_scenario.initialize()
        email_inventory_indexes_scenario.maintenance_apply_uses_real_autocommit_online_path_database_2()

        from tools.maintenance import prepare_email_inventory_indexes as tool

        with tempfile.TemporaryDirectory() as directory:
            source_root = self._source_root(directory)
            result = tool.run(source_root, apply=True)

        self.assertTrue(result["ok"])
        self.assertEqual(set(result["created"]), {spec["name"] for spec in email_inventory_indexes_scenario.index_definitions()})
        observed_1 = email_inventory_indexes_scenario.maintenance_apply_uses_real_autocommit_online_path_database_7()
        self.assertIsNotNone(observed_1)

    def test_maintenance_check_is_read_only_and_direct_cli_loads_repo(self):
        email_inventory_indexes_scenario.initialize()
        from tools.maintenance import prepare_email_inventory_indexes as tool

        with tempfile.TemporaryDirectory() as directory:
            source_root = self._source_root(directory)
            result = tool.run(source_root, apply=False)
            self.assertTrue(result["ok"])
            values = {
                "DATABASE_URL": email_inventory_indexes_scenario.database_url(),
                "TURB_DB_SCHEMA": self.schema,
            }
            with tool._target_environment(values) as effective:
                self.assertEqual(email_inventory_indexes_scenario.assert_readonly_connection(effective), "on")

            command = [
                sys.executable,
                str(Path(__file__).resolve().parents[2] / "tools/maintenance/prepare_email_inventory_indexes.py"),
                "--source-root",
                str(source_root),
            ]
            completed = subprocess.run(
                command,
                cwd=source_root,
                check=True,
                capture_output=True,
                text=True,
            )
            payload = json.loads(completed.stdout)
            self.assertTrue(payload["ok"])

    def test_online_gate_makes_startup_and_second_tool_fail_fast(self):
        email_inventory_indexes_scenario.initialize()
        email_inventory_indexes_scenario.clear_v2_marker()

        from tools.maintenance import prepare_email_inventory_indexes as tool

        with tempfile.TemporaryDirectory() as directory:
            source_root = self._source_root(directory)
            values = {
                "DATABASE_URL": email_inventory_indexes_scenario.database_url(),
                "TURB_DB_SCHEMA": self.schema,
            }
            with tool._target_environment(values) as effective:
                holder = email_inventory_indexes_scenario.hold_online_gate(effective)
                try:
                    with self.assertRaisesRegex(RuntimeError, "在线迁移进行中"):
                        email_inventory_indexes_scenario.ensure_startup_schema()
                    with self.assertRaisesRegex(tool.IndexPreparationError, "schema_migration_busy"):
                        tool.run(source_root, apply=True)
                finally:
                    email_inventory_indexes_scenario.release_online_gate(holder)

        observed_1 = email_inventory_indexes_scenario.online_gate_makes_startup_and_second_tool_fail_fast_database_5()

        self.assertIsNone(observed_1)

    def test_process_connection_values_override_bootstrap_file(self):
        email_inventory_indexes_scenario.initialize()
        current_url = email_inventory_indexes_scenario.database_url()
        parsed = urlsplit(current_url)
        file_url = urlunsplit((parsed.scheme, parsed.netloc, "/turb_dev", parsed.query, parsed.fragment))
        from tools.maintenance import prepare_email_inventory_indexes as tool

        with tempfile.TemporaryDirectory() as directory:
            source_root = self._source_root(directory, database_url=file_url, schema="missing_file_schema")
            with patch.dict(
                "os.environ",
                {
                    "DATABASE_URL": current_url,
                    "TURB_DB_SCHEMA": self.schema,
                    "TURB_ALLOW_PRODUCTION_DB": "0",
                },
                clear=False,
            ):
                result = tool.run(source_root, apply=False)
        self.assertTrue(result["ok"])
        self.assertEqual(result["schema"], self.schema)

    def test_bootstrap_interpolation_keeps_process_environment_values(self):
        from tools.maintenance import prepare_email_inventory_indexes as tool

        with tempfile.TemporaryDirectory() as directory:
            source_root = Path(directory)
            source_root.joinpath(".env").write_text(
                "REVIEW_SCHEMA_TARGET=test_file\n"
                "TURB_DB_SCHEMA=${REVIEW_SCHEMA_TARGET}\n",
                encoding="utf-8",
            )
            with patch.dict("os.environ", {"REVIEW_SCHEMA_TARGET": "test_process"}, clear=False):
                values = tool._bootstrap_values(source_root)
        self.assertEqual(values["TURB_DB_SCHEMA"], "test_process")
