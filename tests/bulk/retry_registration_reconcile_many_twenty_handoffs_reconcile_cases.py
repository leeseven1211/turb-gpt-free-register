"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from tests.storage_support import bulk_record_facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import registration_retry_seed as seed, registration_retry_transactions as tx
from tests.storage_support import registration_retry_mutations as mutations, registration_retry_observation as observation
from tests.storage_support import native_retry_observation as metrics_observation


class RegistrationReconcileManyTestsPart1:
    def setUp(self):
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        bulk_record_facts.seed_accounts( [
            {"id": index, "email": f"handoff-{index}@example.test", "access_token": "isolated-at",
             "extra_json": {"account_password": "isolated-password", "account_password_state": "confirmed"}}
            for index in range(1, 31)
        ])

    fixture = staticmethod(seed.fixture)

    snapshot = staticmethod(tx.snapshot)

    def test_twenty_handoffs_reconcile_with_bounded_sql_and_one_projection_queue(self):
        pairs, batch = self.fixture(20)


        with tx.scope():
            with metrics_observation.measure() as metrics:
                tx.reconcile(child_task_ids=[pair["child"]["id"] for pair in pairs])
            self.assertLessEqual(metrics.statement_count, 15, f"{metrics.statement_count} SQL")
            for pair in pairs:
                row = self.snapshot(pair["parent"]["run"]["id"])
                self.assertEqual(row["status"], "waiting")
                self.assertEqual(row["task_status"], "waiting")
                self.assertEqual(row["target_status"], "account_available")
                self.assertEqual(row["result_summary"]["prior_fact"], "preserved")
                self.assertEqual(row["result_summary"]["completion_handoff"]["status"], "queued")
                self.assertEqual(row["result_summary"]["completion_handoff"]["run_id"],
                                 pair["child"]["run"]["id"])
                self.assertIsNone(row["completed_at"])

            self.assertEqual(tx.projection_queue_rows(), [{"batch_id": batch["id"], "status": "queued",
                                                     "reason": "registration_completion"}])

            self.assertEqual(tx.completion_event_count(), 20)

    def test_child_success_requires_confirmed_password_evidence(self):
        pairs, _ = self.fixture(3, child_status="success", batch=False)
        with tx.scope():
            mutations.incomplete_password(pairs)
            tx.reconcile(child_task_ids=[pair["child"]["id"] for pair in pairs])
            rows = [self.snapshot(pair["parent"]["run"]["id"]) for pair in pairs]
            self.assertEqual([row["status"] for row in rows], ["success", "partial_success", "partial_success"])
            self.assertIn("registration_completion_incomplete", rows[1]["error_message"])
            self.assertEqual(rows[2]["error_message"], "postprocessing still pending")
            self.assertEqual(rows[0]["next_actions"], [])
            self.assertEqual(rows[1]["next_actions"][0]["action"], "retry")

            choices = tx.run_diagnostics([pair['parent']['run']['id'] for pair in pairs])
            self.assertEqual([row["diagnostic_revision"] for row in choices], [1, 1, 1])
            self.assertIsNone(choices[0]["diagnostic"]["primary"])
            self.assertEqual("registration_completion_incomplete", choices[1]["diagnostic"]["primary"]["reason_code"])
            self.assertEqual(str(choices[2]["id"]), choices[2]["diagnostic"]["scope"]["run_id"])

    def test_original_job_and_task_type_gates_do_not_reopen_ineligible_parents(self):
        pairs, _ = self.fixture(7, batch=False)
        with tx.scope():
            mutations.historical_job_gates(pairs)
            tx.reconcile(child_task_ids=[pair["child"]["id"] for pair in pairs])
            rows = [self.snapshot(pair["parent"]["run"]["id"]) for pair in pairs]
            self.assertEqual([row["status"] for row in rows],
                             ["waiting", "waiting", "partial_success", "partial_success",
                              "partial_success", "partial_success", "partial_success"])
            for row in rows[2:]:
                self.assertEqual(row["result_summary"], {"prior_fact": "preserved"})
                self.assertEqual(row["error_message"], "old error")

    def test_failed_child_error_and_idempotent_event_match_original(self):
        pairs, _ = self.fixture(1, child_status="failed", batch=False)
        pair = pairs[0]
        with tx.scope():
            mutations.failed_child(pair["child"]["run"]["id"])
            tx.reconcile(parent_run_ids=[pair["parent"]["run"]["id"]])
            first = self.snapshot(pair["parent"]["run"]["id"])
            self.assertEqual(first["status"], "partial_success")
            self.assertEqual(first["error_code"], "isolated_child_failure")
            self.assertEqual(first["error_message"], "child operation failed")
            self.assertEqual(first["result_summary"]["child_tasks"][0]["error_code"], "isolated_child_failure")
            self.assertIsNotNone(first["completed_at"])
            tx.reconcile(child_task_ids=[pair["child"]["id"]], parent_run_ids=[pair["parent"]["run"]["id"]])

            self.assertEqual(tx.completion_event_count(pair['parent']['run']['id']), 1)

    def test_running_projection_queue_keeps_current_writer_and_marks_dirty(self):
        pairs, batch = self.fixture(1)
        with tx.scope():
            mutations.running_queue(batch["id"])
            result = tx.reconcile(child_task_ids=[pairs[0]["child"]["id"]])
            self.assertEqual(result, {batch["id"]})

            queue = tx.queue_state(batch['id'])
            self.assertEqual(queue["status"], "running")
            self.assertTrue(queue["dirty"])
            self.assertEqual(queue["available_at"].year, 2020)
            self.assertEqual(queue["completed_at"].day, 2)
            self.assertEqual(queue["last_error"], "old writer failure")
            self.assertEqual(queue["source_system"], "registration_completion")
            self.assertEqual(queue["source_id"], str(pairs[0]["parent"]["run"]["id"]))

            self.assertEqual(tx.batch_projection(batch['id']), {"projection_status": "running",
                "projection_error": "old batch error", "projection_next_retry_at": None})

    def test_last_run_is_rechecked_after_queue_and_before_parent_fact_write(self):
        pairs, batch = self.fixture(1)
        pair = pairs[0]
        with tx.scope():
            newer = mutations.newer_parent_run(pair, batch["id"])


        with tx.scope(), observation.supersede_parent_before_lock(pair, newer):
            result = tx.reconcile(parent_run_ids=[pair["parent"]["run"]["id"]])
            self.assertEqual(result, {batch["id"]})
            old = self.snapshot(pair["parent"]["run"]["id"])
            self.assertEqual(old["status"], "partial_success")
            self.assertEqual(old["result_summary"], {"prior_fact": "preserved"})
            self.assertEqual(old["last_run_id"], newer["id"])

            self.assertEqual(tx.newer_run_state(newer['id']), {"data": {"later_fact": "untouched"}, "status": "queued"})

    def test_event_failure_rolls_back_parent_and_projection_queue(self):
        pairs, batch = self.fixture(2)


        with self.assertRaisesRegex(RuntimeError, "isolated registration event failure"):
            with tx.scope(), observation.fail_completion_event():
                tx.reconcile(child_task_ids=[pair["child"]["id"] for pair in pairs])
        with tx.scope():
            self.assertEqual([self.snapshot(pair["parent"]["run"]["id"])["status"] for pair in pairs],
                             ["partial_success", "partial_success"])

            self.assertEqual(tx.queue_count(batch['id']), 0)
