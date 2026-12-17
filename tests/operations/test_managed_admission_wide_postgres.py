"""普通五十项准入的真实集合、剩余容量、公平及回滚恢复。"""
from unittest.mock import patch

from core.operations import managed_admission_recovery, operation_run_admission
from core.operations.concurrency_policy import ConcurrencyStoreUnavailable
from core.operations.execution_context import AdmissionResult
from tests.operations import test_managed_admission_postgres as original
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_admission as admission_facts
from tests.storage_support import managed_admission_capacity as capacity
from tests.storage_support import managed_admission_lock_chain as lock_facts
from tests.storage_support import managed_admission_lock_gate as gates
from tests.storage_support import managed_admission_set_write as write_facts
from tests.storage_support import managed_admission_wide as wide
from tests.storage_support import managed_claim_fast as batch_facts


class ManagedAdmissionWidePostgresTests(SettlementClaimReadinessCase):
    cleanup_results = original.ManagedAdmissionPostgresTests.cleanup_results

    def prepare_wide(self, count=50):
        return batch_facts.prepare(write_facts.new_accounts(count))

    def test_fifty_new_runs_have_exact_sinks_and_final_fresh_proof(self):
        batch, runs = self.prepare_wide()
        before = wide.exact_sinks(runs)
        with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                capacity.group_write_sizes() as sizes, wide.proof_sizes() as proofs, \
                patch("core.storage.operations.managed_admission._grant",
                      side_effect=AssertionError("普通五十项不能退回逐项认领")):
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual([50], sizes)
            self.assertEqual(50, len(results))
            self.assertTrue(all(results))
            self.assertEqual([run["id"] for run in runs], [item.context.claimed_run["id"] for item in results])
            self.assertIn(("pre", 50), proofs)
            self.assertEqual([("final", 50)], [item for item in proofs if item[0] == "final"])
            current = wide.exact_sinks(runs)
            self.assertEqual({run["id"]: "running" for run in runs}, current["runs"])
            self.assertEqual({run["task_id"]: "running" for run in runs}, current["tasks"])
            self.assertEqual({run["id"]: 1 for run in runs}, current["events"])
            self.assertEqual({run["id"]: 4 for run in runs}, current["scopes"])
            self.assertEqual(50, len(current["permits"]))
            self.assertEqual(50, len({row[0] for row in current["permits"].values()}))
            self.assertEqual(50, len({row[1] for row in current["permits"].values()}))
            for target, revision in before["target_revisions"].items():
                self.assertEqual(revision + 1, current["target_revisions"][target])
                self.assertEqual(before["outboxes"].get(target, 0) + 1, current["outboxes"][target])
                self.assertEqual("started", current["target_states"][target])
        finally:
            self.cleanup_results(results)

    def test_fifty_candidates_obey_each_real_remaining_seventeen_capacity(self):
        for dimension, reason in (("global", "global_capacity"), ("type", "type_capacity"), ("batch", "batch_capacity")):
            with self.subTest(dimension=dimension):
                batch, runs = self.prepare_wide(52)
                limits = {"global_workers": 64, "type_workers": 64, "batch_workers": 64}
                limits[f"{dimension}_workers"] = 19
                results = []
                with capacity.policy_limits(batch_ids=[batch], **limits):
                    try:
                        occupied = operation_run_admission.admit_operation_runs(runs[:2])
                        results.extend(occupied)
                        self.assertTrue(all(occupied))
                        with capacity.group_write_sizes() as sizes:
                            waiting = operation_run_admission.admit_operation_runs(runs[2:])
                        results.extend(waiting)
                        self.assertEqual([17], sizes)
                        self.assertEqual([True] * 17 + [False] * 33, [bool(item) for item in waiting])
                        self.assertTrue(all(item.blocked_by == (reason,) for item in waiting[17:]))
                        self.assertEqual(19, admission_facts.snapshots(runs)["active"])
                        self.assertEqual([1] * 19 + [0] * 33, write_facts.complete_facts(runs)["events"])
                    finally:
                        self.cleanup_results(results)
                        capacity.clear_waiters(runs)

    def test_wide_group_cannot_pass_another_waiting_batch_turn(self):
        first_batch, first_runs = self.prepare_wide()
        second_batch, second_runs = self.prepare_wide(2)
        results = []
        with capacity.policy_limits(global_workers=64, type_workers=64,
                                    batch_ids=[first_batch, second_batch], batch_workers=50):
            capacity.seed_waiters(second_runs, global_workers=64, type_workers=64, batch_workers=50,
                                  last_batch=f"operation:{second_batch}")
            try:
                first_results = operation_run_admission.admit_operation_runs(first_runs)
                results.extend(first_results)
                self.assertEqual([True] + [False] * 49, [bool(item) for item in first_results])
                self.assertTrue(all(item.blocked_by == ("fairness_turn",) for item in first_results[1:]))
                results.extend(operation_run_admission.admit_operation_runs(second_runs))
                results.extend(operation_run_admission.admit_operation_runs(first_runs[1:2]))
                results.extend(operation_run_admission.admit_operation_runs(second_runs[1:]))
                self.assertEqual([first_batch, second_batch, first_batch, second_batch],
                    [item.context.claimed_run["batch_id"] for item in results if item])
            finally:
                self.cleanup_results(results)
                capacity.clear_waiters([*first_runs, *second_runs])

    def test_wide_qualification_loss_rolls_back_before_small_transactions(self):
        batch, runs = self.prepare_wide()
        with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                wide.reject_first_wide_after_preparation(runs) as observed:
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual([50, 8, 8, 8, 8, 8, 8, 2], observed["sizes"])
            self.assertTrue(observed["rolled_back_before_small"])
            self.assertEqual(50, sum(bool(item) for item in results))
            self.assertEqual([1] * 50, write_facts.complete_facts(runs)["events"])
        finally:
            self.cleanup_results(results)

    def test_one_busy_target_keeps_other_forty_nine_in_one_group(self):
        batch, runs = self.prepare_wide()
        with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                admission_facts.block_target(runs[25]), capacity.group_write_sizes() as sizes:
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual([49], sizes)
            self.assertEqual([True] * 25 + [False] + [True] * 24, [bool(item) for item in results])
            self.assertEqual(("not_claimable",), results[25].blocked_by)
            self.assertEqual([1] * 25 + [0] + [1] * 24, write_facts.complete_facts(runs)["events"])
        finally:
            self.cleanup_results(results)

    def test_all_busy_targets_return_aligned_blocks_without_small_transactions(self):
        batch, runs = self.prepare_wide()
        with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                wide.block_targets(runs), wide.admission_sizes() as sizes:
            results = operation_run_admission.admit_operation_runs(runs)
        self.assertEqual([50], sizes)
        self.assertEqual(50, len(results))
        self.assertTrue(all(not item and item.blocked_by == ("not_claimable",) for item in results))
        self.assertEqual(0, admission_facts.snapshots(runs)["active"])
        self.assertEqual([0] * 50, write_facts.complete_facts(runs)["events"])

    def test_busy_control_rolls_back_wide_then_limits_compat_transactions_to_eight(self):
        batch, runs = self.prepare_wide()
        with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                wide.block_control(batch), wide.admission_sizes() as sizes, \
                patch.object(operation_run_admission, "admit_operation_run",
                             return_value=AdmissionResult(blocked_by=("not_claimable",))):
            results = operation_run_admission.admit_operation_runs(runs)
        self.assertEqual([50, 8, 8, 8, 8, 8, 8, 2], sizes)
        self.assertEqual(50, len(results))
        self.assertTrue(all(not item for item in results))
        self.assertEqual(0, admission_facts.snapshots(runs)["active"])

    def test_fifty_lost_commit_ack_is_resolved_as_one_original_group(self):
        batch, runs = self.prepare_wide()
        with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                admission_facts.lost_commit_ack(committed=True), self.assertRaises(ConcurrencyStoreUnavailable) as raised:
            operation_run_admission.admit_operation_runs(runs)
        raw = raised.exception.admission_results
        self.assertEqual(50, len(raw))
        self.assertTrue(all(item.get("permit_id") for item in raw))
        self.assertEqual("committed", admission_facts.resolved(raw)["state"])
        self.assertEqual(1, managed_admission_recovery.status_pending())
        self.assertEqual(0, wide.drain_wide_pending())

    def test_fifty_lost_abort_ack_never_reclaims_a_success_prefix(self):
        batch, runs = self.prepare_wide()
        with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                admission_facts.lost_commit_ack(committed=False), self.assertRaises(ConcurrencyStoreUnavailable) as raised:
            operation_run_admission.admit_operation_runs(runs)
        self.assertEqual(50, len(raised.exception.admission_results))
        self.assertEqual("aborted", admission_facts.resolved(raised.exception.admission_results)["state"])
        self.assertEqual(0, wide.drain_wide_pending())
        self.assertEqual(0, admission_facts.snapshots(runs)["active"])
        self.assertEqual(["queued"] * 50, [item["status"] for item in admission_facts.snapshots(runs)["runs"]])

    def test_fifty_plan_and_runtime_lock_order_keep_all_five_layers(self):
        _batch, runs = self.prepare_wide()
        pending = lock_facts.locate(runs, reverse=True)
        facts = lock_facts.explain_facts(pending)
        self.assertEqual(5, facts["lock_rows"])
        self.assertEqual({layer: 1 for layer in lock_facts.LAYERS}, facts["layers"])
        self.assertTrue(all(edge["aggregate"] and edge["consumes_previous"] and edge["scalar_initplan"]
                            for edge in facts["edges"]))
        for layer in lock_facts.LAYERS[1:]:
            with self.subTest(layer=layer):
                gate_identity, observations = gates.runtime_order_observation(pending, layer)
                for (observed_layer, identity), busy in observations.items():
                    position, cutoff = lock_facts.LAYERS.index(observed_layer), lock_facts.LAYERS.index(layer)
                    self.assertEqual(position < cutoff or (position == cutoff and identity < gate_identity), busy)
