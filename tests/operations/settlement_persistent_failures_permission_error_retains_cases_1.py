"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
import json
from unittest.mock import patch
from psycopg import errors
from core.operations import concurrency, permit_lifecycle, settlement
from core.operations.settlement_contracts import OperationSettlementPending, seal_intent
from core.runtime.readiness import component_ready
from core.storage import postgres
from tests.operations.settlement_persistent_failures_support import (
    _Admission,
    _Clock,
    _ORIGINAL_RELEASE_PERMIT,
    _UnknownSqlstate,
)


class PersistentSettlementFaultTestsPart1:
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.clock = _Clock()
        self.admission = _Admission()
        for field, value in (
            ("_REGISTRY", {}), ("_EXPECTED", set()), ("_REGISTRY_ERROR", ""),
            ("_DOMAINS", {}), ("_ADMISSION", self.admission), ("_DEADLINE", None),
        ):
            self.stack.enter_context(patch.object(settlement, field, value))
        self.stack.enter_context(patch.object(settlement, "time", self.clock))
        self.stack.enter_context(patch.object(postgres, "connect", side_effect=AssertionError("S14 offline DB checkout forbidden")))
        self.stack.enter_context(patch.object(postgres, "database_url", side_effect=AssertionError("S14 offline configuration forbidden")))
        self.stack.enter_context(patch.object(permit_lifecycle, "release_permit", return_value=True))
        self.execution = concurrency.ExecutionContext("s14-permit", "s14-execution", "operation_run:7",
            "plan_check", {"id": 7, "task_id": 8}, domain_schema="s14_offline", _domain_url="s14_offline")
        self.ticket = {"permit_id": self.execution.permit_id, "execution_id": self.execution.execution_id,
                       "run_id": 7, "task_id": 8}
        self.execution.settlement_ticket = self.ticket
        settlement.register_execution(self.execution, self.ticket)
        self.intent = seal_intent(kind="terminal", origin=self.ticket,
                                  payload={"status": "success", "result_summary": {"original": "confirmed"}})
        self.healthy = False
        self.release_error = None
        self.resource = None
        self.calls = []
        self.error = errors.InsufficientPrivilege("synthetic private DSN password=do-not-export")
        self.addCleanup(self.heal_exact_original)

    def submit(self, intent, deadline):
        self.calls.append((intent, self.clock.monotonic(), deadline))
        if not self.healthy:
            raise self.error
        return {"transition_id": intent.transition_id, "request_digest": intent.request_digest,
                "actual_result": {"status": "success"}}

    def fail_once(self):
        settlement.callback_started(self.execution)
        with self.assertRaises(OperationSettlementPending):
            settlement.settle(self.execution, self.intent, self.submit)
        settlement.callback_exited(self.execution)
        settlement.request_release(self.execution)
        return settlement.responsibility(self.execution)

    def heal_exact_original(self):
        # Restore only the injected repository, then confirm the same immutable
        # intent and gated permit. Never drop pending membership to clean up.
        self.healthy = True
        self.release_error = None
        if self.resource is not None:
            self.resource.healthy = True
        item = settlement.responsibility(self.execution)
        if item.intent is None:
            settlement.callback_started(self.execution)
            settlement.settle(self.execution, self.intent, self.submit)
            settlement.callback_exited(self.execution)
        else:
            settlement.settle(self.execution, self.intent, self.submit)
        settlement.request_release(self.execution)
        self.clock.value = max(self.clock.value, item.next_attempt) + 1
        settlement._progress(item)
        self.assertTrue(self.execution.released)
        self.assertEqual(set(), settlement._EXPECTED)

    def test_permission_error_retains_distinct_blocked_reason_and_sanitized_status(self):
        self.error = errors.InsufficientPrivilege("synthetic postgresql://private:secret@invalid/db")
        item = self.fail_once()
        self.assertEqual("42501", self.error.sqlstate)
        self.assertEqual("settlement_storage_permission_denied", item.error_code)
        self.assert_retained_and_sanitized()

    def test_authentication_error_retains_distinct_blocked_reason_and_sanitized_status(self):
        self.error = errors.InvalidPassword("synthetic password=do-not-export")
        item = self.fail_once()
        self.assertEqual("28P01", self.error.sqlstate)
        self.assertEqual("settlement_storage_authentication_failed", item.error_code)
        self.assert_retained_and_sanitized()

    def test_unknown_sqlstate_retains_nontransient_blocked_reason(self):
        self.error = _UnknownSqlstate("synthetic raw SQL parameters: token=do-not-export")
        item = self.fail_once()
        self.assertEqual("ZZ999", self.error.sqlstate)
        self.assertEqual("settlement_storage_sqlstate_unknown", item.error_code)
        self.assert_retained_and_sanitized()

    def assert_retained_and_sanitized(self):
        item = settlement.responsibility(self.execution)
        self.assertIs(item.intent, self.intent)
        self.assertEqual(1, item.attempts)
        self.assertFalse(self.execution.released)
        self.assertFalse(settlement.release_eligible(self.execution))
        self.assertFalse(concurrency.release_execution(self.execution))
        self.assertIn("settlement", self.admission.blocked)
        status = settlement.runtime_status()
        self.assertFalse(component_ready("settlement", status))
        self.assertEqual(1, status["counts"]["registered"])
        self.assertEqual(1, status["counts"]["unpersisted"])
        serialized = json.dumps(status)
        for private in ("postgresql://", "do-not-export", "private:secret", "raw SQL", "password=", "token="):
            self.assertNotIn(private, serialized)
        for _ in range(1200):
            self.clock.value += .05
            settlement._progress(item)
        self.assertEqual(1, len(self.calls))
        self.assertEqual(1, item.attempts)

    def test_persistent_authorization_error_does_not_retry_forever_as_transient_unavailable(self):
        item = self.fail_once()
        # A full synthetic minute exceeds all prior exponential retry delays.
        # Calling the real carrier decision repeatedly must not re-submit a
        # nontransient authorization failure until explicit remediation.
        for _ in range(1200):
            self.clock.value += .05
            settlement._progress(item)
        self.assertEqual(1, len(self.calls))
        self.assertEqual(1, item.attempts)
        self.assert_retained_and_sanitized()

    def test_transient_disconnect_retry_counts_and_backoff_are_bounded_and_preserve_intent(self):
        self.error = errors.ConnectionFailure("synthetic transient connection failure")
        item = self.fail_once()
        previous_attempts = 1
        for _ in range(10):
            due = item.next_attempt
            self.assertGreaterEqual(due - self.clock.value, .05)
            self.assertLessEqual(due - self.clock.value, 5.0 + 1e-9)
            self.clock.value = due - .001
            settlement._progress(item)
            self.assertEqual(previous_attempts, item.attempts)
            self.clock.value = due
            settlement._progress(item)
            previous_attempts += 1
            self.assertEqual(previous_attempts, item.attempts)
            self.assertEqual(previous_attempts, len(self.calls))
            self.assertIs(item.intent, self.intent)
            self.assertFalse(self.execution.released)
        self.assertAlmostEqual(5.0, item.next_attempt - self.clock.value)
        self.assertTrue(all(intent is self.intent for intent, _, _ in self.calls))
        self.assertTrue(all(deadline >= started for _, started, deadline in self.calls))

    def test_explicit_same_intent_remediation_clears_block_without_business_replay(self):
        item = self.fail_once()
        self.healthy = True
        receipt = settlement.settle(self.execution, self.intent, self.submit)
        self.assertEqual(self.intent.transition_id, receipt["transition_id"])
        self.assertIs(item.intent, self.intent)
        self.assertEqual("", item.error_code)
        self.assertEqual(2, len(self.calls))
        self.assertFalse(self.execution.released)
        settlement._progress(item)
        self.assertTrue(self.execution.released)
        self.assertEqual(2, len(self.calls))

    def test_persistent_cleanup_permission_failure_blocks_without_repeating_delete(self):
        self.healthy = True
        class Resource:
            release_confirmed = False
            healthy = False
            calls = 0
            def release(resource, *, deadline=None):
                resource.calls += 1
                if not resource.healthy:
                    raise errors.InsufficientPrivilege("synthetic private cleanup SQL token=do-not-export")
                resource.release_confirmed = True
                return True
        self.resource = Resource()
        settlement.register_cleanup(self.execution, self.resource, key="s14-exact-resource")
        settlement.callback_started(self.execution)
        settlement.settle(self.execution, self.intent, self.submit)
        settlement.callback_exited(self.execution)
        settlement.request_release(self.execution)
        item = settlement.responsibility(self.execution)
        settlement._progress(item)
        self.assertEqual("settlement_storage_permission_denied", item.error_code)
        self.assertEqual(1, item.attempts)
        for _ in range(1200):
            self.clock.value += .05
            settlement._progress(item)
        self.assertEqual(1, self.resource.calls)
        self.assertFalse(self.execution.released)
        self.assertEqual(1, settlement.active_counts()["resource_pending"])
        self.assertEqual(1, len(self.calls))
        self.assertIs(item.intent, self.intent)
        self.resource.healthy = True
        settlement.settle(self.execution, self.intent, self.submit)
        self.assertEqual(2, self.resource.calls)
        self.assertTrue(self.execution.released)
        self.assertEqual(1, len(self.calls))

    def test_persistent_permit_permission_failure_does_not_enter_broad_release_retry(self):
        self.healthy = True
        attempts = []
        def release(*args, **kwargs):
            attempts.append((args, kwargs))
            if self.release_error is not None:
                raise self.release_error
            return True
        self.stack.enter_context(patch.object(concurrency.permits, "release", side_effect=release))
        # Keep the actual concurrency adapter so its exception/handoff behavior
        # is tested instead of replacing it with a coordinator-only fake.
        self.stack.enter_context(patch.object(permit_lifecycle, "release_permit", wraps=_ORIGINAL_RELEASE_PERMIT))
        self.release_error = errors.InsufficientPrivilege("synthetic permit SQL password=do-not-export")
        settlement.callback_started(self.execution)
        settlement.settle(self.execution, self.intent, self.submit)
        settlement.callback_exited(self.execution)
        settlement.request_release(self.execution)
        item = settlement.responsibility(self.execution)
        settlement._progress(item)
        self.assertEqual("settlement_storage_permission_denied", item.error_code)
        self.assertEqual(1, item.attempts)
        for _ in range(1200):
            self.clock.value += .05
            settlement._progress(item)
        self.assertEqual(1, len(attempts))
        self.assertFalse(self.execution.released)
        self.assertIsNotNone(item.receipt)
        self.assertEqual(1, settlement.active_counts()["permit_pending"])
        self.release_error = None
        settlement.settle(self.execution, self.intent, self.submit)
        self.assertEqual(2, len(attempts))
        self.assertTrue(self.execution.released)
        self.assertEqual(1, len(self.calls))
