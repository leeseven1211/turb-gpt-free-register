"""真实 COMMIT 后的 fatal 回执丢失必须保留完整宽组并原样抛出。"""
from core.operations import managed_admission_recovery, operation_run_admission
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_admission as admission_facts
from tests.storage_support import managed_admission_capacity as capacity
from tests.storage_support import managed_admission_fatal as fatal
from tests.storage_support import managed_admission_set_write as write_facts
from tests.storage_support import managed_admission_wide as wide
from tests.storage_support import managed_claim_fast as batch_facts


class ManagedAdmissionFatalPostgresTests(SettlementClaimReadinessCase):
    def test_last_real_registration_fatal_keeps_all_sixty_four_committed_executions(self):
        for failure_type in (KeyboardInterrupt, SystemExit):
            with self.subTest(failure=failure_type.__name__):
                batch, runs = batch_facts.prepare(write_facts.new_accounts(64))
                failure = failure_type("合成第六十四项真实登记中断")
                with capacity.policy_limits(global_workers=64, type_workers=64, batch_ids=[batch], batch_workers=64), \
                        fatal.fail_last_registration(failure, count=64), self.assertRaises(failure_type) as raised:
                    operation_run_admission.admit_operation_runs(runs)
                self.assertIs(failure, raised.exception)
                self.assertEqual(64, len(failure.admission_results))
                self.assertEqual(64, len(failure.execution_contexts))
                self.assertTrue(all(item.get("permit_id") for item in failure.admission_results))
                self.assertEqual([run["id"] for run in runs],
                                 [execution.claimed_run["id"] for execution in failure.execution_contexts])
                self.assertEqual(64, admission_facts.snapshots(runs)["active"])
                self.assertEqual(1, managed_admission_recovery.status_pending())
                self.assertEqual(0, wide.drain_wide_pending())
                for execution in tuple(self.fixture.contexts.values()):
                    self.fixture.wait_for_execution_released(execution)
                self.assertEqual(0, admission_facts.snapshots(runs)["active"])

    def test_committed_wide_ack_fatal_keeps_all_original_tickets_and_can_be_resolved(self):
        for failure_type in (KeyboardInterrupt, SystemExit):
            with self.subTest(failure=failure_type.__name__):
                batch, runs = batch_facts.prepare(write_facts.new_accounts(50))
                failure = failure_type("合成真实提交后致命回执丢失")
                with capacity.policy_limits(global_workers=50, type_workers=50, batch_ids=[batch], batch_workers=50), \
                        fatal.lost_committed_ack(failure), self.assertRaises(failure_type) as raised:
                    operation_run_admission.admit_operation_runs(runs)
                self.assertIs(failure, raised.exception)
                self.assertTrue(failure.commit_uncertain)
                raw = failure.admission_results
                self.assertEqual(50, len(raw))
                self.assertTrue(all(item.get("permit_id") and item.get("settlement_ticket") for item in raw))
                self.assertEqual([run["id"] for run in runs], [item["claimed_run"]["id"] for item in raw])
                self.assertEqual(50, admission_facts.snapshots(runs)["active"])
                self.assertEqual("committed", admission_facts.resolved(raw)["state"])
                self.assertEqual(1, managed_admission_recovery.status_pending())
                self.assertEqual(0, wide.drain_wide_pending())
                for execution in tuple(self.fixture.contexts.values()):
                    self.fixture.wait_for_execution_released(execution)
                self.assertEqual(0, admission_facts.snapshots(runs)["active"])
