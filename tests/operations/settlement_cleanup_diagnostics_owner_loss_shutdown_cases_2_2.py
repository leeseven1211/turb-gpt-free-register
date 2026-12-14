"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from types import SimpleNamespace
from unittest.mock import patch
from psycopg import OperationalError, errors
from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementFenced, seal_intent
from core.runtime.readiness import component_ready
from core.storage.operations import settlements, settlement_cleanup_worker
from tests.operations.settlement_cleanup_diagnostics_support import (
    domain_for,
    job_for,
)


class CleanupScannerDiagnosticTestsPart2:
    def test_owner_loss_shutdown_still_waits_for_inflight_work_after_read_timeout(self):
        self._read_timeout()
        with settlement.reserve_admission() as granted:
            self.assertTrue(granted)
            self._begin_owner_loss_shutdown()
            self.assertFalse(settlement.drain_runtime(self.clock.value))
        with patch.object(settlement, "_SCAN_INFLIGHT", 1):
            self.assertFalse(settlement.drain_runtime(self.clock.value))
        execution = SimpleNamespace(permit_id="live-permit", execution_id="live-execution")
        settlement.register_execution(execution, vars(execution).copy())
        self.assertTrue(settlement.callback_started(execution))
        self.assertFalse(settlement.drain_runtime(self.clock.value))

    def test_owner_retry_rejects_ambiguous_work_but_can_recheck_with_read_only_scan_error(self):
        self._read_timeout()
        self.assertTrue(settlement.idle_for_owner_retry())
        with patch.object(settlement, "_SCAN_INFLIGHT", 1):
            self.assertFalse(settlement.idle_for_owner_retry())
        with settlement.reserve_admission() as granted:
            self.assertTrue(granted)
            self.assertFalse(settlement.idle_for_owner_retry())
        self.clock.value += 1
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", side_effect=OperationalError("private")):
            settlement._scan_domains()
        self.assertFalse(settlement.idle_for_owner_retry())

    def test_paused_owner_neither_claims_local_work_nor_starts_durable_scans(self):
        self.gate.block("owner_probe_paused")
        with settlement.reserve_admission() as granted:
            self.assertFalse(granted)
        with patch.object(settlements, "run_cleanup_once") as scan, \
                patch.object(settlements, "retry_cleanup") as retry:
            settlement._scan_domains()
            with self.assertRaises(OperationSettlementFenced):
                settlement.retry_cleanup(domain=self.domain, identity={})
        scan.assert_not_called()
        retry.assert_not_called()

    def test_real_dispatcher_blocked_return_makes_empty_registry_unready(self):
        row = job_for(self.domain)
        with patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=row), \
                patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlement_cleanup_worker, "_execute_cleanup", side_effect=errors.InsufficientPrivilege("secret")), \
                patch.object(settlement_cleanup_worker, "_complete_cleanup", return_value=True):
            settlement._scan_domains()
        status = settlement.runtime_status()
        self.assertFalse(component_ready("settlement", status))
        self.assertEqual("settlement_storage_permission_denied", status["cleanup_scan_error_code"])
        self.assertGreaterEqual(status["counts"]["unverified_scan_pending"], 1)
        self.assertIn("settlement", self.gate.blocked)

    def test_successful_other_domain_does_not_clear_blocked_domain_diagnostic(self):
        other = domain_for("other")
        settlement._DOMAINS[other.domain_id] = other
        outcomes = [{"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
                     "error_code": "settlement_storage_permission_denied"}, None]
        with patch.object(settlements, "run_cleanup_once", side_effect=outcomes):
            settlement._scan_domains()
        status = settlement.runtime_status()
        self.assertEqual("settlement_storage_permission_denied", status["cleanup_scan_error_code"])
        self.assertFalse(component_ready("settlement", status))

    def test_new_consumer_discovers_persistent_block_without_eligible_job(self):
        self.assertTrue(callable(getattr(settlements, "cleanup_diagnostics", None)),
                        "storage needs bounded persistent blocked readback")
        diagnostic = {"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
                      "error_code": "settlement_storage_permission_denied", "blocks_permit": True}
        with patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=None), \
                patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[diagnostic]):
            settlement._scan_domains()
        self.assertFalse(component_ready("settlement", settlement.runtime_status()))

    def test_capability_restart_preserves_durable_block_and_retry_gate_across_domains(self):
        from core.runtime.context import AdmissionGate
        gate = AdmissionGate()
        gate.unblock("startup")
        diagnostic = {"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
                      "error_code": "settlement_storage_permission_denied", "blocks_permit": True,
                      "retry_after_seconds": 5.0,
                      "identity": {"permit_id": "original-permit", "execution_id": "original-execution"}}
        with patch.object(settlement, "_ADMISSION", gate):
            with patch.object(settlements, "run_cleanup_once", return_value=diagnostic):
                settlement._scan_domains()
            next_attempt = settlement._SCAN_NEXT[self.domain.domain_id]
            with patch.object(settlements, "verify_domain", return_value={"schema_version": 1}):
                self.assertTrue(settlement.start_runtime(domain=self.domain))
            self.assertFalse(gate.is_open())
            self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])
            self.assertEqual(next_attempt, settlement._SCAN_NEXT[self.domain.domain_id])
            self.assertEqual(diagnostic["identity"],
                             settlement._SCAN_DIAGNOSTICS[self.domain.domain_id]["identity"])
            other = domain_for("healthy_other")
            settlement._DOMAINS[other.domain_id] = other
            with patch.object(settlements, "run_cleanup_once", return_value=None):
                settlement._scan_domains()
            self.assertFalse(component_ready("settlement", settlement.runtime_status()))
            self.assertFalse(gate.is_open())
            self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])

    def test_explicit_retry_cannot_rearm_stopped_or_owner_lost_runtime(self):
        self.assertTrue(callable(getattr(settlement, "retry_cleanup", None)),
                        "an explicit guarded cleanup remediation entry is required")
        self.assertTrue(callable(getattr(settlements, "retry_cleanup", None)))
        with patch.object(settlements, "retry_cleanup", side_effect=AssertionError("must reject before DB")):
            settlement._STOP = True
            with self.assertRaises(OperationSettlementFenced):
                settlement.retry_cleanup(domain=self.domain, identity={})
            settlement._STOP = False
            self.gate.block("owner_lost")
            with self.assertRaises(OperationSettlementFenced):
                settlement.retry_cleanup(domain=self.domain, identity={})

    def test_explicit_retry_rejects_incomplete_identity_before_repository_io(self):
        self.assertTrue(callable(getattr(settlements, "retry_cleanup", None)))
        with self.assertRaises((OperationSettlementFenced, ValueError)):
            settlements.retry_cleanup(domain=self.domain, identity={})

    def test_owned_progress_consumes_real_dispatcher_block_and_same_intent_rearms_only_it(self):
        execution = SimpleNamespace(permit_id="original-permit", execution_id="original-execution",
                                    settlement_domain=self.domain, released=False)
        ticket = dict(permit_id=execution.permit_id, execution_id=execution.execution_id,
                      domain_id=self.domain.domain_id)
        item = settlement.register_execution(execution, ticket)
        intent = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"})
        item.intent = intent
        item._receipt = {"transition_id": intent.transition_id}
        item.callback_exited = item.release_requested = True
        item._durable_pending = True
        job = job_for(self.domain)
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=job), \
                patch.object(settlement_cleanup_worker, "_execute_cleanup", side_effect=errors.InsufficientPrivilege("private")), \
                patch.object(settlement_cleanup_worker, "_complete_cleanup", return_value=True), \
                patch.object(settlements, "mark_cleanup_handoff", return_value=True):
            settlement._progress(item)
        self.assertEqual("settlement_storage_permission_denied", item._blocked_error)
        self.assertFalse(execution.released)
        original_identity = dict(item._blocked_cleanup)
        self.assertEqual(17, original_identity["cleanup_id"])
        retries = []
        def retry(**kwargs):
            retries.append(dict(kwargs["identity"]))
            return {"state": "pending"}
        def release(*args):
            execution.released = True
        with patch.object(settlements, "retry_cleanup", side_effect=retry), \
                patch.object(settlements, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlements, "mark_cleanup_handoff", return_value=True), \
                patch.object(settlements, "run_cleanup_once", return_value={"state": "done"}), \
                patch.object(settlements, "cleanup_blocks_permit", return_value=False), \
                patch.object(settlement, "_release_execution", side_effect=release):
            receipt = settlement.settle(execution, intent, lambda *args: self.fail("business resubmit forbidden"))
        self.assertEqual(intent.transition_id, receipt["transition_id"])
        self.assertEqual([original_identity], retries)
        self.assertTrue(execution.released)
        self.assertEqual("", item._blocked_error)

    def test_owner_lost_does_not_leave_resolved_transport_scan_block_after_owned_compensation(self):
        execution = SimpleNamespace(permit_id="original-permit", execution_id="original-execution",
                                    settlement_domain=self.domain, released=False)
        ticket = dict(permit_id=execution.permit_id, execution_id=execution.execution_id,
                      domain_id=self.domain.domain_id)
        item = settlement.register_execution(execution, ticket)
        item.intent = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"})
        item._receipt = {"transition_id": item.intent.transition_id}
        item.callback_exited = item.release_requested = item._durable_pending = True
        settlement._SCAN_BLOCKED[self.domain.domain_id] = "settlement_storage_unavailable"
        self.gate.block("owner_lost")
        with patch.object(settlements, "mark_cleanup_handoff", return_value=True), \
                patch.object(settlements, "run_cleanup_once", return_value=None), \
                patch.object(settlements, "cleanup_blocks_permit", return_value=False), \
                patch.object(settlement, "_release_execution",
                             side_effect=lambda *args: setattr(execution, "released", True)):
            settlement._progress(item)
        self.assertTrue(execution.released)
        self.assertEqual(0, settlement.active_counts()["unverified_scan_pending"])
        self.assertIn("owner_lost", self.gate.blocked)

    def test_scoped_nonblocking_failure_cannot_erase_known_foreign_blocking_action(self):
        foreign = {"cleanup_id": 71, "state": "reconciliation_required", "blocked": True,
                   "error_code": "settlement_storage_permission_denied", "blocks_permit": True,
                   "identity": {"permit_id": "foreign-permit", "execution_id": "foreign-execution"}}
        with patch.object(settlements, "run_cleanup_once", return_value=foreign):
            settlement._scan_domains()
        execution = SimpleNamespace(permit_id="original-permit", execution_id="original-execution",
                                    settlement_domain=self.domain, released=False)
        ticket = dict(permit_id=execution.permit_id, execution_id=execution.execution_id,
                      domain_id=self.domain.domain_id)
        item = settlement.register_execution(execution, ticket)
        item.intent = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"})
        item._receipt = {"transition_id": item.intent.transition_id}
        item.callback_exited = item.release_requested = item._durable_pending = True
        self.gate.block("owner_lost")
        scoped = {"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
                  "error_code": "settlement_storage_permission_denied", "blocks_permit": False,
                  "identity": {"permit_id": execution.permit_id, "execution_id": execution.execution_id}}
        with patch.object(settlements, "mark_cleanup_handoff", return_value=True), \
                patch.object(settlements, "run_cleanup_once", return_value=scoped), \
                patch.object(settlements, "cleanup_blocks_permit", return_value=False), \
                patch.object(settlement, "_release_execution",
                             side_effect=lambda *args: setattr(execution, "released", True)):
            settlement._progress(item)
        self.assertTrue(execution.released)
        self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])
        self.assertEqual("foreign-permit",
                         settlement._SCAN_DIAGNOSTICS[self.domain.domain_id]["identity"]["permit_id"])
        self.assertFalse(settlement.drain_runtime(self.clock.value))

    def test_retry_one_job_does_not_hide_another_block_in_same_domain(self):
        diagnostic = {"cleanup_id": 18, "state": "reconciliation_required", "blocked": True,
                      "error_code": "settlement_storage_permission_denied"}
        settlement._SCAN_BLOCKED[self.domain.domain_id] = diagnostic["error_code"]
        with patch.object(settlements, "retry_cleanup", return_value={"state": "pending"}), \
                patch.object(settlements, "cleanup_diagnostics", return_value=[diagnostic]):
            settlement.retry_cleanup(domain=self.domain, identity={"cleanup_id": 17})
        self.assertFalse(component_ready("settlement", settlement.runtime_status()))
