"""退役功能启动、精准清理与提交后文件处理回归。"""

from __future__ import annotations
from tests.storage_support import storage_patch_observations as observations
from tests.storage_support import storage_regression_hooks as hooks
from tests.storage_support.storage_query_capture import QueryCounter
from tests.storage_support import retired_state_facts as retired_state

import json
import os
from pathlib import Path
from unittest.mock import patch


from tests.support_pg import PostgresTestCase
from tests.storage.retired_features_support import RetiredFeaturesFixture
from tests.storage_support import retired_features_database_facts1
from tests.storage_support import retired_features_legacy_facts1
from tests.storage_support import retired_features_legacy_facts2
from tests.storage_support import retired_features_transaction_facts1


class RetiredFeaturesTests(RetiredFeaturesFixture):
    def test_precise_cleanup_keeps_other_business_and_account_facts(self):
        self.apply()
        self.assertEqual(
            retired_features_legacy_facts1.precise_cleanup_keeps_other_business_and_account_facts_statement_1(),
            [{"id": 2}],
        )
        for table in (
            "operation_runs",
            "operation_diagnostic_revisions",
            "operation_diagnostic_manifests",
            "operation_settlement_receipts",
            "operation_settlement_cleanup",
            "operation_events",
            "account_operation_leases",
            "operation_resources",
        ):
            self.assertEqual(len(retired_state.kept_rows(table)), 1, table)
        self.assertEqual(
            retired_features_legacy_facts1.precise_cleanup_keeps_other_business_and_account_facts_statement_2(),
            [{"permit_id": "keep"}],
        )
        self.assertEqual(
            retired_features_legacy_facts1.precise_cleanup_keeps_other_business_and_account_facts_statement_3(),
            [{"key": "KEEP_KEY"}],
        )
        self.assertEqual(
            retired_features_legacy_facts1.precise_cleanup_keeps_other_business_and_account_facts_statement_4(),
            [{"key": "KEEP_KEY"}],
        )
        account = retired_features_legacy_facts1.precise_cleanup_keeps_other_business_and_account_facts_statement_5()[0]
        self.assertEqual(account["access_token"], "keep-token")
        self.assertEqual(account["current_plan_type"], "plus")
        self.assertEqual(account["data"], {"team_id": 7, "plan_check_ok": True})
        self.assertNotIn("extract_link_status", account)
        self.assertEqual(
            retired_features_legacy_facts1.precise_cleanup_keeps_other_business_and_account_facts_statement_6(
                (f"{self.schema}.extract_link_provider_jobs",)
            ),
            [{"table": None}],
        )
        self.assertTrue(self.retired_log.exists(), "数据库提交前后均须由独立文件清理入口处理")
        self.migration().drain_pending_logs()
        self.assertFalse(self.retired_log.exists())
        self.assertTrue(self.keep_log.exists())
        self.apply()
        self.migration().drain_pending_logs()

    def test_nonterminal_task_refuses_and_rolls_back_without_unlink(self):
        retired_features_legacy_facts1.nonterminal_task_refuses_and_rolls_back_without_unlink_statement_7()
        with self.assertRaisesRegex(RuntimeError, "retired_features_active"):
            self.apply()
        self.assertEqual(
            len(retired_features_legacy_facts1.nonterminal_task_refuses_and_rolls_back_without_unlink_statement_8()), 2
        )
        self.assertTrue(self.retired_log.exists())

    def test_failed_transaction_does_not_schedule_or_delete_files(self):
        with self.assertRaisesRegex(RuntimeError, "回滚"):
            retired_features_transaction_facts1.failed_transaction_does_not_schedule_or_delete_files_facts_1()
        self.assertTrue(self.retired_log.exists())
        self.assertEqual(
            len(retired_features_legacy_facts1.failed_transaction_does_not_schedule_or_delete_files_statement_9()), 2
        )
        self.migration().drain_pending_logs()
        self.assertTrue(self.retired_log.exists())

    def test_outside_root_rejected_before_database_deletion(self):
        outside = self.root.parent / (self.root.name + "-outside.jsonl")
        outside.write_text("越界日志", encoding="utf-8")
        self.addCleanup(lambda: outside.unlink(missing_ok=True))
        retired_features_legacy_facts1.outside_root_rejected_before_database_deletion_statement_10((str(outside),))
        with self.assertRaisesRegex(ValueError, "retired_features_log_outside_roots"):
            self.apply()
        self.assertTrue(outside.exists())
        self.assertEqual(
            len(retired_features_legacy_facts1.outside_root_rejected_before_database_deletion_statement_11()), 2
        )

    def test_file_failure_is_retryable_with_persistent_manifest(self):
        self.apply()
        with patch.object(Path, "unlink", side_effect=PermissionError("不可删除")):
            with self.assertRaisesRegex(RuntimeError, "retired_features_log_unlink_failed"):
                self.migration().drain_pending_logs()
        self.assertEqual(
            len(retired_features_legacy_facts1.file_failure_is_retryable_with_persistent_manifest_statement_13()), 1
        )
        self.migration().drain_pending_logs()
        self.assertFalse(self.retired_log.exists())
        self.assertEqual(
            retired_features_legacy_facts1.file_failure_is_retryable_with_persistent_manifest_statement_12(), []
        )

    def test_shared_log_reference_is_kept(self):
        retired_features_legacy_facts1.shared_log_reference_is_kept_statement_14((str(self.retired_log),))
        self.apply()
        self.migration().drain_pending_logs()
        self.assertTrue(self.retired_log.exists(), "保留任务共用的日志必须保留")

    def test_generated_columns_are_physically_removed(self):
        retired_features_legacy_facts1.generated_columns_are_physically_removed_statement_15()
        self.apply()
        columns = retired_features_legacy_facts1.generated_columns_are_physically_removed_statement_16((self.schema,))
        self.assertNotIn("task_extract_dummy", {row["column_name"] for row in columns})

    def test_bootstrap_cleanup_waits_for_commit_and_preserves_other_bytes_and_mode(self):
        bootstrap = self.root / "bootstrap.env"
        before = b"# keep\r\nKEEP='a'  # tail\r\n\r\nexport CLOAK_USER_DATA_DIR=\"old\r\nvalue\"\r\nOTHER=still\r\nEXTRACT_LINK_OLD='removed'\r\n"
        expected = b"# keep\r\nKEEP='a'  # tail\r\n\r\nOTHER=still\r\n"
        bootstrap.write_bytes(before)
        bootstrap.chmod(0o640)
        with patch.dict(os.environ, {"TURB_BOOTSTRAP_ENV_FILE": str(bootstrap)}):
            self.apply()
            self.assertEqual(bootstrap.read_bytes(), before)
            with patch("os.replace", side_effect=PermissionError("只读")):
                with self.assertRaisesRegex(RuntimeError, "retired_features_bootstrap_cleanup_failed"):
                    self.migration().drain_pending_files()
            self.assertEqual(bootstrap.read_bytes(), before)
            self.assertEqual(
                len(
                    retired_features_legacy_facts1.bootstrap_cleanup_waits_for_commit_and_preserves_other_bytes_and_mode_statement_18()
                ),
                1,
            )
            self.migration().drain_pending_files()
            self.assertEqual(bootstrap.read_bytes(), expected)
            self.assertEqual(bootstrap.stat().st_mode & 0o777, 0o640)
            self.assertEqual(
                retired_features_legacy_facts1.bootstrap_cleanup_waits_for_commit_and_preserves_other_bytes_and_mode_statement_17(),
                [],
            )

    def test_legacy_account_collection_and_worker_components_are_precise(self):
        retired_features_legacy_facts1.legacy_account_collection_and_worker_components_are_precise_statement_19()
        self.apply()
        payload = (
            retired_features_legacy_facts2.legacy_account_collection_and_worker_components_are_precise_statement_20()[
                0
            ]["payload"]
        )
        self.assertEqual(payload, [{"email": "kept@example.invalid", "password": "keep", "data": {"team_id": 7}}])
        self.assertEqual(
            retired_features_legacy_facts2.legacy_account_collection_and_worker_components_are_precise_statement_21()[
                0
            ]["payload"],
            [{"extract_link_url": "must-keep"}],
        )
        self.assertEqual(
            retired_features_legacy_facts2.legacy_account_collection_and_worker_components_are_precise_statement_22()[
                0
            ]["status"],
            {"components": {"registration_executor": {"alive": True}}, "worker_pid": 42},
        )

    def test_hundred_log_candidates_preserve_shared_paths_with_fixed_query_count(self):
        retired_features_legacy_facts2.hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_23()
        normalized_directory = self.root / "normalize"
        normalized_directory.mkdir()
        canonical_shared = self.root / "canonical-shared.jsonl"
        raw_shared = self.root / "raw-shared.jsonl"
        canonical_shared.write_text("保留规范路径引用", encoding="utf-8")
        raw_shared.write_text("保留原始路径引用", encoding="utf-8")
        raw_canonical_alias = str(normalized_directory / ".." / canonical_shared.name)
        retired_features_legacy_facts2.hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_24(
            (str(canonical_shared.resolve()),)
        )
        retired_features_legacy_facts2.hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_25(
            (str(raw_shared),)
        )
        retired_features_legacy_facts2.hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_26()
        counts = []

        class DiscardProbe(Exception):
            pass

        for count in (3, 100):
            rows = []
            for index in range(count):
                path = (
                    raw_canonical_alias
                    if index == 0
                    else str(raw_shared)
                    if index == 1
                    else str(self.root / f"candidate-{index}.jsonl")
                )
                rows.append({"id": 1000 + index, "run_uuid": f"candidate-{index}", "log_file": path})
            retired_features_legacy_facts2.hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_27()
            retired_features_legacy_facts2.hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_28(
                (json.dumps(rows),)
            )
            with self.subTest(candidates=count), QueryCounter() as measured:
                try:
                    with (
                        retired_features_database_facts1.hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_facts_1(
                            self.root, self.schema, count
                        ) as queued
                    ):
                        self.assertEqual(
                            queued,
                            {str((self.root / f"candidate-{index}.jsonl").resolve()) for index in range(2, count)},
                        )
                        raise DiscardProbe()
                except DiscardProbe:
                    pass
            statements = measured.queries
            counts.append(len(statements))
            shared_queries = [
                statement
                for statement in statements
                if "log_file" in statement
                and "NOT (" in statement
                and ("operation_runs" in statement or "account_action_tasks" in statement)
            ]
            self.assertLessEqual(len(shared_queries), 2, "两个源表各查询一次共享引用")
        print(f"退役日志候选SQL：3个={counts[0]}条，100个={counts[1]}条；共享引用各源表最多1次")
        self.assertLessEqual(counts[1], counts[0] + 2, f"3个候选执行{counts[0]}条SQL，100个候选执行{counts[1]}条SQL")
        self.assertTrue(canonical_shared.exists())
        self.assertTrue(raw_shared.exists())


class RetiredFeaturesStartupTests(PostgresTestCase):
    def test_new_schema_and_already_migrated_schema_initialize_normally(self):
        from core.storage import records
        from core.storage.operations import schema

        with patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema, "ACCOUNT_TASK_DB_SCHEMA": self.schema}):
            records.reset_ready()
            hooks.warm_record_store()
            with (
                patch.object(records, "_READY_KEY", ""),
                observations.retirement() as retire,
            ):
                hooks.warm_record_store()
                retire.assert_not_called()
            schema.reset_ready()
            schema.init_operation_schema()
            observed_1, observed_2 = (
                retired_features_database_facts1.new_schema_and_already_migrated_schema_initialize_normally_facts_2(
                    self.schema
                )
            )
            self.assertEqual(observed_1, list(range(1, records._SCHEMA_VERSION + 1)))
            self.assertIsNone(observed_2)
