"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
from unittest.mock import patch
from core.bulk_operations import adapters, catalog
from core.storage import records
from core.storage.operations import store
from tests.storage_support import bulk_record_facts
from tests.storage_support import bulk_adapters_facts as facts
from tests.storage_support import bulk_adapters_work_facts as work_facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import bulk_claim_observation as claim_observation


class BulkAdapterStoreTestsPart1:
    def setUp(self):
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        bulk_record_facts.seed_accounts( [{"id": index, "email": f"bulk-{index}@example.test", "access_token": "isolated-test-value", "status": "success"} for index in range(1, 121)])
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch("core.runtime.capabilities.account_setup_unavailable", return_value=None))
        self.stack.enter_context(patch("core.accounts.operation_settings.completion_deployment_unavailable", return_value=None))
        self.stack.enter_context(patch("core.codex.operation_service._deployment_unavailable", return_value=None))
        self.stack.enter_context(patch("core.codex.operation_service._feature_ready", return_value=(True, "")))
        self.stack.enter_context(patch("core.accounts.liveness.service.deployment_unavailable", return_value=None))
        self.stack.enter_context(patch("core.operations.task_gateway.notify_dispatch"))

    def context(self, key):
        return {"operation_key": key, "batch_id": 900, "parameters": {}, "config_snapshot": {
            "config_snapshot_revision": 12, "auto_refresh_at_enabled": True, "countries": ["JP", "US"],
            "password_enabled": True, "plan_check_enabled": True, "twofa_enabled": True,
            "codex_enabled": True, "refresh_at_enabled": True, "password_driver": "protocol", "twofa_driver": "protocol",
        }}

    def targets(self, ids):
        return [{"target_round_id": index + 1000, "canonical_target_id": index, "account_id": index, "ordinal": index} for index in ids]

    def test_operations_create_exact_owned_queue_without_dispatch(self):
        for index, key in enumerate(catalog.BATCH_OPERATIONS, 1):
            with self.subTest(operation=key), claim_observation.submission_scope() as submission:
                claim_queries = submission.claim_projections
                receipt = submission.submit(self.targets([index]), self.context(key))[0]
                self.assertEqual(receipt["disposition"], "created")
                row = submission.owned_run(receipt["run_id"])
                self.assertEqual(row["task_id"], receipt["task_id"])
                self.assertEqual(row["last_run_id"], receipt["run_id"])
                self.assertEqual(row["account_id"], index)
                self.assertEqual(row["task_type"], key)
                self.assertEqual(row["task_status"], "queued")
                self.assertEqual(row["status"], "queued")
                self.assertEqual(row["data"]["bulk_target_round_id"], index + 1000)
                self.assertEqual(row["data"]["config_snapshot"]["config_snapshot_revision"], 12)
                if key in {"plan_check", "token_refresh"}:
                    stage = "plan_check" if key == "plan_check" else "live_check"
                    account = submission.account(index)
                    self.assertEqual(account[f"{stage}_status"], "queued")
                    self.assertFalse(account[f"{stage}_ok"])
                    self.assertEqual(account[f"{stage}_trigger"], "manual_bulk")
                    self.assertTrue(account[f"{stage}_queued_at"])
                    self.assertIsNone(account[f"{stage}_started_at"])
                    self.assertIsNone(account[f"{stage}_error"])
                    self.assertEqual(account["access_token"], "isolated-test-value")
                    if key == "token_refresh":
                        self.assertTrue(row["data"]["force_refresh"])
                        self.assertEqual(row["data"]["live_check_queued_at"], account["live_check_queued_at"])
                    self.assertEqual(len(claim_queries), 1)
                    projection = claim_queries[0]
                    self.assertNotIn("all_columns", projection["projection_features"])
                    self.assertEqual(projection["returned_columns"], ["id"])
                if key == "plan_check":
                    self.assertEqual(row["data"]["timezone_offset_min"], "-")
                if key == "password_setup":
                    self.assertEqual(row["source_system"], "webui_runtime")

    def test_busy_account_is_blocker_not_owned(self):
        prior = store.create_runtime_task(task_type="plan_check", account_id=1, email="bulk-1@example.test")
        with work_facts.transaction_1():
            receipt = work_facts.busy_account_is_blocker_not_owned_work_1(self.targets([1]), self.context("codex_retry"))[0]
        self.assertEqual(receipt["disposition"], "waiting_account")
        self.assertEqual(receipt["blocker_run_id"], prior["run"]["id"])
        self.assertIsNone(receipt["task_id"])

    def test_narrow_preflight_matches_execution_qualification_without_loading_credentials(self):
        bulk_record_facts.update_account( 2, {"account_status": "deactivated"})
        bulk_record_facts.update_account( 3, {"access_token": ""})
        store.create_runtime_task(task_type="plan_check", account_id=4, email="bulk-4@example.test")
        targets = self.targets([1, 2, 3, 4, 999999])
        context = self.context("plan_check")
        context["config_snapshot"]["auto_refresh_at_enabled"] = False
        with store._connect() as conn:
            expected = adapters.prepare_many(targets, context=context, conn=conn)
            with patch.object(records, "list_rows", side_effect=AssertionError("预检不能读取完整账号/任务材料")):
                actual = adapters.prepare_many(targets, context=context, conn=conn, preflight_only=True)
        keys = ("disposition", "reason_code", "blocker_run_id")
        self.assertEqual([[row.get(key) for key in keys] for row in expected],
                         [[row.get(key) for key in keys] for row in actual])
        self.assertNotIn("isolated-test-value", str(actual))

    def test_hundred_plan_targets_have_bounded_domain_sql(self):
        from psycopg import Cursor
        statements = []
        original = Cursor.execute
        def measured(cursor, query, params=None, **kwargs):
            statements.append(str(query))
            return original(cursor, query, params, **kwargs)
        with patch.object(Cursor, "execute", measured), work_facts.transaction_1():
            receipt = work_facts.hundred_plan_targets_have_bounded_domain_sql_work_3(self.targets(range(1, 101)), self.context("plan_check"))
        self.assertEqual(len(receipt), 100)
        self.assertEqual({item["disposition"] for item in receipt}, {"created"})
        self.assertLessEqual(len(statements), 12)

    def test_transaction_rollback_removes_run_and_account_queue(self):
        with self.assertRaisesRegex(RuntimeError, "rollback"):
            with store._connect() as conn:
                adapters.submit_chunk(conn, self.targets([1]), self.context("plan_check"))
                raise RuntimeError("rollback")
        with facts.scope_1():
            observed_1 = facts.transaction_rollback_removes_run_and_account_queue_facts_1()
            self.assertEqual(observed_1["n"], 0)
        self.assertNotEqual(bulk_record_facts.snapshot_account( 1).get("plan_check_status"), "queued")
