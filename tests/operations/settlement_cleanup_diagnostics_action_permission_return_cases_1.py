"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
import json
from unittest.mock import patch
from psycopg import errors
from tests.storage_support.settlement_faults import unknown_sqlstate_error
from core.operations.settlement_contracts import OperationSettlementConflict, OperationSettlementFenced
from core.storage import postgres
from core.storage.operations import settlements, settlement_cleanup_worker
from tests.operations.settlement_cleanup_diagnostics_support import (
    domain_for,
    job_for,
)


class CleanupDiagnosticTestsPart1:
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.domain = domain_for()
        self.row = job_for(self.domain)
        self.completed = []
        self.actions = []
        self.error = errors.InsufficientPrivilege("private password=never-export")
        self.stack.enter_context(patch.object(postgres, "connect", side_effect=AssertionError("offline DB forbidden")))
        self.stack.enter_context(patch.object(postgres, "database_url", side_effect=AssertionError("offline config forbidden")))
        self.stack.enter_context(patch.object(settlement_cleanup_worker, "_claim_cleanup", side_effect=lambda **kw: dict(self.row)))
        self.stack.enter_context(patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[]))
        self.stack.enter_context(patch.object(settlement_cleanup_worker, "_complete_cleanup", side_effect=self.complete))
        self.stack.enter_context(patch.object(settlement_cleanup_worker, "_execute_cleanup", side_effect=self.action))

    def complete(self, job, **kwargs):
        self.completed.append((dict(job), kwargs))
        return True

    def action(self, job, **kwargs):
        self.actions.append(job["id"])
        raise self.error

    def run_once(self):
        return settlements.run_cleanup_once(domain=self.domain)

    def test_action_permission_return_keeps_stable_error_and_durable_block(self):
        result = self.run_once()
        self.assertEqual("settlement_storage_permission_denied", result["error_code"])
        self.assertEqual("reconciliation_required", result["state"])
        self.assertIs(True, result["blocked"])
        self.assertEqual("settlement_storage_permission_denied", self.completed[0][1]["error_code"])
        self.assertEqual("reconciliation_required", self.completed[0][1]["disposition"])
        self.assertNotIn("never-export", json.dumps(result) + json.dumps(self.completed[0][1], default=str))

    def test_action_auth_unknown_and_protocol_errors_are_permanent(self):
        cases = [
            (errors.InvalidPassword("private"), "settlement_storage_authentication_failed"),
            (unknown_sqlstate_error(), "settlement_storage_sqlstate_unknown"),
            (OperationSettlementFenced("private"), "operation_settlement_fenced"),
            (OperationSettlementConflict("private"), "operation_settlement_conflict"),
        ]
        for error, code in cases:
            with self.subTest(code=code):
                self.error = error
                result = self.run_once()
                self.assertEqual(code, result["error_code"])
                self.assertTrue(result["blocked"])

    def test_transient_action_backoff_uses_persistent_attempts(self):
        self.error = errors.SerializationFailure("private")
        delays = []
        for attempts in (1, 2, 5, 20):
            self.row["attempts"] = attempts
            result = self.run_once()
            self.assertEqual("settlement_storage_unavailable", result["error_code"])
            self.assertFalse(result["blocked"])
            self.assertEqual("pending", result["state"])
            delays.append(result["retry_after_seconds"])
        self.assertGreater(delays[1], delays[0])
        self.assertGreater(delays[2], delays[1])
        self.assertGreaterEqual(delays[0], .05)
        self.assertLessEqual(delays[-1], 5)

    def test_unproved_physical_release_is_waiting_not_permanently_blocked(self):
        self.error = ValueError("physical_resource_release_unproved")
        result = self.run_once()
        self.assertEqual("pending", result["state"])
        self.assertIs(False, result.get("blocked"))
        self.assertEqual("settlement_cleanup_waiting", result["error_code"])

    def test_failed_completion_cas_is_never_acknowledged_as_durable_block(self):
        with patch.object(settlement_cleanup_worker, "_complete_cleanup", return_value=False):
            result = self.run_once()
        self.assertEqual("claim_lost", result["state"])
        self.assertIsNot(result.get("blocked"), True)

    def test_blocked_return_carries_exact_job_identity_for_explicit_retry(self):
        identity = self.run_once().get("identity", {})
        for field, value in {"cleanup_id": 17, "receipt_id": 23, "run_uuid": "original-run",
                             "execution_id": "original-execution", "permit_id": "original-permit",
                             "action_kind": "resource_release", "resource_identity": "original-resource"}.items():
            self.assertEqual(value, identity.get(field), field)

    def test_existing_persistent_block_remains_visible_while_other_due_action_progresses(self):
        diagnostic = {"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
                      "error_code": "settlement_storage_permission_denied"}
        self.row["id"] = 18
        def complete_other(job, **kwargs):
            self.actions.append(job["id"])
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=[diagnostic]), \
                patch.object(settlement_cleanup_worker, "_execute_cleanup", side_effect=complete_other):
            result = self.run_once()
        self.assertEqual(18, result["cleanup_id"])
        self.assertEqual("done", result["state"])
        self.assertEqual([17], [row["cleanup_id"] for row in result["diagnostics"]])
        self.assertEqual([18], self.actions)

    def test_no_due_action_prioritizes_blocking_wait_over_nonblocking_block(self):
        rows = [
            {"cleanup_id": 17, "state": "reconciliation_required", "blocked": True,
             "error_code": "settlement_storage_permission_denied", "blocks_permit": False},
            {"cleanup_id": 18, "state": "pending", "blocked": False,
             "error_code": "settlement_cleanup_waiting", "blocks_permit": True},
        ]
        with patch.object(settlement_cleanup_worker, "cleanup_diagnostics", return_value=rows), \
                patch.object(settlement_cleanup_worker, "_claim_cleanup", return_value=None):
            result = self.run_once()
        self.assertEqual(18, result["cleanup_id"])
        self.assertEqual([17], [row["cleanup_id"] for row in result["diagnostics"]])
