"""真实 PostgreSQL 核对普通受管组写及整组回滚后逐项回退。"""
from unittest.mock import patch

from core.operations import operation_run_admission
from core.operations.concurrency_policy import ConcurrencyStoreUnavailable
from tests.operations import test_managed_admission_postgres as original
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_admission_set_write as facts
from tests.storage_support import managed_claim_fast as batch_facts


class ManagedAdmissionSetWriteTests(SettlementClaimReadinessCase):
    cleanup_results = original.ManagedAdmissionPostgresTests.cleanup_results

    def test_two_new_runs_use_one_group_write_without_scalar_grant(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        before = batch_facts.chain_facts(batch)
        with patch("core.storage.operations.managed_admission._grant",
                   side_effect=AssertionError("普通新候选不应退回逐项认领")):
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual(2, sum(bool(row) for row in results))
            self.assertEqual([1, 1], facts.complete_facts(runs)["events"])
            self.assertEqual([4, 4], facts.complete_facts(runs)["scopes"])
            self.assertEqual(0, facts.complete_facts(runs)["requests"])
            self.assertEqual([value + 1 for value in before["revisions"]],
                             batch_facts.chain_facts(batch)["revisions"])
        finally:
            self.cleanup_results(results)

    def test_suppressed_sink_rolls_back_entire_transaction_without_scalar_retry(self):
        for table in ("operation_tasks", "operation_events", "operation_batch_target_rounds",
                      "operation_projection_outbox", "operation_execution_permits", "operation_execution_permit_scopes",
                      "operation_execution_requests"):
            with self.subTest(table=table):
                batch, runs = batch_facts.prepare(facts.new_accounts())
                self.assertEqual(2, len(runs))
                before = [batch_facts.write_facts(batch, run["id"]) for run in runs]
                with facts.skip_first_sink(table), facts.scalar_grants() as scalar:
                    with self.assertRaises(ConcurrencyStoreUnavailable):
                        operation_run_admission.admit_operation_runs(runs)
                self.assertEqual([], scalar)
                self.assertEqual(before, [batch_facts.write_facts(batch, run["id"]) for run in runs])
                self.assertEqual([0, 0], facts.complete_facts(runs)["events"])
                self.assertEqual([0, 0], facts.complete_facts(runs)["scopes"])
                self.assertEqual(0, facts.complete_facts(runs)["requests"])

    def test_existing_exact_outbox_rolls_back_then_keeps_scalar_conflict_tolerance(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        batch_facts.seed_next_outbox(batch)
        with facts.scalar_grants() as scalar:
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertEqual(2, sum(bool(row) for row in results))
            self.assertEqual([run["id"] for run in runs], scalar)
            self.assertEqual([1, 1], facts.complete_facts(runs)["events"])
        finally:
            self.cleanup_results(results)

    def test_busy_first_lease_keeps_second_candidate_after_group_retry(self):
        batch, runs = batch_facts.prepare(self.account_ids[:2])
        before = batch_facts.write_facts(batch, runs[0]["id"])
        batch_facts.occupy_account(runs[0])
        with facts.scalar_grants() as scalar:
            results = operation_run_admission.admit_operation_runs(runs)
        try:
            self.assertFalse(results[0])
            self.assertEqual(("account_busy",), results[0].blocked_by)
            self.assertTrue(results[1])
            self.assertEqual([run["id"] for run in runs], scalar)
            self.assertEqual(before["run"], batch_facts.write_facts(batch, runs[0]["id"])["run"])
            self.assertEqual([0, 1], facts.complete_facts(runs)["events"])
        finally:
            self.cleanup_results(results)

    def test_scalar_permit_and_scope_suppression_cannot_publish_ticket(self):
        for table in ("operation_execution_permits", "operation_execution_permit_scopes"):
            with self.subTest(table=table):
                batch, runs = batch_facts.prepare(facts.new_accounts(1))
                before = batch_facts.write_facts(batch, runs[0]["id"])
                with facts.skip_first_sink(table), self.assertRaises(ConcurrencyStoreUnavailable):
                    operation_run_admission.admit_operation_runs(runs)
                self.assertEqual(before, batch_facts.write_facts(batch, runs[0]["id"]))
                self.assertEqual([0], facts.complete_facts(runs)["scopes"])
