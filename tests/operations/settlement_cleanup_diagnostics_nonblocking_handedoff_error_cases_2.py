"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from types import SimpleNamespace
from unittest.mock import patch
from psycopg import OperationalError, errors
from core.operations import settlement
from core.operations.settlement_contracts import (
    CleanupDiagnosticReadUnavailable, OperationSettlementConflict, seal_intent,
)
from core.runtime import readiness
from core.runtime.readiness import component_ready
from core.storage import runtime_workers
from core.storage.operations import settlements
from tests.storage_support.settlement_faults import unknown_sqlstate_error


class CleanupScannerDiagnosticTestsPart3:
    def _nonblocking_scan(self, code="settlement_cleanup_waiting"):
        diagnostic = {"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
                      "error_code": code, "blocks_permit": False,
                      "age_seconds": 44, "retry_after_seconds": 5,
                      "identity": {"permit_id": "original-permit", "execution_id": "original-execution"}}
        self.clock.value += 6
        with patch.object(settlements, "run_cleanup_once", return_value=diagnostic):
            settlement._scan_domains()
        return diagnostic

    def _claim_for_account(self, account=2, family="openai_interactive"):
        return settlement.claim_allowed("operation_run:73", [
            {"kind": "account", "key": f"{account}:{family}", "limit": 1},
        ], conn=None, claimed={"id": 73, "account_id": account, "resource_family": family})

    def test_nonblocking_handedoff_error_stays_visible_without_blocking_owned_drain(self):
        self._nonblocking_scan("settlement_storage_permission_denied")
        status = settlement.runtime_status()
        self.assertTrue(component_ready("settlement", status))
        self.assertEqual("", status["error_code"])
        self.assertEqual("settlement_storage_permission_denied", status["cleanup_scan_error_code"])
        self.assertEqual(0, status["counts"]["unverified_scan_pending"])
        self.assertEqual(1, status["durable_cleanup_errors"])
        self.assertEqual("blocked", status["cleanup_recovery_stage"])
        self.assertGreaterEqual(status["oldest_age_seconds"], 44)
        self.assertTrue(settlement.drain_runtime(self.clock.value + 1))

    def test_explicit_nonblocking_diagnostics_preserve_retry_and_allow_claims(self):
        codes = sorted(settlement._PERMANENT_CODES | {
            "settlement_storage_unavailable", "settlement_cleanup_waiting",
        })
        for code in codes:
            with self.subTest(code=code):
                diagnostic = self._nonblocking_scan(code)
                detail = dict(settlement._SCAN_DIAGNOSTICS[self.domain.domain_id])
                due = settlement._SCAN_NEXT[self.domain.domain_id]
                self.assertNotIn("settlement", self.gate.blocked)
                self.assertTrue(self._claim_for_account())
                status = settlement.runtime_status()
                self.assertTrue(status["healthy"])
                self.assertEqual("", status["error_code"])
                self.assertEqual(code, status["cleanup_scan_error_code"])
                self.assertEqual({self.domain.domain_id: code}, settlement._SCAN_BLOCKED)
                self.assertEqual(detail, settlement._SCAN_DIAGNOSTICS[self.domain.domain_id])
                self.assertEqual(diagnostic["identity"], detail["identity"])
                self.assertTrue(detail["durable"])
                self.assertEqual(self.clock.value + 5, due)
                self.assertEqual(due, settlement._SCAN_NEXT[self.domain.domain_id])

    def test_nonblocking_diagnostic_survives_heartbeat_without_blocking_remote_readiness(self):
        self._nonblocking_scan()
        components = {name: {"started": True, "alive": True}
                      for name in readiness.REQUIRED_COMPONENTS}
        components["config_observer"]["state"] = "applied"
        components["settlement"] = settlement.runtime_status()
        ready = readiness.execution_ready(state="running", admission_open=not self.gate.blocked,
                                          owner_valid=True, components=components)
        self.assertTrue(ready)
        normalized = runtime_workers.normalize_status({"state": "running", "ready": ready,
            "components": components, "applied_db_revision": 1})
        remote = readiness.remote_status({**normalized, "release": "release", "owner_nonce": "nonce",
            "generation": 1}, expected_release="release", required_db_revision=1)
        self.assertTrue(remote["ready"])
        self.assertEqual("settlement_cleanup_waiting",
                         remote["components"]["settlement"]["cleanup_scan_error_code"])

    def test_missing_scan_detail_and_explicit_blocking_cleanup_keep_admission_closed(self):
        codes = sorted(settlement._PERMANENT_CODES | {
            "settlement_storage_unavailable", "settlement_cleanup_waiting",
        })
        for code in codes:
            for detail in ({}, {"blocks_permit": True, "durable": True}):
                with self.subTest(code=code, detail=detail), \
                        patch.object(settlement, "_SCAN_BLOCKED", {self.domain.domain_id: code}), \
                        patch.object(settlement, "_SCAN_DIAGNOSTICS", {self.domain.domain_id: detail}), \
                        patch.object(settlement, "_SCAN_ERROR", code):
                    settlement._update_admission()
                    status = settlement.runtime_status()
                    self.assertIn("settlement", self.gate.blocked)
                    self.assertFalse(self._claim_for_account())
                    self.assertFalse(component_ready("settlement", status))
                    self.assertEqual(code, status["error_code"])
                    self.assertEqual(1, status["counts"]["unverified_scan_pending"])

    def test_new_unknown_scan_failure_overrides_previous_nonblocking_diagnostic(self):
        for error in (OperationalError("private"), errors.InsufficientPrivilege("private"),
                      unknown_sqlstate_error(), CleanupDiagnosticReadUnavailable(diagnostics=({
                          "blocks_permit": False, "error_code": "settlement_cleanup_waiting"},))):
            with self.subTest(error=type(error).__name__):
                self._nonblocking_scan()
                self.clock.value += 6
                with patch.object(settlements, "run_cleanup_once", side_effect=error):
                    settlement._scan_domains()
                self.assertFalse(component_ready("settlement", settlement.runtime_status()))
                self.assertIn("settlement", self.gate.blocked)
                self.assertFalse(self._claim_for_account())
                self.assertTrue(settlement._SCAN_DIAGNOSTICS[self.domain.domain_id]["requires_domain_scan"])
                self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])
                settlement._SCAN_BLOCKED.clear()
                settlement._SCAN_DIAGNOSTICS.clear()

    def test_orphan_scan_error_is_still_unhealthy(self):
        with patch.object(settlement, "_SCAN_ERROR", "settlement_storage_unavailable"):
            status = settlement.runtime_status()
        self.assertEqual("settlement_storage_unavailable", status["error_code"])
        self.assertFalse(component_ready("settlement", status))

    def test_empty_read_failure_after_nonblocking_diagnostic_requires_full_domain_rescan(self):
        diagnostic = self._nonblocking_scan()
        self.clock.value += 6
        with patch.object(settlements, "run_cleanup_once", side_effect=CleanupDiagnosticReadUnavailable()):
            settlement._scan_domains()
        detail = settlement._SCAN_DIAGNOSTICS[self.domain.domain_id]
        self.assertTrue(detail.get("requires_domain_scan"))
        self.assertTrue(detail["blocks_permit"])
        self.assertEqual(diagnostic["identity"], detail["identity"])
        self.assertEqual(diagnostic["error_code"], settlement._SCAN_BLOCKED[self.domain.domain_id])
        self.assertFalse(self._claim_for_account())
        self.assertFalse(component_ready("settlement", settlement.runtime_status()))
        for unfinished in (True, False):
            with self.subTest(unfinished=unfinished):
                self.clock.value += 6
                with patch.object(settlements, "run_cleanup_once", return_value=None), \
                        patch.object(settlements, "has_unfinished_blocking_cleanup", return_value=unfinished) as verify:
                    settlement._scan_domains()
                verify.assert_called_once()
                self.assertEqual(int(unfinished), settlement.active_counts()["unverified_scan_pending"])
                self.assertEqual(not unfinished, self._claim_for_account())
                self.assertEqual(not unfinished, component_ready("settlement", settlement.runtime_status()))
        self.assertNotIn(self.domain.domain_id, settlement._SCAN_BLOCKED)
        self.assertNotIn(self.domain.domain_id, settlement._SCAN_DIAGNOSTICS)

    def test_nonblocking_diagnostic_preserves_account_tail_scope_and_storage_recheck(self):
        self._nonblocking_scan()
        run = {"id": 29, "account_id": 1, "resource_family": "openai_interactive"}
        execution = SimpleNamespace(permit_id="tail-permit", execution_id="tail-execution",
                                    settlement_domain=self.domain, claimed_run=run)
        ticket = {"permit_id": execution.permit_id, "execution_id": execution.execution_id,
                  "domain_id": self.domain.domain_id, "run_id": run["id"], "execution_key": "operation_run:29"}
        item = settlement.register_execution(execution, ticket)
        item.intent = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"})
        item._account_scope = (1, "openai_interactive")
        settlement._update_admission()
        self.assertEqual({"settlement_scope"}, self.gate.blocked)
        with patch.object(settlement, "_scope_in_storage", return_value=True) as verify:
            self.assertFalse(self._claim_for_account(1))
            self.assertFalse(self._claim_for_account(2, "other_family"))
            self.assertTrue(self._claim_for_account())
        verify.assert_called_once_with(item, item._account_scope, conn=None,
                                       deadline=self.clock.value + settlement._ATTEMPT_SECONDS)
        with patch.object(settlement, "_scope_in_storage", return_value=False):
            self.assertFalse(self._claim_for_account())
        self.assertIsNone(item._account_scope)
        self.assertIn("settlement", self.gate.blocked)
        for field, value in (("_resource_mutations", 1),
                             ("_scope_error", "settlement_storage_unavailable")):
            with self.subTest(field=field), patch.object(item, field, value):
                item._account_scope = (1, "openai_interactive")
                settlement._update_admission()
                self.assertIn("settlement", self.gate.blocked)
                self.assertFalse(self._claim_for_account())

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
