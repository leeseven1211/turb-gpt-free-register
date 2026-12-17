"""真实三项提交后中段登记失败，整组身份仍可精确补偿。"""
from time import monotonic
from unittest.mock import patch

from core.operations import managed_admission_recovery as recovery
from core.operations import operation_run_admission, permit_runtime, settlement
from core.operations.concurrency_policy import ConcurrencyStoreUnavailable
from core.runtime.process import get_runtime_context
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_claim_fast as batch_facts
from tests.storage_support import managed_admission as facts
from tests.storage_support.counted_admission_native import complete_test_group


class CountedAdmissionNativeTests(SettlementClaimReadinessCase):
    def test_middle_registration_failure_keeps_every_committed_context_without_starting_callbacks(self):
        self.assertEqual({"pending": 0, "inflight": 0}, recovery.runtime_counts())
        _, runs = batch_facts.prepare(self.account_ids)
        original = settlement.register_execution
        attempts = []

        def fail_second(context, ticket):
            attempts.append(context)
            if len(attempts) == 2:
                raise RuntimeError("合成第二项登记失败")
            return original(context, ticket)

        with complete_test_group(), patch.object(settlement, "register_execution", fail_second):
            with self.assertRaises(ConcurrencyStoreUnavailable) as raised:
                operation_run_admission.admit_operation_runs(runs)
        contexts = raised.exception.execution_contexts
        try:
            self.assertEqual(3, len(contexts))
            self.assertEqual(3, len(raised.exception.admission_results))
            self.assertEqual(3, facts.snapshots(runs)["active"])
            self.assertEqual(["running"] * 3, [row["status"] for row in facts.snapshots(runs)["runs"]])
            self.assertEqual(1, len(settlement._EXPECTED))
            self.assertEqual(0, settlement._RESERVATIONS)
            self.assertEqual({"pending": 1, "inflight": 0}, recovery.runtime_counts())
            self.assertIn("managed_admission_pending", get_runtime_context().admission.reasons())
            for context in contexts:
                item = settlement.responsibility(context)
                self.assertTrue(item is None or not item._callback_started)
        finally:
            self.assertTrue(permit_runtime.drain_admissions(monotonic() + 5))
            for context in contexts:
                self.fixture.wait_for_execution_released(context)
        self.assertEqual(0, facts.snapshots(runs)["active"])
        self.assertEqual(["queued"] * 3, [row["status"] for row in facts.snapshots(runs)["runs"]])
        self.assertEqual({"pending": 0, "inflight": 0}, recovery.runtime_counts())
        self.assertEqual(0, settlement._RESERVATIONS)
