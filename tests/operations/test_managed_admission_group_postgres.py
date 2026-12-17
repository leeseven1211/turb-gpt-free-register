"""真实 PostgreSQL 核对组前后范围证明与整组拒绝回滚。"""
from core.operations import operation_run_admission
from core.storage.operations import settlements
from tests.operations.test_managed_admission_postgres import ManagedAdmissionPostgresTests
from tests.storage_support import managed_claim_fast as batch_facts
from tests.storage_support import managed_admission as facts


class ManagedAdmissionGroupPostgresTests(ManagedAdmissionPostgresTests):
    def test_group_final_rejection_rolls_back_all_candidates_and_all_facts(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        before = [batch_facts.write_facts(batch, run["id"]) for run in runs]
        with facts.group_proof(final=False) as phases:
            results = operation_run_admission.admit_operation_runs(runs)
        self.assertEqual([False, False], [bool(row) for row in results])
        self.assertTrue(all(row.blocked_by == ("account_busy",) for row in results))
        self.assertEqual(before, [batch_facts.write_facts(batch, run["id"]) for run in runs])
        self.assertEqual(0, facts.snapshots(runs)["active"])
        self.assertEqual(["pre", "memory", "memory", "memory", "memory", "final"],
                         [phase for phase, _ in phases])
        self.assertEqual(2, len(phases[-1][1]))
        self.assertTrue(all(run["status"] == "running" for run in phases[-1][1]))

    def test_group_success_has_one_pre_and_one_fresh_final(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        with facts.group_proof() as phases:
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual(2, sum(bool(row) for row in results))
            self.assertEqual(1, sum(phase == "pre" for phase, _ in phases))
            self.assertEqual(1, sum(phase == "final" for phase, _ in phases))
        finally:
            self.cleanup_results(results)

    def test_fresh_final_detects_external_tail_change_without_local_generation(self):
        with self.pending_settlement(settlements, "cleanup_blocks_permit", "resource_pending") as original:
            batch, runs = batch_facts.prepare(self.account_ids[1:3])
            before = [batch_facts.write_facts(batch, run["id"]) for run in runs]
            with facts.change_tail_before_final(original) as changed:
                results = operation_run_admission.admit_operation_runs(runs)
            self.assertTrue(changed)
            self.assertEqual([False, False], [bool(row) for row in results])
            self.assertEqual(before, [batch_facts.write_facts(batch, run["id"]) for run in runs])
            self.assertEqual(0, facts.snapshots(runs)["active"])
