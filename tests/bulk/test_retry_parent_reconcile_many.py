"""批量重试后的父任务收口保持原审计和定长巡检摘要。"""

from core.storage.operations import store
from tests.support_pg import PostgresTestCase
from tests.storage_support import retry_parent_reconcile_many_scenario
from tests.storage_support import retry_parent_reconcile_many_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import retry_parent_transactions as tx, retry_parent_observation as observation
from tests.storage_support import native_retry_observation as metrics_observation


class RetryParentReconcileManyTests(PostgresTestCase):
    def setUp(self):
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()

    def make_pair(self, index=1, *, parent_type="account_completion", parent_status="partial_success",
                  child_status="queued", source="native_operations", parent_data=None):
        parent = store.create_runtime_task(task_type=parent_type, account_id=None,
            email=f"parent-{index}@example.test", source_system=source, source_id=f"parent-{index}",
            resource_family="completion_coordinator", data=parent_data or {})
        child = store.create_runtime_task(task_type="twofa_setup", account_id=index,
            email=f"child-{index}@example.test", parent_task_id=None,
            source_system="webui_runtime", source_id=f"child-{index}",
            data={"failure_stage": "old-stage", "failure_message": "isolated failure"})
        retry_parent_reconcile_many_scenario.make_pair_database_3(child, child_status, parent, parent_status)
        return parent, child


    def test_twenty_parent_reopens_are_collection_and_preserve_old_terminal_audit(self):
        pairs = [self.make_pair(index) for index in range(1, 21)]
        with tx.scope(), metrics_observation.measure() as metrics:
            result = tx.reconcile([parent["id"] for parent, _ in pairs],
                                    [child["id"] for _, child in pairs])
        self.assertEqual(result, {"batch_ids": set(), "registration_run_ids": set()})
        self.assertLessEqual(metrics.statement_count, 12, f"{metrics.statement_count} SQL")
        with facts.scope_1():
            observed_1 = facts.twenty_parent_reopens_are_collection_and_preserve_old_terminal_audit_facts_1(pairs)
            rows = list(observed_1)
            self.assertEqual(len(rows), 20)
            for row, (parent, child) in zip(rows, pairs, strict=True):
                self.assertEqual(row["status"], "waiting")
                self.assertEqual(row["target_status"], "pending")
                self.assertEqual(row["current_stage"], "waiting")
                self.assertIsNone(row["completed_at"])
                self.assertEqual(row["error_code"], "parent_prior_code")
                self.assertEqual(row["run_no"], 2)
                self.assertEqual(row["run_status"], "waiting")
                self.assertEqual(row["old_run_id"], parent["run"]["id"])
                self.assertEqual(row["old_status"], "partial_success")
                self.assertEqual(row["old_summary"], {"old_audit": "retained"})
                self.assertEqual(row["result_summary"]["children"], {str(child["id"]): "queued"})
                child_summary = row["result_summary"]["child_tasks"][0]
                self.assertEqual(child_summary["run_id"], child["run"]["id"])
                self.assertEqual(child_summary["failure_stage"], "old-stage")
                self.assertEqual(child_summary["error_message"], "isolated failure")
            observed_2 = facts.twenty_parent_reopens_are_collection_and_preserve_old_terminal_audit_facts_2(pairs)
            self.assertEqual(list(observed_2), [
                {"event_type": "run.waiting", "n": 20}, {"event_type": "task.waiting_for_child", "n": 20}])

    def test_state_priorities_match_original_parent_reconcile(self):
        cases = [
            ("success", "success", "completed"),
            ("deactivated", "deactivated", "account_deactivated"),
            ("attention_required", "attention_required", "attention_required"),
            ("failed", "partial_success", "attention_required"),
            ("queued", "waiting", "pending"),
        ]
        pairs = [self.make_pair(index, parent_status="waiting", child_status=status)
                 for index, (status, _, _) in enumerate(cases, 1)]
        with tx.scope():
            tx.reconcile([parent["id"] for parent, _ in pairs])

            self.assertEqual(tx.task_priorities([parent['id'] for parent, _ in pairs]), [
                {"status": desired, "target_status": target} for _, desired, target in cases])

            runs = tx.run_diagnostics([parent['run']['id'] for parent, _ in pairs])
            self.assertEqual([row["status"] for row in runs], [desired for _, desired, _ in cases])
            self.assertEqual([row["diagnostic_revision"] for row in runs], [1, 1, 1, 1, 0])
            failed = runs[3]["diagnostic"]
            self.assertEqual(failed["aggregate"]["observed_outcome"], "all_failed")
            self.assertEqual(failed["aggregate"]["counts"]["failed"], 1)
            self.assertEqual(failed["related_causes"], [])

    def test_terminal_parent_run_is_not_rewritten_when_children_already_terminal(self):
        parent, _ = self.make_pair(child_status="success")
        with tx.scope():
            tx.reconcile([parent["id"]])

            self.assertEqual(tx.task_status(parent['id']), "success")

            self.assertEqual(tx.terminal_audit(parent['run']['id']), {"status": "partial_success", "result_summary": {"old_audit": "retained"}})

    def test_registration_parent_handoff_and_automatic_child_are_delegated_before_locks(self):
        direct, child = self.make_pair(index=1, source="registration_chains",
            parent_type="registration_resume", parent_data={"completion_handoff": {"task_id": 7}})
        automatic, auto_child = self.make_pair(index=2, source="registration_chains",
            parent_type="registration_resume")
        with tx.scope():
            tx.mark_automatic_child(auto_child["id"])
            result = tx.reconcile([direct["id"], automatic["id"]], [child["id"], auto_child["id"]])
            self.assertEqual(result, {"batch_ids": set(),
                "registration_run_ids": {direct["run"]["id"], automatic["run"]["id"]}})

            self.assertEqual(tx.parent_run_count([direct['id'], automatic['id']]), 2)

    def test_waiting_coordinator_releases_lease_on_its_current_run(self):
        parent, _ = self.make_pair(parent_status="waiting")
        with tx.scope():
            tx.coordinator_lease(parent["run"]["id"])
            tx.reconcile([parent["id"]])

            self.assertEqual(tx.lease_count(parent['run']['id']), 0)



    def test_parent_summary_hints_and_unknown_refresh_follow_original_rules(self):
        parent, child = self.make_pair(parent_status="waiting", child_status="failed")
        with tx.scope():
            tx.unknown_refresh_hint(child)
            tx.reconcile([parent["id"]])

            row = tx.parent_summary(parent['id'])
            self.assertEqual(row["status"], "attention_required")
            hints = row["result_summary"]["child_tasks"][0]
            self.assertEqual(hints["failure_stage"], "refresh-password")
            self.assertEqual(hints["failure_event_id"], "event-7")
            self.assertEqual(hints["error_code"], "remote_unknown")

    def test_concurrent_parent_generation_change_is_not_overwritten(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        parent, _ = self.make_pair()
        run_locked, observed = threading.Event(), threading.Event()

        def replace_generation():
            return retry_parent_reconcile_many_scenario.replace_generation_database_1(observed, parent, run_locked)


        with ThreadPoolExecutor(max_workers=1) as pool:
            worker = pool.submit(replace_generation)
            self.assertTrue(run_locked.wait(10))
            try:
                with tx.scope(), observation.signal_parent_lock(observed):
                    result = tx.reconcile([parent["id"]])
            finally:
                observed.set()
            replacement_id = worker.result(timeout=10)
        self.assertEqual(result, {"batch_ids": set(), "registration_run_ids": set()})
        with facts.scope_1():
            observed_4 = facts.concurrent_parent_generation_change_is_not_overwritten_facts_4(parent)
            self.assertEqual(dict(observed_4), {"last_run_id": replacement_id, "status": "partial_success"})
            observed_5 = facts.concurrent_parent_generation_change_is_not_overwritten_facts_5(parent)
            self.assertEqual(observed_5["n"], 2)

    def test_parent_write_failure_rolls_back_new_run_and_task_projection(self):
        parent, _ = self.make_pair()


        with self.assertRaisesRegex(RuntimeError, "isolated parent task failure"):
            with tx.scope(), observation.fail_parent_projection():
                tx.reconcile([parent["id"]])
        with facts.scope_1():
            observed_7 = facts.parent_write_failure_rolls_back_new_run_and_task_projection_facts_7(parent)
            self.assertEqual(dict(observed_7), {"last_run_id": parent["run"]["id"], "status": "partial_success"})
            observed_8 = facts.parent_write_failure_rolls_back_new_run_and_task_projection_facts_8(parent)
            self.assertEqual(observed_8["n"], 1)

    def test_five_hundred_and_one_parent_reopens_split_sql_payloads(self):
        pairs = [self.make_pair(index) for index in range(1, 502)]


        with tx.scope(), metrics_observation.measure() as metrics:
            tx.reconcile([parent["id"] for parent, _ in pairs])

            self.assertEqual(tx.parent_run_count([parent['id'] for parent, _ in pairs], reopened=True), 501)
        self.assertEqual(max(metrics.payload_sizes), 500)
        self.assertIn(1, metrics.payload_sizes)
