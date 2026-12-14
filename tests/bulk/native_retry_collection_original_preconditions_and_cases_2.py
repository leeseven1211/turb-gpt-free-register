"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from core.storage.operations import store
from tests.storage_support import bulk_record_facts
from tests.storage_support import native_retry_collection_work_facts as work_facts
from tests.storage_support import native_retry_transactions as tx, native_retry_mutations as mutations
from tests.storage_support import native_retry_observation as observation


class NativeRetryCollectionTestsPart3:
    def test_original_preconditions_and_unknown_outcomes_are_preserved(self):
        originals, targets = self.ready_retries("plan_check", count=9)
        with tx.scope():
            mutations.original_preconditions(originals)
            receipts = tx.submit(targets, self.context("plan_check"))
            self.assertEqual([row["disposition"] for row in receipts], [
                "not_executed", "not_executed", "not_executed", "not_executed",
                "not_executed", "not_executed", "created", "not_executed", "waiting_account"])
            for account_id in (1, 2, 3, 4, 5, 6, 8, 9):
                self.assertEqual(tx.account(account_id)["plan_check_status"], "failed")
            self.assertEqual(tx.account(7)["plan_check_status"], "queued")

    def test_traditional_batch_projection_is_refreshed_after_native_retry(self):
        originals, targets = self.ready_retries("twofa_setup", count=1)
        batch = store.create_runtime_batch(batch_type="twofa_setup", title="isolated legacy batch",
                                           requested_count=1)
        with tx.scope():
            mutations.legacy_batch(batch["id"], originals[0])
            receipt = tx.submit(targets, self.context("twofa_setup"))[0]
            self.assertEqual(receipt["disposition"], "created")

            self.assertEqual(tx.batch_counts(batch['id']), {"status": "queued", "queued_count": 1, "failed_count": 0})

            self.assertEqual(tx.run_batch_id(receipt['run_id']), batch["id"])

    def test_codex_submission_and_retry_refresh_promoted_updated_at(self):
        old_timestamp = "2000-01-01T00:00:00+00:00"
        with tx.scope():
            mutations.old_codex_timestamp(old_timestamp)
            first = tx.submit([{"target_round_id": 1001, "account_id": 1}],
                                          self.context("codex_retry"))[0]
            first_account = tx.account(1)
            self.assertEqual(first["disposition"], "created")
            self.assertGreater(first_account["updated_at"], old_timestamp)
            self.assertEqual(first_account["codex_active_run_id"], first["run_id"])
            mutations.failed_attempt(first)
            mutations.old_codex_timestamp(old_timestamp, valid=True)
            retry = tx.submit([{"target_round_id": 11001, "account_id": 1,
                "source_task_id": first["task_id"]}], self.context("codex_retry"))[0]
            retry_account = tx.account(1)
            self.assertEqual(retry["disposition"], "created")
            self.assertGreater(retry_account["updated_at"], old_timestamp)
            self.assertEqual(retry_account["codex_active_run_id"], retry["run_id"])
            self.assertEqual(retry_account["codex_status"], "success")
            self.assertEqual(retry_account["codex_credential_state"], "valid")

    def test_twenty_parent_retries_reconcile_without_per_target_sql_or_savepoints(self):
        originals, targets = self.ready_retries("twofa_setup", count=20)
        parents = []
        for index, original in enumerate(originals):
            parent = store.create_runtime_task(task_type="account_completion", account_id=None,
                email=f"parent-{index}@example.test", resource_family="completion_coordinator")
            parents.append(parent)
            with tx.scope():
                mutations.partial_parent(parent, original=original)


        with work_facts.transaction_1(), observation.measure() as metrics:
            receipts = work_facts.twenty_parent_retries_reconcile_without_per_target_sql_or_savepoints_work_3(targets, self.context("twofa_setup"))
        self.assertEqual({row["disposition"] for row in receipts}, {"created"})
        self.assertLessEqual(metrics.statement_count, 32, f"{metrics.statement_count} SQL")
        self.assertFalse(metrics.has_savepoint)
        for parent in parents:
            task = self.task_row(parent["id"])
            self.assertEqual(task["status"], "waiting")
            self.assertNotEqual(task["last_run_id"], parent["run"]["id"])
            old = store.get_run(parent["run"]["id"])
            self.assertEqual(old["status"], "partial_success")

    def test_twenty_password_handoffs_reconcile_without_per_target_sql_or_savepoints(self):
        originals, targets = self.ready_retries("password_setup", count=20)
        parents = []
        for index, original in enumerate(originals, 1):
            job_id = bulk_record_facts.create_registration_job( {"email": f"native-retry-{index}@example.test",
                "account_id": index, "status": "partial_success"})
            parent = store.create_runtime_task(task_type="registration_resume", account_id=None,
                email=f"native-retry-{index}@example.test", source_system="registration_chains",
                source_id=str(job_id), resource_family="registration_chain",
                data={"completion_handoff": {"task_id": original["task_id"], "run_id": original["run_id"],
                    "remaining_error": ""}})
            parents.append(parent)
            with tx.scope():
                mutations.partial_parent(parent, job_id=job_id)


        with work_facts.transaction_1(), observation.measure() as metrics:
            receipts = work_facts.twenty_password_handoffs_reconcile_without_per_target_sql_or_savepoints_work_5(targets, self.context("password_setup"))
        self.assertEqual({row["disposition"] for row in receipts}, {"created"})
        self.assertLessEqual(metrics.statement_count, 34, f"{metrics.statement_count} SQL")
        self.assertFalse(metrics.has_savepoint)
        for parent, child in zip(parents, receipts, strict=True):
            task = self.task_row(parent["id"])
            self.assertEqual(task["status"], "waiting")
            run = store.get_run(task["last_run_id"])
            self.assertEqual(run["result_summary"]["completion_handoff"]["run_id"], child["run_id"])
