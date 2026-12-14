"""用实际任务中心表和冻结触发器验证退役迁移。"""

from __future__ import annotations
from tests.storage_support import retired_bulk_probes as probes

import os
from unittest.mock import patch


from tests.support_pg import PostgresTestCase
from tests.storage_support import retired_features_real_bulk_transaction_facts1
from tests.storage_support import retired_features_real_bulk_legacy_facts1
from tests.storage_support import retired_features_real_bulk_legacy_facts2
from tests.storage_support import retired_features_real_bulk_transaction_facts1_more


class RetiredFeaturesRealBulkTests(PostgresTestCase):
    def setUp(self):
        from core.storage.operations import bulk_schema, schema

        self.environment = patch.dict(
            os.environ,
            {
                "OPERATION_TASK_DB_SCHEMA": self.schema,
                "ACCOUNT_TASK_DB_SCHEMA": self.schema,
                "TURB_LEGACY_LOG_ROOTS": "[]",
            },
        )
        self.environment.start()
        self.addCleanup(self.environment.stop)
        schema.reset_ready()
        bulk_schema._READY_KEY = ""
        bulk_schema.init()
        retired_features_real_bulk_legacy_facts1.setUp_statement_1()

    def real_frozen_fixture(self):
        retired_features_real_bulk_legacy_facts1.real_frozen_fixture_statement_2()

    def test_real_frozen_selection_migration_preserves_keep_targets_and_restores_guard(self):
        from psycopg.errors import CheckViolation

        self.real_frozen_fixture()
        before = retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_3()
        with self.assertRaises(CheckViolation):
            retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_5()
        retired_features_real_bulk_transaction_facts1_more.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_facts_1()
        after = retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_4()
        self.assertEqual(after[0], before[0], "完全无关的保留目标必须逐字段不变")
        expected_cross = {**before[1], "canonical_target_id": None, "source_target_round_id": None}
        self.assertEqual(after[1], expected_cross, "保留证据只解除已删除引用")
        self.assertEqual(
            retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_6(),
            [{"id": 2}],
        )
        self.assertEqual(
            retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_7(),
            [{"id": 202}],
        )
        self.assertEqual(
            retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_8(),
            [{"tgenabled": "O"}],
        )
        with self.assertRaises(CheckViolation):
            retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_9()
        retired_features_real_bulk_transaction_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_facts_1()
        self.assertEqual(
            retired_features_real_bulk_legacy_facts1.real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_10(),
            after,
        )

    def test_three_bulk_producer_payload_hashes_allow_original_idempotency_reuse(self):
        from core.operations.action_service import _team_bulk_payload_hash
        from core.operations.bulk_mutation_worker import _digest
        from core.storage.operations import bulk_mutations as commands

        retired_features_real_bulk_legacy_facts1.three_bulk_producer_payload_hashes_allow_original_idempotency_reuse_statement_11()
        commands.init()
        producers = [
            (
                "operation_terminate",
                {},
                [1, 2, 10],
                [2, 10],
                _digest({"operation": "operation_terminate", "targets": [2, 10], "parameters": {}}),
            ),
            (
                "task_center_team_retry",
                {"action": "retry"},
                [1, 10, 2],
                [10, 2],
                _team_bulk_payload_hash("retry", [10, 2]),
            ),
            (
                "task_diagnostic_correct",
                {"manifest_id": "kept-manifest"},
                [11, 12, 100],
                [12, 100],
                _digest(
                    {
                        "operation": "task_diagnostic_correct",
                        "targets": [100, 12],
                        "parameters": {"manifest_id": "kept-manifest"},
                    }
                ),
            ),
        ]
        for operation, parameters, original, kept, expected_hash in producers:
            retired_features_real_bulk_transaction_facts1_more.three_bulk_producer_payload_hashes_allow_original_idempotency_reuse_facts_3(
                operation, original, parameters
            )
        retired_features_real_bulk_transaction_facts1_more.three_bulk_producer_payload_hashes_allow_original_idempotency_reuse_facts_2()
        for operation, parameters, original, kept, expected_hash in producers:
            with self.subTest(operation=operation):
                command, reused = probes.create_kept_command(operation, expected_hash, kept, parameters)
                self.assertTrue(reused)
                self.assertEqual(command["targets"], kept)

    def test_all_migration_target_schemas_are_guarded_before_metadata_reads(self):
        for key in ("OPERATION_TASK_DB_SCHEMA", "ACCOUNT_TASK_DB_SCHEMA"):
            for unsafe in ("public", "other_business"):
                with self.subTest(key=key, unsafe=unsafe), patch.dict(os.environ, {key: unsafe}):
                    with patch(
                        "core.storage.retired_features._Cleanup", side_effect=AssertionError("禁止读取目标元数据")
                    ):
                        with self.assertRaisesRegex(RuntimeError, "retired_features_unsafe_test_schema"):
                            probes.run_retirement()

    def test_precise_trigger_maintenance_restores_disabled_replica_and_always_modes(self):
        from tests.support_pg import truncate_schema

        for state, instruction in (("D", "DISABLE"), ("R", "ENABLE REPLICA"), ("A", "ENABLE ALWAYS")):
            with self.subTest(state=state):
                self.real_frozen_fixture()
                probes.trigger_mode(state)
                retired_features_real_bulk_transaction_facts1.precise_trigger_maintenance_restores_disabled_replica_and_always_modes_facts_2()
                self.assertEqual(
                    retired_features_real_bulk_legacy_facts1.precise_trigger_maintenance_restores_disabled_replica_and_always_modes_statement_12(),
                    [{"tgenabled": state}],
                )
                truncate_schema(self.schema)

    def test_precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state(self):
        from core.storage.retired_features import _Cleanup

        self.real_frozen_fixture()
        before = retired_features_real_bulk_legacy_facts1.precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_statement_13()
        injected = probes.InjectedCleanupFailure()
        with patch.object(_Cleanup, "run", injected):
            with self.assertRaisesRegex(RuntimeError, "精准维护注入失败"):
                retired_features_real_bulk_transaction_facts1.precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_facts_3()
        self.assertEqual(
            retired_features_real_bulk_legacy_facts1.precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_statement_14(),
            before,
        )
        self.assertEqual(
            retired_features_real_bulk_legacy_facts2.precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_statement_15(),
            [{"tgenabled": "O"}],
        )

    def test_foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks(self):
        from core.storage.operations import bulk_mutations as commands

        expected = {
            "idx_operation_tasks_parent": ("operation_tasks", "parent_task_id"),
            "idx_operation_tasks_root": ("operation_tasks", "root_task_id"),
            "idx_run_link_task": ("operation_batch_run_links", "task_id"),
            "idx_projection_task": ("operation_projection_outbox", "task_id"),
            "idx_bulk_mutation_commands_task": ("operation_bulk_mutation_commands", "task_id"),
        }
        commands.init()

        def assert_indexes():
            rows = retired_features_real_bulk_legacy_facts2.foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_18(
                (self.schema, list(expected))
            )
            self.assertEqual({row["index_name"] for row in rows}, set(expected))
            for row in rows:
                self.assertEqual((row["table_name"], row["leading_column"]), expected[row["index_name"]])
                self.assertTrue(row["indisvalid"] and row["indisready"])
                self.assertIsNone(row["predicate"], "完整索引覆盖任意非空外键值")

        assert_indexes()
        for name in expected:
            probes.remove_foreign_index(name)
        self.real_frozen_fixture()
        keep_tasks = retired_features_real_bulk_legacy_facts2.foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_16()
        keep_runs = retired_features_real_bulk_legacy_facts2.foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_17()
        retired_features_real_bulk_transaction_facts1_more.foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_facts_4()
        assert_indexes()
        retired_features_real_bulk_transaction_facts1.foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_facts_4()
        assert_indexes()
        self.assertEqual(
            retired_features_real_bulk_legacy_facts2.foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_19(),
            keep_tasks,
        )
        self.assertEqual(
            retired_features_real_bulk_legacy_facts2.foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_20(),
            keep_runs,
        )
