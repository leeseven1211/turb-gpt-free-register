"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from unittest.mock import patch
from core.bulk_operations import adapters
from core.storage.operations import store
from tests.storage_support import bulk_record_facts
from tests.storage_support import native_retry_collection_scenario
from tests.storage_support import native_retry_collection_facts as facts
from tests.storage_support import native_retry_collection_work_facts as work_facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import native_retry_transactions as tx, native_retry_mutations as mutations
from tests.storage_support import native_retry_observation as observation


class NativeRetryCollectionTestsPart2:
    def test_late_previous_run_update_does_not_reverse_the_existing_task_lock_order(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        originals, targets = self.ready_retries("twofa_setup", count=1)
        run_locked, task_locked = threading.Event(), threading.Event()

        def late_previous_update():
            native_retry_collection_scenario.late_previous_update_database_1(originals, run_locked, task_locked)


        with ThreadPoolExecutor(max_workers=1) as pool:
            late = pool.submit(late_previous_update)
            self.assertTrue(run_locked.wait(10))
            try:
                with tx.scope(), observation.signal_latest_attempt_read(task_locked):
                    receipts = tx.submit(targets, self.context("twofa_setup"))
            finally:
                task_locked.set()
            late.result(timeout=10)
        self.assertEqual(receipts[0]["disposition"], "created")
        self.assertEqual(self.task_row(originals[0]["task_id"])["last_run_id"],
                         receipts[0]["run_id"])

    def test_special_parent_reconciliation_remains_in_original_retry_path(self):
        originals, targets = self.ready_retries("twofa_setup", count=1)
        parent = store.create_runtime_task(task_type="account_completion", account_id=None,
            email="parent@example.test", resource_family="completion_coordinator")
        with tx.scope():
            mutations.partial_parent(parent, original=originals[0])
            receipt = tx.submit(targets, self.context("twofa_setup"))[0]
        self.assertEqual(receipt["disposition"], "created")
        current_parent = self.task_row(parent["id"])
        self.assertEqual(current_parent["status"], "waiting")
        self.assertNotEqual(current_parent["last_run_id"], parent["run"]["id"])
        self.assertEqual(store.get_run(parent["run"]["id"])["status"], "partial_success")

    def test_password_handoff_without_parent_id_still_reconciles_registration(self):
        originals, targets = self.ready_retries("password_setup", count=1)
        job_id = bulk_record_facts.create_registration_job( {"email": "native-retry-1@example.test",
            "account_id": 1, "status": "partial_success"})
        parent = store.create_runtime_task(task_type="registration_resume", account_id=None,
            email="native-retry-1@example.test", source_system="registration_chains", source_id=str(job_id),
            resource_family="registration_chain",
            data={"completion_handoff": {"task_id": originals[0]["task_id"],
                "run_id": originals[0]["run_id"], "remaining_error": ""}})
        with tx.scope():
            mutations.partial_parent(parent, job_id=job_id)
            receipt = tx.submit(targets, self.context("password_setup"))[0]
        self.assertEqual(receipt["disposition"], "created", receipt)
        current_parent = self.task_row(parent["id"])
        self.assertEqual(current_parent["status"], "waiting")
        parent_run = store.get_run(current_parent["last_run_id"])
        self.assertEqual(parent_run["result_summary"]["completion_handoff"]["run_id"], receipt["run_id"])

    def test_retry_uses_latest_attempt_even_when_selected_source_is_older(self):
        originals, targets = self.ready_retries("twofa_setup", count=1)
        with tx.scope():
            second = tx.submit(targets, self.context("twofa_setup"))[0]
            mutations.ninth_attempt(originals[0]["task_id"], second["run_id"])
            latest_target = [{**targets[0], "target_round_id": 31001}]
            third = tx.submit(latest_target, self.context("twofa_setup"))[0]
        run = store.get_run(third["run_id"])
        self.assertEqual(third["task_id"], originals[0]["task_id"])
        self.assertEqual(third["disposition"], "created")
        self.assertEqual(run["run_no"], 10)
        self.assertEqual(run["resource_family"], "prior_special_family")

    def test_concurrent_replay_creates_only_one_new_attempt(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        originals, targets = self.ready_retries("twofa_setup", count=1)
        gate = threading.Barrier(2)

        def submit():
            gate.wait(timeout=10)
            return tx.locked_account_submit(targets, self.context("twofa_setup"))

        with ThreadPoolExecutor(max_workers=2) as pool:
            left, right = pool.submit(submit), pool.submit(submit)
            receipts = [left.result(timeout=15), right.result(timeout=15)]
        self.assertCountEqual([row["disposition"] for row in receipts], ["created", "waiting_account"])
        created = next(row for row in receipts if row["disposition"] == "created")
        waiting = next(row for row in receipts if row["disposition"] == "waiting_account")
        self.assertEqual(waiting["blocker_run_id"], created["run_id"])
        with facts.scope_1():
            observed_1 = facts.concurrent_replay_creates_only_one_new_attempt_facts_1(originals)
            self.assertEqual([row["run_no"] for row in observed_1], [1, 2])

    def test_five_hundred_and_one_retries_split_all_recordset_writes(self):
        bulk_record_facts.seed_accounts( [
            {"id": index, "email": f"native-retry-{index}@example.test", "access_token": "isolated-at"}
            for index in range(101, 502)
        ])
        originals, targets = self.ready_retries("twofa_setup", count=501)


        with work_facts.transaction_1(), observation.measure() as metrics:
            receipts = work_facts.five_hundred_and_one_retries_split_all_recordset_writes_work_1(targets, self.context("twofa_setup"))
        self.assertEqual(len(receipts), 501)
        self.assertEqual({row["disposition"] for row in receipts}, {"created"})
        self.assertEqual([row["task_id"] for row in receipts], [row["task_id"] for row in originals])
        self.assertEqual(max(metrics.payload_sizes), 500)
        self.assertIn(1, metrics.payload_sizes)

    def test_managed_retry_round_links_only_new_runs_and_emits_outbox_in_collection(self):
        import uuid
        from core.storage.operations import bulk
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        context = self.context("plan_check")
        with patch("core.bulk_operations.catalog.capture_settings", return_value={
                "config_revision": "12", "effective_settings": {}}):
            selection = bulk.create_selection(request_key=uuid.uuid4().hex,
                source={"kind": "ids", "ids": list(range(1, 101))}, operation_key="plan_check",
                parameters={}, config_revision="12", config_snapshot=context["config_snapshot"])
            selection = freeze_account_selection(selection["id"])
            batch = bulk.create_batch(request_key=uuid.uuid4().hex, selection_id=selection["id"],
                selection_revision=1, operation_key="plan_check", parameters={}, config_revision="12",
                max_concurrency=64)
            self.assertEqual(bulk.process_batch(batch["id"], adapters.submit_chunk, limit=100)["submitted"], 100)
            with tx.scope():
                mutations.close_managed_round(batch["id"])
            bulk.project_pending()
            retry = bulk.create_round(batch["id"], request_key="collection-second-round",
                source={"view": "current"}, selection={"kind": "result_filter", "outcomes": ["failed"]})
            bulk.freeze_round(retry["id"])
            bulk.materialize_targets(batch["id"], limit=100)


            with observation.measure() as metrics:
                result = bulk.process_batch(batch["id"], adapters.submit_chunk, limit=100)
        self.assertEqual(result["submitted"], 100)
        self.assertLessEqual(metrics.statement_count, 44, f"{metrics.statement_count} SQL")
        with facts.scope_1():
            observed_3 = facts.managed_retry_round_links_only_new_runs_and_emits_outbox_in_collection_facts_3()
            links = list(observed_3)
            self.assertEqual(len(links), 200)
            for offset in range(0, 200, 2):
                old, new = links[offset:offset + 2]
                self.assertEqual(old["task_id"], new["task_id"])
                self.assertEqual((old["run_no"], new["run_no"]), (1, 2))
                self.assertNotEqual(old["target_round_id"], new["target_round_id"])
                self.assertEqual(new["round_id"], retry["id"])
                self.assertEqual(new["marker"], new["target_round_id"])
                self.assertEqual(old["marker"], old["target_round_id"])
            observed_4 = facts.managed_retry_round_links_only_new_runs_and_emits_outbox_in_collection_facts_4(retry)
            self.assertEqual(observed_4["n"], 100)
