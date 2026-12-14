"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from types import SimpleNamespace
from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementConflict, OperationSettlementFenced, seal_intent


class PersistentSettlementFaultTestsPart2:
    def test_conflicting_terminal_and_original_identity_are_rejected_without_new_submit(self):
        self.fail_once()
        attempts = len(self.calls)
        changed = seal_intent(kind="terminal", origin=self.ticket, payload={"status": "failed"})
        with self.assertRaises(OperationSettlementConflict):
            settlement.settle(self.execution, changed, self.submit)
        self.assertEqual(attempts, len(self.calls))
        other = SimpleNamespace(permit_id="unregistered-permit", execution_id=self.execution.execution_id)
        with self.assertRaises(OperationSettlementFenced):
            settlement.settle(other, self.intent, self.submit)
        self.assertEqual(attempts, len(self.calls))
        self.assertIs(settlement.responsibility(self.execution).intent, self.intent)
        self.assertFalse(self.execution.released)
