"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from types import SimpleNamespace
from unittest.mock import patch
from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementConflict
from core.runtime.readiness import component_ready
from core.storage.operations import settlements


class CleanupScannerDiagnosticTestsPart3:
    def test_nonblocking_handedoff_error_is_unready_but_does_not_block_owned_drain(self):
        diagnostic = {"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
                      "error_code": "settlement_storage_permission_denied", "blocks_permit": False,
                      "age_seconds": 44}
        with patch.object(settlements, "run_cleanup_once", return_value=diagnostic):
            settlement._scan_domains()
        status = settlement.runtime_status()
        self.assertFalse(component_ready("settlement", status))
        self.assertEqual(0, status["counts"]["unverified_scan_pending"])
        self.assertEqual(1, status["durable_cleanup_errors"])
        self.assertGreaterEqual(status["oldest_age_seconds"], 44)
        self.assertTrue(settlement.drain_runtime(self.clock.value + 1))

    def test_real_context_cached_receipt_allows_only_exact_blocked_action_retry(self):
        from core.operations import task_gateway as gateway
        execution = SimpleNamespace(permit_id="original-permit", execution_id="original-execution",
                                    settlement_domain=self.domain, released=False)
        ticket = dict(permit_id=execution.permit_id, execution_id=execution.execution_id,
                      domain_id=self.domain.domain_id, run_id=29, task_id=31, ticket_id="original-ticket")
        execution.settlement_ticket = ticket
        item = settlement.register_execution(execution, ticket)
        with patch.object(gateway, "_current_settlement_execution", return_value=execution):
            context = gateway.OperationHandlerContext({"id": 29, "task_id": 31},
                                                       execution_id=execution.execution_id)
        def submit(frozen, **kwargs):
            return {"transition_id": frozen.transition_id, "request_digest": frozen.request_digest,
                    "receipt_id": 23, "actual_result": {"status": "success", "result_summary": {}}}
        with patch.object(settlements, "submit_intent", side_effect=submit):
            context.finish(status="success")
        item.callback_exited = item.release_requested = True
        item._blocked_cleanup = {"cleanup_id": 17, "receipt_id": 23, "run_uuid": "original-run",
                                "execution_id": execution.execution_id, "permit_id": execution.permit_id,
                                "action_kind": "resource_release", "resource_identity": "original-resource"}
        item.error_code = item._blocked_error = "settlement_storage_permission_denied"
        original_receipt = dict(context._settlement_receipt)
        for field in ("transition_id", "request_digest", "receipt_id"):
            context._settlement_receipt = {**original_receipt, field: "foreign"}
            with self.subTest(field=field), self.assertRaises(OperationSettlementConflict):
                context.finish(status="success")
        context._settlement_receipt = original_receipt
        retried = []
        def rearm(**kwargs):
            retried.append(kwargs["identity"]["cleanup_id"])
            return {"state": "pending"}
        with patch.object(settlements, "retry_cleanup", side_effect=rearm), \
                patch.object(settlements, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlements, "mark_cleanup_handoff", return_value=True), \
                patch.object(settlements, "run_cleanup_once", return_value={"state": "done"}), \
                patch.object(settlements, "cleanup_blocks_permit", return_value=False), \
                patch.object(settlements, "submit_intent", side_effect=AssertionError("business resubmit forbidden")), \
                patch.object(settlement, "_release_execution",
                             side_effect=lambda *args: setattr(execution, "released", True)):
            context.finish(status="success")
        self.assertEqual([17], retried)
        self.assertTrue(execution.released)
