"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from time import sleep
from unittest.mock import patch
from core.operations import settlement, task_gateway


class SettlementClaimReadinessTestsPart2:
    def test_overdue_release_blocks_probe_and_claim_until_original_permit_is_released(self):
        candidate = self.create_run(1)
        budget = 1.0
        with patch.object(settlement, "_ATTEMPT_SECONDS", budget):
            with self.pending_settlement(settlement, "_release_execution", "permit_pending"):
                self.probe(200)
                sleep(budget)
                detail = self.probe(503)
                self.assertEqual("settlement_io_timeout", detail["error_code"])
                self.assert_queued(candidate)
        self.probe(200)
        admitted = task_gateway.admit_operation_run(candidate)
        self.assertTrue(admitted, admitted.blocked_by)
        result = task_gateway.execute_admitted(admitted.context, lambda: self.finish(admitted.context))
        self.assertEqual("success", result["status"])
        self.fixture.wait_for_execution_released(admitted.context)
