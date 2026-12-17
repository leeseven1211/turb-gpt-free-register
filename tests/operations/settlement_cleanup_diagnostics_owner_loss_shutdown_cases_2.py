"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import MagicMock, patch
from psycopg import OperationalError, errors
from core.operations import settlement
from core.operations.settlement_contracts import seal_intent
from core.runtime.readiness import component_ready
from core.storage import postgres
from core.storage.operations import settlements, settlement_cleanup_worker
from tests.operations.settlement_cleanup_diagnostics_support import (
    _Admission,
    domain_for,
)
from tests.storage_support import settlement_orm_boundary as offline_orm


class CleanupScannerDiagnosticTestsPart1:
    def setUp(self):
        self.assertIsNone(settlement._CLEANUP_POOL)
        self.assertFalse(settlement._CLEANUP_FUTURES)
        self.stack = ExitStack()
        self.stack.enter_context(offline_orm.compiled_boundary())
        self.addCleanup(self.stack.close)
        self.domain = domain_for()
        self.gate = _Admission()
        self.clock = SimpleNamespace(value=100., monotonic=lambda: self.clock.value)
        for key, value in (
            ("_REGISTRY", {}), ("_EXPECTED", set()), ("_REGISTRY_ERROR", ""),
            ("_CARRIER_ERROR", ""), ("_DOMAINS", {self.domain.domain_id: self.domain}),
            ("_SCAN_BLOCKED", {}), ("_SCAN_NEXT", {}), ("_SCAN_FAILURES", {}),
            ("_SCAN_ERROR", ""), ("_SCAN_INFLIGHT", 0), ("_RESERVATIONS", 0), ("_STOP", False),
            ("_SCAN_DIAGNOSTICS", {}),
            ("_STOP_WITH_PENDING", False), ("_DEADLINE", None), ("_STARTED", True),
            ("_THREAD", SimpleNamespace(is_alive=lambda: True)), ("_ADMISSION", self.gate),
            ("_CLEANUP_POOL", None), ("_CLEANUP_FUTURES", {}), ("_CLEANUP_STOPPING", False),
        ):
            self.stack.enter_context(patch.object(settlement, key, value))
        self.stack.enter_context(patch.object(settlement, "time", self.clock))
        self.stack.enter_context(patch.object(postgres, "connect", side_effect=AssertionError("offline DB forbidden")))
        self.stack.enter_context(patch.object(postgres, "database_url", side_effect=AssertionError("offline config forbidden")))
        self.addCleanup(self.assert_no_cleanup_workers)

    def assert_no_cleanup_workers(self):
        # 本夹具手动驱动状态，恢复全局值前不允许遗留真实执行线程或 Future。
        self.assertIsNone(settlement._CLEANUP_POOL)
        self.assertFalse(settlement._CLEANUP_FUTURES)

    def _read_timeout(self):
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", side_effect=TimeoutError("private")), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup") as claim:
            settlement._scan_domains()
        claim.assert_not_called()

    def _begin_owner_loss_shutdown(self):
        self.gate.block("owner_lost")
        self.gate.block("draining")
        settlement.begin_shutdown(self.clock.value)

    def test_owner_loss_shutdown_can_exit_after_read_only_scan_timeout(self):
        self._read_timeout()
        self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])
        self.assertFalse(component_ready("settlement", settlement.runtime_status()))
        self.gate.block("owner_lost")
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self._begin_owner_loss_shutdown()
        self.assertTrue(settlement.drain_runtime(self.clock.value))
        self.assertEqual(0, settlement.drain_counts()["unverified_scan_pending"])
        self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])

        carrier = settlement._THREAD
        carrier.join = lambda timeout: setattr(carrier, "is_alive", lambda: False)
        self.assertTrue(settlement.stop_runtime(self.clock.value))
        self.assertEqual({"owner_lost", "draining", "settlement"}, self.gate.blocked)
        self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])

    def test_owner_loss_shutdown_still_blocks_on_known_cleanup_after_read_timeout(self):
        durable = {"state": "pending", "error_code": "settlement_storage_unavailable",
                   "blocks_permit": True, "identity": {"permit_id": "original-permit"}}
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[durable]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=None):
            settlement._scan_domains()
        self.clock.value += 1
        self._read_timeout()
        self._begin_owner_loss_shutdown()
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self.assertEqual(1, settlement.drain_counts()["unverified_scan_pending"])

    def test_owner_loss_shutdown_still_blocks_after_ambiguous_cleanup_claim(self):
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", side_effect=OperationalError("private")):
            settlement._scan_domains()
        self.clock.value += 1
        self._read_timeout()
        self._begin_owner_loss_shutdown()
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self.assertEqual(1, settlement.drain_counts()["unverified_scan_pending"])

    def test_owner_loss_shutdown_can_exit_after_candidate_read_unavailable(self):
        for boundary in ("checkout", "query"):
            with self.subTest(boundary=boundary):
                cursor = MagicMock()
                offline_orm.bind_cursor(cursor)
                cursor.execute.side_effect = TimeoutError("private")
                connect = MagicMock(side_effect=OperationalError("private") if boundary == "checkout" else None)
                connect.return_value.__enter__.return_value.cursor.return_value.__enter__.return_value = cursor
                with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                        patch.object(settlements._common, "_connect", connect):
                    settlement._scan_domains()
                self.assertEqual(1, settlement.active_counts()["unverified_scan_pending"])
                self.assertTrue(settlement.idle_for_owner_retry())
                if boundary == "query":
                    self.assertTrue(cursor.execute.call_args.args[0].lstrip().startswith("SELECT "))
                self._begin_owner_loss_shutdown()
                self.assertTrue(settlement.drain_runtime(self.clock.value))
                self.gate.unblock("owner_lost")
                self.gate.unblock("draining")
                self.assertTrue(settlement.end_shutdown(self.clock.value))
                self.clock.value += 1

    def test_candidate_read_failure_retains_durable_work_observed_in_same_scan(self):
        durable = {"state": "pending", "error_code": "settlement_storage_unavailable",
                   "blocked": False, "blocks_permit": True, "identity": {"permit_id": "original-permit"}}
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[durable]), \
                patch.object(settlements._common, "_connect", side_effect=TimeoutError("private")):
            settlement._scan_domains()
        self._begin_owner_loss_shutdown()
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self.assertEqual(durable["identity"], settlement._SCAN_DIAGNOSTICS[self.domain.domain_id]["identity"])

    def test_candidate_read_failure_does_not_assume_nonblocking_diagnostic_is_only_work(self):
        diagnostic = {"state": "pending", "blocked": False, "blocks_permit": False,
                      "error_code": "settlement_storage_unavailable"}
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[diagnostic]), \
                patch.object(settlements._common, "_connect", side_effect=TimeoutError("private")):
            settlement._scan_domains()
        self._begin_owner_loss_shutdown()
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self.assertEqual(1, settlement.drain_counts()["unverified_scan_pending"])

    def _assert_partial_scan_preserves_prior_block(self, *, ambiguous):
        observed = {"state": "pending", "error_code": "settlement_storage_unavailable", "blocked": False,
                    "blocks_permit": True, "identity": {"permit_id": "original-permit",
                                                        "execution_id": "original-execution"}}
        prior = {**observed, "identity": {"permit_id": "prior-permit", "execution_id": "prior-execution"}}
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[] if ambiguous else [prior]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=None,
                             side_effect=OperationalError("write result unknown") if ambiguous else None):
            settlement._scan_domains()
        self.clock.value += 1
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[observed]), \
                patch.object(settlements._common, "_connect", side_effect=TimeoutError("private")):
            settlement._scan_domains()
        execution = SimpleNamespace(**observed["identity"], settlement_domain=self.domain, released=False)
        ticket = {**observed["identity"], "domain_id": self.domain.domain_id}
        item = settlement.register_execution(execution, ticket)
        item.intent = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"})
        item._receipt = {"transition_id": item.intent.transition_id}
        item.callback_exited = item.release_requested = item._durable_pending = True
        self._begin_owner_loss_shutdown()
        with patch.object(settlements, "mark_cleanup_handoff", return_value=True), \
                patch.object(settlements, "run_cleanup_once", return_value=None), \
                patch.object(settlements, "cleanup_blocks_permit", return_value=False), \
                patch.object(settlement, "_release_execution",
                             side_effect=lambda *args: setattr(execution, "released", True)):
            settlement._progress(item)
        self.assertTrue(execution.released)
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self.assertEqual(1, settlement.drain_counts()["unverified_scan_pending"])
        expected = None if ambiguous else prior["identity"]
        actual = settlement._SCAN_DIAGNOSTICS[self.domain.domain_id].get("identity")
        self.assertEqual(expected, actual)

    def test_partial_scan_preserves_prior_cleanup_through_unrelated_owned_success(self):
        self._assert_partial_scan_preserves_prior_block(ambiguous=False)

    def test_partial_scan_preserves_ambiguous_claim_through_unrelated_owned_success(self):
        self._assert_partial_scan_preserves_prior_block(ambiguous=True)

    def test_owner_loss_shutdown_still_blocks_on_claim_write_timeout(self):
        reader, writer = MagicMock(), MagicMock()
        offline_orm.bind_connection(reader.__enter__.return_value)
        reader.__enter__.return_value.cursor.return_value.__enter__.return_value.fetchall.return_value = [
            {"id": 17, "handoff_receipt_id": 23},
        ]
        writer_cursor = writer.__enter__.return_value.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(writer.__enter__.return_value)
        writer_cursor.execute.side_effect = TimeoutError("write result unknown")
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlements._common, "_connect", side_effect=[reader, writer]):
            settlement._scan_domains()
        self.assertTrue(writer_cursor.execute.call_args.args[0].lstrip().startswith("UPDATE "))
        self._begin_owner_loss_shutdown()
        self.assertFalse(settlement.drain_runtime(self.clock.value))

    def test_empty_due_scan_keeps_ambiguous_claim_until_unfinished_work_is_checked(self):
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", side_effect=OperationalError("write result unknown")):
            settlement._scan_domains()
        connection = MagicMock()
        cursor = connection.__enter__.return_value.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(connection.__enter__.return_value)
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=None), \
                patch.object(settlements._common, "_connect", return_value=connection):
            cursor.fetchone.return_value = {"present": 1}
            self.clock.value += 1
            settlement._scan_domains()
            self.assertEqual(1, settlement.drain_counts()["unverified_scan_pending"])
            query, parameters = cursor.execute.call_args.args
            self.assertIn("blocks_permit", query)
            self.assertIn("excludes_done", offline_orm.unfinished_cleanup_features(query, parameters))
            self.assertIn("excludes_superseded", offline_orm.unfinished_cleanup_features(query, parameters))
            self.assertNotIn("claim_until", query)
            self.assertNotIn("next_attempt_at", query)
            self.assertEqual(self.domain.domain_id, parameters["domain_id_1"])
            cursor.fetchone.return_value = None
            self.clock.value += 1
            settlement._scan_domains()
        self.assertEqual(0, settlement.drain_counts()["unverified_scan_pending"])

    def test_owner_loss_shutdown_still_blocks_on_permanent_read_error(self):
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics",
                          side_effect=errors.InsufficientPrivilege("private")):
            settlement._scan_domains()
        self._begin_owner_loss_shutdown()
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self.assertEqual(1, settlement.drain_counts()["unverified_scan_pending"])

    def test_permanent_candidate_error_blocks_shutdown_after_nonblocking_cleanup(self):
        nonblocking = {"state": "pending", "blocked": False, "blocks_permit": False,
                       "error_code": "settlement_storage_unavailable"}
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[nonblocking]), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=None):
            settlement._scan_domains()
        self.assertEqual(0, settlement.drain_counts()["unverified_scan_pending"])
        self.clock.value += 1
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]), \
                patch.object(settlements._common, "_connect",
                             side_effect=errors.InsufficientPrivilege("private")):
            settlement._scan_domains()
        self.assertEqual("settlement_storage_permission_denied",
                         settlement.runtime_status()["cleanup_scan_error_code"])
        self._begin_owner_loss_shutdown()
        self.assertFalse(settlement.drain_runtime(self.clock.value))
        self.assertEqual(1, settlement.drain_counts()["unverified_scan_pending"])
