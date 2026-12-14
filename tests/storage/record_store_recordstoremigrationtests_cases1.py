"""RecordStoreMigrationTests 的分组测试；原测试类保留收集身份和生命周期。"""

import threading
from unittest.mock import patch
from core.storage import records as rs
from tests.storage_support import record_transaction_probes as probes
from tests.storage_support import record_store_scenario
from tests.storage_support import record_store_row_facts1
from tests.storage_support import record_store_database_facts1
from tests.storage_support import record_store_transaction_facts1
from tests.storage_support import record_store_recordstoremigrationtests_cases1_transaction_facts1


class RecordStoreMigrationTestsCases1:
    def test_new_process_reuses_completed_migration_without_schema_lock(self):
        record_store_row_facts1.new_process_reuses_completed_migration_without_schema_lock_init_13()
        with (
            patch.object(rs, "_READY_KEY", ""),
            patch.object(rs, "advisory_xact_lock", wraps=rs.advisory_xact_lock) as schema_lock,
            patch.object(rs, "_sync_identity_cursor", wraps=rs._sync_identity_cursor) as repair,
        ):
            record_store_row_facts1.new_process_reuses_completed_migration_without_schema_lock_init_14()
            schema_lock.assert_not_called()
            repair.assert_not_called()

    def test_migration_failure_leaves_no_completed_version(self):
        rs.reset_ready()
        with patch.object(rs, "_sync_identity_cursor", side_effect=RuntimeError("模拟序列修复中断")):
            with self.assertRaisesRegex(RuntimeError, "模拟序列修复中断"):
                record_store_row_facts1.migration_failure_leaves_no_completed_version_init_16()

        with (
            patch.object(rs, "_FORCE_SCHEMA_CHECK", False),
            patch.object(rs, "advisory_xact_lock", wraps=rs.advisory_xact_lock) as schema_lock,
            patch.object(rs, "_sync_identity_cursor", wraps=rs._sync_identity_cursor) as repair,
        ):
            record_store_row_facts1.migration_failure_leaves_no_completed_version_init_15()
            schema_lock.assert_called_once()
            self.assertEqual(repair.call_count, len(rs.ALL_TABLES))

    def test_second_initializer_rechecks_version_after_waiting_for_schema_lock(self):
        record_store_row_facts1.second_initializer_rechecks_version_after_waiting_for_schema_lock_init_17()
        with (
            patch.object(rs, "_READY_KEY", ""),
            patch.object(rs, "_SCHEMA_VERSION", rs._SCHEMA_VERSION + 1),
            patch.object(rs, "_apply_record_schema", wraps=rs._apply_record_schema) as migrate,
            patch.object(
                rs.postgres_store,
                "ensure_collection_schema",
                wraps=rs.postgres_store.ensure_collection_schema,
            ) as ensure_collection,
            probes.schema_version_owner(self.schema) as first,
        ):
            reached_lock = threading.Event()
            errors = []

            def init_in_second_connection():
                try:
                    record_store_row_facts1.second_initializer_rechecks_version_after_waiting_for_schema_lock_init_18()
                except Exception as exc:
                    errors.append(exc)

            with patch.object(rs, "advisory_xact_lock", side_effect=probes.SchemaLockSignal(reached_lock)):
                second = threading.Thread(target=init_in_second_connection)
                second.start()
                try:
                    self.assertTrue(reached_lock.wait(timeout=10))
                finally:
                    first.publish_version()
                    second.join(timeout=10)

            self.assertFalse(second.is_alive())
            self.assertEqual(errors, [])
            migrate.assert_not_called()
            ensure_collection.assert_not_called()

    def test_v3_backfill_failure_rolls_back_projection_and_keeps_older_versions(self):
        from core.storage.accounts import promotion_offers

        record_store_row_facts1.v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_init_19()
        account_id = record_store_recordstoremigrationtests_cases1_transaction_facts1.v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_facts_1()

        reject_backfill = probes.RejectPromotionBackfill()

        rs.reset_ready()
        from psycopg.errors import CheckViolation

        with patch.object(promotion_offers, "_create_sync_trigger", side_effect=reject_backfill):
            with self.assertRaises(CheckViolation):
                record_store_row_facts1.v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_init_21()

        observed_1, observed_2 = (
            record_store_transaction_facts1.v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_facts_1()
        )
        self.assertEqual(observed_1, [1, 2])
        self.assertIsNone(observed_2)

        record_store_row_facts1.v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_init_20()
        observed_1, observed_2 = (
            record_store_database_facts1.v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_facts_2(
                account_id
            )
        )
        self.assertTrue(observed_1)
        self.assertEqual(observed_2, "free_trial")

    def test_registration_jobs_have_normalized_email_index(self):
        record_store_row_facts1.registration_jobs_have_normalized_email_index_init_22()
        definition = record_store_scenario.registration_jobs_have_normalized_email_index_database_2(self.schema)
        self.assertIsNotNone(definition)
        self.assertIn("lower(btrim(email)), id DESC", definition["indexdef"])

    def test_v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index(self):
        record_store_row_facts1.v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_init_23()
        account_id, job_id = (
            record_store_transaction_facts1.v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_facts_2()
        )

        with (
            patch.object(rs, "_READY_KEY", ""),
            patch.object(rs, "_apply_record_schema", wraps=rs._apply_record_schema) as apply_v1,
        ):
            record_store_row_facts1.v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_init_24()
        apply_v1.assert_not_called()

        observed_1, observed_2, observed_3, observed_4 = (
            record_store_database_facts1.v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_facts_3(
                account_id, self.schema, job_id
            )
        )
        self.assertTrue(observed_1)
        self.assertEqual(observed_2, (True, "JP", "历史用户", "历史备注", True))
        self.assertEqual(observed_3, ("partial_success", "protocol_oss_2"))
        self.assertIsNotNone(observed_4)

    def test_v5_upgrades_existing_v4_tables_with_job_attempt_index(self):
        record_store_row_facts1.v5_upgrades_existing_v4_tables_with_job_attempt_index_init_25()
        record_store_database_facts1.v5_upgrades_existing_v4_tables_with_job_attempt_index_facts_4()

        with (
            patch.object(rs, "_READY_KEY", ""),
            patch.object(rs, "_apply_record_schema", wraps=rs._apply_record_schema) as apply_v1,
            patch.object(rs, "_ensure_ui_query_columns", wraps=rs._ensure_ui_query_columns) as apply_v4,
        ):
            record_store_row_facts1.v5_upgrades_existing_v4_tables_with_job_attempt_index_init_26()
        apply_v1.assert_not_called()
        apply_v4.assert_not_called()

        observed_1, observed_2 = record_store_scenario.v5_upgrades_existing_v4_tables_with_job_attempt_index_database_8(
            self.schema
        )
        self.assertTrue(observed_1)
        self.assertIsNotNone(observed_2)
