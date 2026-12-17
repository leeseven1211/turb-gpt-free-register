"""原生许可交接、结算故障及回滚边界。"""
from __future__ import annotations
from contextlib import ExitStack
from types import SimpleNamespace
import threading
import time
import uuid
import unittest
from concurrent.futures import Future, ThreadPoolExecutor
from unittest.mock import patch
from core.operations import concurrency, permit_lifecycle, settlement
from core.storage.operations import permits
from tests.operations.support_settlement_permits import _Database
from tests.storage_support import settlement_orm_boundary as offline_orm


class NativePermitHandoffFaultTests(unittest.TestCase):
    """Real gateway/barriers/registry, with faults only at repository boundaries."""
    def setUp(self):
        from core.operations import task_gateway
        from core.storage.operations import settlements
        self.gateway = task_gateway
        self.stack = ExitStack()
        self.addCleanup(self.restore_original_scope)
        self.stack.enter_context(offline_orm.compiled_boundary())
        self.stack.enter_context(patch.object(permits.postgres, "connect", side_effect=AssertionError("offline checkout forbidden")))
        self.stack.enter_context(patch.object(permits.postgres, "database_url", side_effect=AssertionError("offline config forbidden")))
        self.assertFalse(settlement._THREAD is not None and settlement._THREAD.is_alive())
        self.assertIsNone(settlement._CLEANUP_POOL)
        self.assertFalse(settlement._CLEANUP_FUTURES)
        self.assertTrue(all(value == 0 for value in settlement.active_counts().values()), settlement.runtime_status())
        # This fixture drives real callbacks and exact cleanup without a carrier.
        self.stack.enter_context(patch.object(settlement, "_THREAD", None))
        self.stack.enter_context(patch.object(settlement, "_CLEANUP_POOL", None))
        self.stack.enter_context(patch.object(settlement, "_CLEANUP_FUTURES", {}))
        self.stack.enter_context(patch.object(settlement, "_CLEANUP_STOPPING", False))
        self.stack.enter_context(patch.object(settlement, "_STOP", False))
        self.stack.enter_context(patch.object(settlement, "_DEADLINE", None))
        self.stack.enter_context(patch.object(settlement, "_ADMISSION", None))
        self.stack.enter_context(patch.object(task_gateway, "notify_dispatch"))
        self.stack.enter_context(patch("core.runtime.execution_access.execution_allowed", return_value=True))
        self.stack.enter_context(patch.object(concurrency, "validate_execution", return_value=True))
        self.stack.enter_context(patch.object(permit_lifecycle, "validate_execution", return_value=True))
        self.stack.enter_context(patch.object(permits, "heartbeat", return_value=True))
        self.submissions = []
        self.receipts = {}
        self.submit_blocked = True
        self.submit_ack_lost = False
        self.permit_fail_before_commit = 0
        self.permit_ack_lost = False
        self.permit_released = False
        self.permit_commits = 0
        self.release_attempts = []
        self.stack.enter_context(patch.object(settlements, "submit_intent", side_effect=self.submit))
        self.stack.enter_context(patch.object(permit_lifecycle, "release_permit", side_effect=self.release))
        identifier = uuid.uuid4().hex
        self.execution = concurrency.ExecutionContext(
            identifier, "execution-" + identifier, "operation_run:7", "plan_check",
            {"id": 7, "task_id": 8, "run_uuid": "run-" + identifier, "task_type": "plan_check"},
            domain_schema="offline", _domain_url="offline",
        )
        self.execution.settlement_ticket = {
            "permit_id": identifier, "execution_id": self.execution.execution_id,
            "run_id": 7, "task_id": 8, "run_uuid": self.execution.claimed_run["run_uuid"],
            "ticket_id": "ticket-" + identifier,
        }
        settlement.register_execution(self.execution, self.execution.settlement_ticket)
        self.addCleanup(self.close_exact_responsibility)

    def restore_original_scope(self):
        self.assertIsNone(settlement._CLEANUP_POOL)
        self.assertFalse(settlement._CLEANUP_FUTURES)
        execution = getattr(self, "execution", None)
        if execution is not None:
            self.assertTrue(execution.released, "original native responsibility remains owned")
            renewal = getattr(execution, "_permit_renewal", None)
            self.assertTrue(renewal is None or (renewal.release_confirmed and not renewal.thread.is_alive()))
        self.stack.close()

    def submit(self, intent, *, domain=None, deadline=None):
        self.submissions.append(intent)
        if intent.transition_id in self.receipts:
            return self.receipts[intent.transition_id]
        if self.submit_blocked:
            raise OSError("synthetic repository unavailable")
        receipt = {"transition_id": intent.transition_id, "request_digest": intent.request_digest,
                   "actual_result": {"id": 7, "status": "queued" if intent.kind == "defer" else intent.payload["status"]}}
        self.receipts[intent.transition_id] = receipt
        if self.submit_ack_lost:
            self.submit_ack_lost = False
            raise OSError("synthetic committed transition ACK lost")
        return receipt

    def release(self, permit_id, execution_id, *args, **kwargs):
        self.assertEqual((self.execution.permit_id, self.execution.execution_id), (permit_id, execution_id))
        self.release_attempts.append((permit_id, execution_id))
        if self.permit_fail_before_commit:
            self.permit_fail_before_commit -= 1
            raise OSError("synthetic permit failure before commit")
        if not self.permit_released:
            self.permit_released = True
            self.permit_commits += 1
            if self.permit_ack_lost:
                self.permit_ack_lost = False
                raise OSError("synthetic committed permit ACK lost")
        return True

    def progress_until(self, predicate, timeout=2):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return
            settlement._progress(settlement.responsibility(self.execution))
            time.sleep(.005)
        self.assertTrue(predicate(), settlement.runtime_status())

    def close_exact_responsibility(self):
        # Never erase pending state. Repair only the injected repository faults,
        # then settle the same registered execution before restoring patches.
        self.submit_blocked = False
        self.permit_fail_before_commit = 0
        item = settlement.responsibility(self.execution)
        if item.intent is None:
            self.gateway.rollback_admission(self.execution, reason="offline_test_unstarted_cleanup")
        settlement.request_release(self.execution)
        self.progress_until(lambda: self.execution.released)
        renewal = getattr(self.execution, "_permit_renewal", None)
        self.assertTrue(renewal is None or renewal.release_confirmed)

    def dispatch(self, mode, handler):
        execution = self.execution
        future = Future()
        owner = self
        class Carrier:
            def available_slots(self):
                return 1
            def try_submit(self, callback, run_id):
                if mode == "submit_error":
                    raise RuntimeError("synthetic executor submission failed")
                if mode == "rejected":
                    return None
                owner.dispatched_callback = lambda: callback(run_id)
                return future
        carrier = Carrier()
        store = SimpleNamespace(list_dispatchable_runs=lambda **kwargs: [execution.claimed_run])
        with patch.object(self.gateway, "_operation", return_value=store), \
                patch.object(self.gateway, "admit_operation_run", return_value=concurrency.AdmissionResult(execution)), \
                patch.object(concurrency, "order_dispatch_candidates", side_effect=lambda rows: rows):
            result = self.gateway._dispatch_registered_group(
                {"plan_check": (handler, None)}, {}, carrier, limit=1,
            )
        return result, future

    def test_terminal_pending_survives_outer_finally_completed_future_retry_and_local_exit(self):
        callback_calls = []
        def callback(run_id):
            callback_calls.append(run_id)
            context = self.gateway.OperationHandlerContext(
                self.execution.claimed_run, execution_id=self.execution.execution_id,
            )
            context.finish(status="success", result_summary={"original": {"value": 1}})
        _, future = self.dispatch("accepted", callback)
        with self.assertRaises(self.gateway.OperationSettlementPending):
            self.dispatched_callback()
        frozen = settlement.responsibility(self.execution).intent
        future.set_exception(self.gateway.OperationSettlementPending("original callback awaits persistence"))
        permits.mark_execution_exited(self.execution.permit_id, self.execution.execution_id)
        self.assertFalse(concurrency.release_execution(self.execution))
        settlement._progress(settlement.responsibility(self.execution))
        row = {"permit_id": self.execution.permit_id, "execution_id": self.execution.execution_id,
               "owner": {"host_id": permits._HOST_ID, "pid": 101, "process_start": "original"},
               "metadata": {"settlement_ticket": {**self.execution.settlement_ticket,
                            "owner": {"host_id": permits._HOST_ID, "pid": 101, "process_start": "original"}}}}
        with patch.object(permits, "ensure_tables"), \
                patch.object(permits.postgres, "connect", return_value=_Database([row])), \
                patch.object(permits, "owner_liveness", return_value="alive"):
            recovered = permits.recover_execution_permits()
        self.assertEqual(0, recovered["released"])
        self.assertEqual([], self.release_attempts)
        self.assertFalse(self.execution.released)
        self.assertEqual([7], callback_calls)
        self.submit_blocked = False
        self.progress_until(lambda: self.execution.released)
        self.assertEqual(1, len(self.receipts))
        self.assertTrue(all(intent is frozen for intent in self.submissions))
        self.assertEqual(1, self.permit_commits)
        permits.clear_execution_exit(self.execution.permit_id, self.execution.execution_id)

    def test_resource_failure_then_permit_failure_and_commit_ack_loss_closes_once(self):
        allow_cleanup = threading.Event()
        class Resource:
            release_confirmed = False
            def release(resource, *, deadline=None):
                if not allow_cleanup.is_set():
                    return False
                resource.release_confirmed = True
                return True
        resource = Resource()
        self.submit_blocked = False
        self.permit_fail_before_commit = 1
        self.permit_ack_lost = True
        callback_calls = []
        def callback():
            callback_calls.append(1)
            context = self.gateway.OperationHandlerContext(self.execution.claimed_run, execution_id=self.execution.execution_id)
            context.register_cleanup(resource, key="exact-resource:7", blocking=True)
            context.finish(status="success")
        try:
            self.gateway.execute_admitted(self.execution, callback)
            item = settlement.responsibility(self.execution)
            settlement._progress(item)
            self.assertEqual(1, settlement.active_counts()["resource_pending"])
            self.assertEqual([], self.release_attempts)
            self.assertFalse(concurrency.release_execution(self.execution))
            allow_cleanup.set()
            self.progress_until(lambda: self.execution.released)
            self.assertEqual([1], callback_calls)
            self.assertEqual(1, len(self.receipts))
            self.assertEqual(1, self.permit_commits)
            self.assertEqual(3, len(self.release_attempts))
            self.assertTrue(resource.release_confirmed)
        finally:
            allow_cleanup.set()

    def test_rollback_failure_then_commit_ack_loss_fences_cancelled_future_callback(self):
        callback_calls = []
        _, future = self.dispatch("accepted", lambda run_id: callback_calls.append(run_id))
        with self.assertLogs("concurrent.futures", level="ERROR"):
            self.assertTrue(future.cancel())
        item = settlement.responsibility(self.execution)
        self.assertEqual("unstarted_rollback", item.intent.payload["subtype"])
        self.assertEqual("submission_cancelled", item.intent.payload["reason"])
        self.assertFalse(self.execution.released)
        self.assertEqual([], self.release_attempts)
        self.submit_blocked = False
        self.submit_ack_lost = True
        self.assertIsNone(self.dispatched_callback())
        self.progress_until(lambda: self.execution.released)
        self.assertEqual([], callback_calls)
        self.assertEqual(1, len(self.receipts))
        self.assertEqual(1, self.permit_commits)
        self.assertEqual(1, len({intent.transition_id for intent in self.submissions}))

    def test_callback_start_wins_against_cancel_and_unstarted_rollback(self):
        entered, leave = threading.Event(), threading.Event()
        calls = []
        self.submit_blocked = False
        def callback():
            calls.append(1)
            entered.set()
            self.assertTrue(leave.wait(2))
            context = self.gateway.OperationHandlerContext(self.execution.claimed_run, execution_id=self.execution.execution_id)
            context.finish(status="cancelled")
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(self.gateway.execute_admitted, self.execution, callback)
            try:
                self.assertTrue(entered.wait(1))
                with self.assertRaises(self.gateway.OperationSettlementConflict):
                    self.gateway.rollback_admission(self.execution, reason="submission_cancelled")
                self.assertEqual([], self.submissions)
                self.assertFalse(concurrency.release_execution(self.execution))
            finally:
                leave.set()
            future.result(timeout=2)
        self.progress_until(lambda: self.execution.released)
        self.assertEqual([1], calls)
        self.assertEqual({"terminal"}, {intent.kind for intent in self.submissions})
        self.assertEqual(1, len(self.receipts))

    def test_paused_admission_and_executor_error_share_unstarted_barrier(self):
        for mode in ("paused", "submit_error", "rejected"):
            with self.subTest(mode=mode):
                # Each case gets an actual separately registered identity; no
                # pending registry entries are replaced to advance the loop.
                if settlement.responsibility(self.execution).released:
                    self.execution = concurrency.ExecutionContext(
                        uuid.uuid4().hex, uuid.uuid4().hex, "operation_run:7", "plan_check",
                        {"id": 7, "task_id": 8, "task_type": "plan_check"}, domain_schema="offline", _domain_url="offline",
                    )
                    self.execution.settlement_ticket = {"permit_id": self.execution.permit_id,
                        "execution_id": self.execution.execution_id, "run_id": 7, "task_id": 8}
                    settlement.register_execution(self.execution, self.execution.settlement_ticket)
                    self.permit_released = False
                calls = []
                self.submit_blocked = False
                if mode == "paused":
                    with patch("core.runtime.execution_access.execution_allowed", return_value=False):
                        self.gateway.execute_admitted(self.execution, lambda: calls.append(1))
                elif mode == "submit_error":
                    with self.assertLogs(self.gateway.logger, level="ERROR"):
                        self.dispatch(mode, lambda run_id: calls.append(run_id))
                else:
                    self.dispatch(mode, lambda run_id: calls.append(run_id))
                item = settlement.responsibility(self.execution)
                self.assertEqual("unstarted_rollback", item.intent.payload["subtype"])
                self.assertTrue(item.callback_exited)
                self.assertFalse(item._callback_started)
                self.progress_until(lambda: self.execution.released)
                self.assertEqual([], calls)
