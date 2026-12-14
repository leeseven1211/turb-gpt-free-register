"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
from unittest.mock import patch
from tests.storage_support import bulk_record_facts
from tests.storage_support import native_retry_collection_scenario
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import native_retry_transactions as tx, native_retry_mutations as mutations
from tests.storage_support import native_retry_observation as observation


class NativeRetryCollectionTestsPart1:
    def setUp(self):
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        bulk_record_facts.seed_accounts( [
            {"id": index, "email": f"native-retry-{index}@example.test",
             "access_token": "isolated-at", "status": "success"}
            for index in range(1, 101)
        ])
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for name, value in (
            ("core.runtime.capabilities.account_setup_unavailable", None),
            ("core.accounts.operation_settings.completion_deployment_unavailable", None),
            ("core.codex.operation_service._deployment_unavailable", None),
            ("core.codex.operation_service._feature_ready", (True, "")),
            ("core.accounts.liveness.service.deployment_unavailable", None),
            ("core.operations.task_gateway.notify_dispatch", None),
        ):
            self.stack.enter_context(patch(name, return_value=value))

    def context(self, key):
        return {"operation_key": key, "batch_id": 900, "parameters": {},
                "config_snapshot": {"config_snapshot_revision": 12, "countries": ["JP"],
                    "auto_refresh_at_enabled": True, "password_enabled": True,
                    "plan_check_enabled": True, "twofa_enabled": True, "codex_enabled": True,
                    "refresh_at_enabled": True, "password_driver": "protocol", "twofa_driver": "protocol"}}

    def task_row(self, task_id):
        return native_retry_collection_scenario.task_row_database_1(task_id)

    def ready_retries(self, key, count=100):
        targets = [{"target_round_id": 1000 + index, "account_id": index}
                   for index in range(1, count + 1)]
        with tx.scope():
            originals = tx.submit(targets, self.context(key))
            self.assertEqual({row["disposition"] for row in originals}, {"created"})
            mutations.fail_original_attempts(count)
        retries = [{**target, "target_round_id": target["target_round_id"] + 10000,
                    "source_task_id": original["task_id"], "source_run_id_snapshot": original["run_id"]}
                   for target, original in zip(targets, originals, strict=True)]
        return originals, retries

    def test_compatibility_default_claim_guards_and_rolls_back_plan_and_refresh(self):
        for key, stage, busy_reason in (
            ("plan_check", "plan_check", "plan_check_busy"),
            ("token_refresh", "live_check", "live_check_busy"),
        ):
            originals, targets = self.ready_retries(key, count=2)
            with tx.scope():
                busy_at = "2099-01-01T00:00:00"
                tx.busy_account(2, stage, busy_at)
                specs = tx.retry_specs(targets)
                for kwargs in ({}, {"claim_stage": None}):
                    with self.subTest(operation=key, claim_callback=kwargs):
                        with self.assertRaisesRegex(RuntimeError, "模拟重跑事务失败"), tx.savepoint():
                            receipts = tx.retry_native(specs, key, explicit_none=bool(kwargs))
                            created, waiting = (receipts[target["target_round_id"]] for target in targets)
                            self.assertEqual("created", created["disposition"])
                            self.assertEqual("waiting_account", waiting["disposition"])
                            self.assertEqual(busy_reason, waiting["reason_code"])
                            self.assertIsNone(waiting["run_id"])
                            account = tx.account(1)
                            self.assertEqual("queued", account[f"{stage}_status"])
                            self.assertEqual("manual_bulk", account[f"{stage}_trigger"])
                            self.assertIsNone(account[f"{stage}_http_status"])

                            run_data = tx.run_data(created['run_id'])
                            if key == "token_refresh":
                                self.assertEqual(account["live_check_queued_at"], run_data["live_check_queued_at"])
                            raise RuntimeError("模拟重跑事务失败")
                        account = tx.account(1)
                        self.assertEqual("failed", account[f"{stage}_status"])
                        self.assertEqual(503, account[f"{stage}_http_status"])
                        blocked = tx.account(2)
                        self.assertEqual(busy_at, blocked[f"{stage}_queued_at"])

                        self.assertEqual(0, tx.retry_run_count())

                        self.assertEqual([item["run_id"] for item in originals],
                                         tx.current_run_ids([item['task_id'] for item in originals]))

    def test_hundred_retry_targets_keep_task_identity_with_bounded_sql(self):
        for key in ("plan_check", "token_refresh", "password_setup", "twofa_setup", "account_completion", "codex_retry"):
            with self.subTest(operation=key):
                # 上一子用例只保留历史，不允许干扰本次资格判断。
                with tx.scope():
                    mutations.reset_historical_eligibility()
                originals, targets = self.ready_retries(key)
                context = self.context(key)
                context["config_snapshot"]["config_snapshot_revision"] = 99


                with tx.scope():
                    with observation.measure() as metrics:
                        receipts = tx.submit(targets, context)
                    self.assertEqual({row["disposition"] for row in receipts}, {"created"})
                    self.assertEqual([row["task_id"] for row in receipts],
                                     [row["task_id"] for row in originals])
                    self.assertLessEqual(metrics.statement_count, 16, f"{key}: {metrics.statement_count} SQL")
                    rows = tx.latest_attempt_facts([row["task_id"] for row in originals])
                    self.assertEqual(tx.queued_event_count([row["run_id"] for row in receipts]), 100)
                    for index, row in enumerate(rows, 1):
                        self.assertEqual(row["run_no"], 2)
                        self.assertEqual(row["status"], "queued")
                        self.assertIsNone(row["error_code"])
                        self.assertEqual(row["data"]["bulk_target_round_id"], index + 11000)
                        self.assertEqual(row["task_data"]["bulk_target_round_id"], index + 1000)
                        self.assertEqual(row["data"]["config_snapshot"]["config_snapshot_revision"], 99)
                        self.assertEqual(row["previous_data"]["config_snapshot"]["config_snapshot_revision"], 12)
                        self.assertEqual(row["data"]["previous_only"], "preserved")
                        self.assertEqual(row["data"]["task_only"], "preserved")
                        self.assertNotIn("remote_intent", row["data"])
                        self.assertNotIn("remote_receipt", row["data"])
                        if key in {"plan_check", "token_refresh"}:
                            stage = "plan_check" if key == "plan_check" else "live_check"
                            account = tx.account(index)
                            self.assertEqual(account[f"{stage}_status"], "queued")
                            self.assertEqual(account[f"{stage}_trigger"], "manual_bulk")
                            self.assertIsNone(account[f"{stage}_http_status"])
                            if key == "token_refresh":
                                self.assertEqual(account["live_check_queued_at"],
                                                 row["data"]["live_check_queued_at"])

    def test_rejected_task_does_not_leave_stage_claim_or_new_run(self):
        originals, targets = self.ready_retries("plan_check", count=3)
        with tx.scope():
            mutations.reject_task(originals[1]["task_id"])
            tx.busy_account(3, "plan_check", "2099-01-01T00:00:00")
            receipts = tx.submit(targets, self.context("plan_check"))
            self.assertEqual([row["disposition"] for row in receipts],
                             ["created", "not_executed", "waiting_account"])
            self.assertEqual(receipts[1]["reason_code"], "operation_precondition_changed")
            self.assertEqual(receipts[2]["reason_code"], "plan_check_busy")
            self.assertEqual(tx.account(2)["plan_check_status"], "failed")

            self.assertEqual(tx.retry_task_generations(), [{"task_id": originals[0]["task_id"], "run_no": 2}])

    def test_event_insert_failure_rolls_back_run_task_and_account_projection(self):
        originals, targets = self.ready_retries("token_refresh", count=3)


        with self.assertRaisesRegex(RuntimeError, "isolated event failure"):
            with tx.scope(), observation.fail_queued_event():
                tx.submit(targets, self.context("token_refresh"))
        with tx.scope():

            self.assertEqual(tx.run_count(), 3)

            self.assertEqual(tx.current_run_ids(),
                             [row["run_id"] for row in originals])
            self.assertEqual(tx.account(1)["live_check_status"], "failed")
