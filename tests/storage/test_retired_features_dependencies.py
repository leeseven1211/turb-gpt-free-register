"""退役迁移对保留任务、批次与结算依赖的影响。"""

from __future__ import annotations
from tests.storage_support import retired_state_facts as retired_state

import json
import os
from unittest.mock import patch


from tests.storage.retired_features_support import RetiredFeaturesFixture
from tests.storage_support import retired_features_dependencies_legacy_facts1
from tests.storage_support import retired_features_dependencies_legacy_facts2


class RetiredFeaturesDependencyTests(RetiredFeaturesFixture):
    def test_bulk_cycles_legacy_rows_and_orphan_dependencies_are_precise(self):
        retired_features_dependencies_legacy_facts1.bulk_cycles_legacy_rows_and_orphan_dependencies_are_precise_statement_1()
        self.apply()
        for table in (
            "operation_batches",
            "operation_selections",
            "operation_batch_controls",
            "operation_batch_rounds",
            "operation_selection_targets",
            "operation_batch_target_rounds",
            "operation_batch_control_commands",
            "operation_batch_run_links",
            "operation_projection_outbox",
            "operation_task_dependencies",
            "account_action_tasks",
            "account_action_batches",
            "account_action_events",
        ):
            self.assertEqual(len(retired_state.kept_rows(table)), 1, table)
        self.assertEqual(
            retired_features_dependencies_legacy_facts1.bulk_cycles_legacy_rows_and_orphan_dependencies_are_precise_statement_2(),
            [{"action_key": "c2a"}],
        )

    def test_separate_operation_schema_keeps_foreign_permit_with_same_numeric_run_id(self):
        from tests.support_pg import drop_schema, temporary_schema_name

        operation_schema = temporary_schema_name("retired_operations")
        retired_state.create_operation_schema(operation_schema)
        self.addCleanup(lambda: drop_schema(operation_schema))
        retired_state.move_operation_tables(operation_schema)
        retired_features_dependencies_legacy_facts1.separate_operation_schema_keeps_foreign_permit_with_same_numeric_run_id_statement_4(
            (json.dumps({"settlement_ticket": {"operation_schema": "test_foreign_operation_domain"}}),)
        )
        with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": operation_schema}):
            self.apply()
        rows = retired_state.separate_operation_identities(operation_schema)
        self.assertEqual(rows, [{"id": 2}])
        self.assertEqual(
            {
                row["permit_id"]
                for row in retired_features_dependencies_legacy_facts1.separate_operation_schema_keeps_foreign_permit_with_same_numeric_run_id_statement_5()
            },
            {"keep", "foreign"},
        )

    def test_mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets(self):
        retired_features_dependencies_legacy_facts1.mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets_statement_6()
        manifest = {
            "version": 1,
            "batch_key": "mixed",
            "mode": "normalize",
            "entries": [
                {"proposal": {"run_id": "11", "run_uuid": "old-run", "task_uuid": "old-task"}},
                {"proposal": {"run_id": "12", "run_uuid": "keep-run", "task_uuid": "keep-task"}},
            ],
        }
        retired_features_dependencies_legacy_facts1.mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets_statement_7(
            (json.dumps(manifest),)
        )
        self.apply()
        rows = retired_features_dependencies_legacy_facts1.mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets_statement_8()
        self.assertEqual(len(rows), 1)
        self.assertEqual([entry["proposal"]["run_id"] for entry in rows[0]["manifest"]["entries"]], ["12"])
        self.assertNotEqual(rows[0]["manifest_hash"], "old-hash")
        for table in ("proxy_leases", "browser_traffic_summaries"):
            self.assertEqual(retired_state.kept_rows(table, identities=True), [{"id": 2}])

    def test_active_resource_and_unexpired_lease_block_terminal_run_cleanup(self):
        retired_features_dependencies_legacy_facts1.active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_9()
        retired_features_dependencies_legacy_facts1.active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_10()
        with self.assertRaisesRegex(RuntimeError, "retired_features_active"):
            self.apply()
        retired_features_dependencies_legacy_facts1.active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_11()
        retired_features_dependencies_legacy_facts1.active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_12()
        with self.assertRaisesRegex(RuntimeError, "retired_features_active"):
            self.apply()
        self.assertTrue(self.retired_log.exists())
        self.assertEqual(
            len(
                retired_features_dependencies_legacy_facts1.active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_13()
            ),
            2,
        )

    def test_bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator(self):
        retired_features_dependencies_legacy_facts2.bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_14()
        self.apply()
        rows = retired_features_dependencies_legacy_facts2.bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_15()
        self.assertEqual([row["id"] for row in rows], [701, 703])
        self.assertEqual(rows[0]["targets"], [2])
        self.assertEqual(rows[0]["input_targets"], [2])
        self.assertEqual([item["key"] for item in rows[0]["result"]["items"]], [2])
        self.assertEqual(rows[1]["targets"], [1, 2], "账号目标与任务数字相同仍须保留")
        self.assertEqual(
            retired_features_dependencies_legacy_facts2.bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_16(),
            [{"items": [{"key": 2, "status": "updated"}]}],
        )
        self.assertEqual(
            retired_features_dependencies_legacy_facts2.bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_17(),
            [{"id": 2}],
        )
        self.assertEqual(
            retired_features_dependencies_legacy_facts2.bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_18(),
            [{"id": 12}],
        )
