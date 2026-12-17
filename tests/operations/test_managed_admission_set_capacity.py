"""组写必须遵守真实容量、跨批公平及完整八候选原子集合。"""
from unittest.mock import patch

from core.operations import operation_run_admission
from tests.operations import test_managed_admission_postgres as original
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_admission as admission_facts
from tests.storage_support import managed_admission_capacity as facts
from tests.storage_support import managed_admission_set_write as write_facts
from tests.storage_support import managed_claim_fast as batch_facts


class ManagedAdmissionSetCapacityTests(SettlementClaimReadinessCase):
    cleanup_results = original.ManagedAdmissionPostgresTests.cleanup_results

    def test_eight_new_runs_use_one_group_with_exact_eight_worker_limits(self):
        batch, runs = batch_facts.prepare(write_facts.new_accounts(8))
        self.assertEqual(8, len(runs))
        with facts.policy_limits(global_workers=8, type_workers=8, batch_ids=[batch], batch_workers=8), \
                facts.group_write_sizes() as sizes, patch("core.storage.operations.managed_admission._grant",
                    side_effect=AssertionError("八候选必须完整走集合写")):
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual([8], sizes)
            self.assertEqual(8, sum(bool(row) for row in results))
            self.assertEqual(8, len({row.context.execution_id for row in results}))
            self.assertEqual(8, admission_facts.snapshots(runs)["active"])
            self.assertEqual([1] * 8, write_facts.complete_facts(runs)["events"])
            self.assertEqual([4] * 8, write_facts.complete_facts(runs)["scopes"])
        finally:
            self.cleanup_results(results)

    def test_capacity_two_keeps_third_queued_for_each_capacity_dimension(self):
        for dimension, expected in (("global", "global_capacity"), ("type", "type_capacity"), ("batch", "batch_capacity")):
            with self.subTest(dimension=dimension):
                batch, runs = batch_facts.prepare(write_facts.new_accounts(3))
                self.assertEqual(3, len(runs))
                limits = {"global_workers": 3, "type_workers": 3, "batch_workers": 3}
                limits[f"{dimension}_workers"] = 2
                with facts.policy_limits(batch_ids=[batch], **limits), facts.group_write_sizes() as sizes, \
                        patch("core.storage.operations.managed_admission._grant",
                              side_effect=AssertionError("容量允许的两项必须同组准入")):
                    results = operation_run_admission.admit_operation_runs(runs)
                try:
                    self.assertEqual([2], sizes)
                    self.assertEqual([True, True, False], [bool(row) for row in results])
                    self.assertEqual((expected,), results[2].blocked_by)
                    self.assertEqual(["running", "running", "queued"],
                                     [row["status"] for row in admission_facts.snapshots(runs)["runs"]])
                    self.assertEqual([1, 1, 0], write_facts.complete_facts(runs)["events"])
                finally:
                    self.cleanup_results(results)
                    facts.clear_waiters(runs)

    def test_waiting_other_batch_keeps_real_round_robin_order(self):
        accounts = write_facts.new_accounts(4)
        batches = [batch_facts.prepare(accounts[:2]), batch_facts.prepare(accounts[2:])]
        (first_batch, first_runs), (second_batch, second_runs) = sorted(batches, key=lambda item: f"operation:{item[0]}")
        self.assertEqual([2, 2], [len(first_runs), len(second_runs)])
        results = []
        with facts.policy_limits(global_workers=4, type_workers=4, batch_ids=[first_batch, second_batch], batch_workers=2):
            facts.seed_waiters(second_runs, global_workers=4, type_workers=4, batch_workers=2)
            try:
                with facts.group_write_sizes() as sizes:
                    first = operation_run_admission.admit_operation_runs(first_runs)
                    results.extend(first)
                    self.assertEqual([True, False], [bool(row) for row in first])
                    self.assertEqual(("fairness_turn",), first[1].blocked_by)
                    second = operation_run_admission.admit_operation_runs(second_runs)
                    results.extend(second)
                    self.assertEqual([True, False], [bool(row) for row in second])
                    self.assertEqual(("fairness_turn",), second[1].blocked_by)
                    results.extend(operation_run_admission.admit_operation_runs(first_runs[1:]))
                    results.extend(operation_run_admission.admit_operation_runs(second_runs[1:]))
                self.assertEqual([], sizes)
                granted = [row.context.claimed_run["batch_id"] for row in results if row]
                self.assertEqual([first_batch, second_batch, first_batch, second_batch], granted)
                self.assertEqual(4, admission_facts.snapshots([*first_runs, *second_runs])["active"])
            finally:
                self.cleanup_results(results)
