"""真实 PostgreSQL 验证双 Run 集合准入和提交结果不明的精确确认。"""
from concurrent.futures import ThreadPoolExecutor
from core.operations import operation_run_admission, task_gateway
from core.operations.concurrency_policy import ConcurrencyStoreUnavailable
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_claim_fast as batch_facts
from tests.storage_support import managed_admission as facts


class ManagedAdmissionPostgresTests(SettlementClaimReadinessCase):
    def cleanup_results(self, results):
        for admission in results:
            if admission:
                task_gateway.rollback_admission(admission.context, reason="managed_batch_test_complete")
                self.fixture.wait_for_execution_released(admission.context)

    def test_two_runs_commit_and_register_before_return(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual(2, sum(bool(row) for row in results), results)
            self.assertEqual(2, facts.snapshots(runs)["active"])
            self.assertEqual(["running", "running"], [row["status"] for row in facts.snapshots(runs)["runs"]])
        finally:
            self.cleanup_results(results)

    def test_busy_first_target_does_not_rollback_second_run(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        with ThreadPoolExecutor(1) as pool, facts.block_target(runs[0]):
            results = pool.submit(operation_run_admission.admit_operation_runs, runs).result(timeout=5)
        try:
            self.assertFalse(results[0])
            self.assertTrue(results[1])
            self.assertEqual(["queued", "running"], [row["status"] for row in facts.snapshots(runs)["runs"]])
            self.assertEqual(1, facts.snapshots(runs)["active"])
        finally:
            self.cleanup_results(results)

    def test_eight_runs_preserve_capacity_and_exact_execution_identity(self):
        batch, runs = batch_facts.prepare(facts.eight_accounts(self.account_ids))
        with facts.complete_group_budget():
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual(8, sum(bool(row) for row in results))
            self.assertEqual(8, facts.snapshots(runs)["active"])
            self.assertEqual(8, len({row.context.execution_id for row in results}))
        finally:
            self.cleanup_results(results)

    def test_changed_account_scope_rejects_only_stale_candidate(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        with facts.stale_account_policy():
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertFalse(results[0])
            self.assertIn("not_claimable", results[0].blocked_by)
            self.assertTrue(results[1])
            self.assertEqual(1, facts.snapshots(runs)["active"])
        finally:
            self.cleanup_results(results)

    def test_post_claim_failure_rolls_back_first_and_grants_second(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        with facts.reject_first_after_claim(runs[0]["id"]):
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertFalse(results[0])
            self.assertTrue(results[1])
            self.assertEqual(["queued", "running"], [row["status"] for row in facts.snapshots(runs)["runs"]])
            self.assertEqual(0, batch_facts.write_facts(batch, runs[0]["id"])["events"])
            self.assertEqual(1, facts.snapshots(runs)["active"])
        finally:
            self.cleanup_results(results)

    def test_actual_commit_with_lost_ack_is_proved_before_recovery(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        with facts.lost_commit_ack(committed=True), self.assertRaises(ConcurrencyStoreUnavailable) as raised:
            operation_run_admission.admit_operation_runs(runs)
        raw = raised.exception.admission_results
        self.assertEqual(2, len(raw))
        self.assertEqual("committed", facts.resolved(raw)["state"])
        from core.operations import managed_admission_recovery
        self.assertEqual(1, managed_admission_recovery.status_pending())
        self.assertEqual(0, facts.drain_pending())

    def test_actual_rollback_with_lost_ack_is_proved_aborted(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        with facts.lost_commit_ack(committed=False), self.assertRaises(ConcurrencyStoreUnavailable) as raised:
            operation_run_admission.admit_operation_runs(runs)
        self.assertEqual("aborted", facts.resolved(raised.exception.admission_results)["state"])
        from core.operations import managed_admission_recovery
        managed_admission_recovery.resolve_pending()
        self.assertEqual(0, managed_admission_recovery.status_pending())
        self.assertEqual(0, facts.snapshots(runs)["active"])
        self.assertEqual(["queued", "queued"], [row["status"] for row in facts.snapshots(runs)["runs"]])

    def test_retired_ack_is_exact_and_tampered_proof_remains_pending(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        with facts.lost_commit_ack(committed=True), self.assertRaises(ConcurrencyStoreUnavailable) as raised:
            operation_run_admission.admit_operation_runs(runs)
        raw = raised.exception.admission_results
        self.assertEqual(0, facts.drain_pending())
        for execution in tuple(self.fixture.contexts.values()):
            self.fixture.wait_for_execution_released(execution)
        outcome = facts.resolved(raw)
        self.assertEqual("committed", outcome["state"])
        self.assertEqual(2, len(outcome["compensated_permit_ids"]))
        for scenario in ("kind", "status", "number"):
            with self.subTest(scenario=scenario):
                self.assertEqual("pending", facts.retired_tampered_outcome(raw, scenario)["state"])
