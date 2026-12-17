"""许可心跳线程与清理回执的归属。"""
from __future__ import annotations
from contextlib import ExitStack
import threading
import time
import unittest
from unittest.mock import patch
from core.operations import concurrency, permit_lifecycle, settlement
from core.storage.operations import permits
from tests.operations.support_settlement_permits import _Database
from tests.storage_support import settlement_orm_boundary as offline_orm


class PermitRenewalResponsibilityTests(unittest.TestCase):
    def test_blocked_original_heartbeat_prevents_settlement_and_shutdown_completion(self):
        from core.operations.settlement_contracts import seal_intent
        entered, leave = threading.Event(), threading.Event()
        actual_event = threading.Event
        class FastEvent(actual_event):
            def wait(self, timeout=None):
                return super().wait(.001 if timeout == 10 else timeout)
        def renew(*args, **kwargs):
            entered.set()
            leave.wait(2)
            return True
        context = concurrency.ExecutionContext("heartbeat-permit", "heartbeat-execution", "operation_run:7",
            "plan_check", {"id": 7}, domain_schema="offline", _domain_url="offline",
            settlement_ticket={"permit_id": "heartbeat-permit", "execution_id": "heartbeat-execution"})
        self.assertFalse(settlement._THREAD is not None and settlement._THREAD.is_alive())
        self.assertIsNone(settlement._CLEANUP_POOL)
        self.assertFalse(settlement._CLEANUP_FUTURES)
        self.assertTrue(all(value == 0 for value in settlement.active_counts().values()), settlement.runtime_status())
        stack = ExitStack()

        def restore_original_scope():
            self.assertIsNone(settlement._CLEANUP_POOL)
            self.assertFalse(settlement._CLEANUP_FUTURES)
            self.assertTrue(context.released, "original heartbeat responsibility remains owned")
            renewal = getattr(context, "_permit_renewal", None)
            self.assertTrue(renewal is None or (renewal.release_confirmed and not renewal.thread.is_alive()))
            stack.close()

        self.addCleanup(restore_original_scope)
        # This test advances its own original responsibility manually.
        # A previous clean stop must not fence this independent fixture.
        stack.enter_context(patch.object(settlement, "_THREAD", None))
        stack.enter_context(patch.object(settlement, "_CLEANUP_POOL", None))
        stack.enter_context(patch.object(settlement, "_CLEANUP_FUTURES", {}))
        stack.enter_context(patch.object(settlement, "_CLEANUP_STOPPING", False))
        stack.enter_context(patch.object(settlement, "_STOP", False))
        stack.enter_context(patch.object(settlement, "_REGISTRY", {}))
        stack.enter_context(patch.object(settlement, "_EXPECTED", set()))
        stack.enter_context(patch.object(settlement, "_REGISTRY_ERROR", ""))
        stack.enter_context(patch.object(settlement, "_ADMISSION", None))
        stack.enter_context(patch.object(settlement, "_DEADLINE", None))
        stack.enter_context(patch.object(permit_lifecycle, "_PERMIT_RENEWALS", {}, create=True))
        stack.enter_context(patch.object(permit_lifecycle, "validate_execution", return_value=True))
        stack.enter_context(patch.object(concurrency.permits, "heartbeat", return_value=True))
        stack.enter_context(patch.object(permit_lifecycle, "heartbeat_permit", side_effect=renew))
        stack.enter_context(patch.object(permit_lifecycle, "release_permit", return_value=True))
        stack.enter_context(patch.object(permits.postgres, "connect", side_effect=AssertionError("offline checkout forbidden")))
        stack.enter_context(patch.object(permit_lifecycle.threading, "Event", FastEvent))
        settlement.register_execution(context, context.settlement_ticket)
        try:
            with concurrency.execution_scope(context):
                self.assertTrue(settlement.callback_started(context))
                self.assertTrue(entered.wait(1))
                intent = seal_intent(kind="terminal", origin=context.settlement_ticket, payload={"status": "success"})
                settlement.settle(context, intent, lambda frozen, deadline: {"transition_id": frozen.transition_id})
            settlement.callback_exited(context)
            settlement.request_release(context)
            with patch.object(settlement, "_DEADLINE", time.monotonic() + .02):
                settlement._progress(settlement.responsibility(context))
            self.assertFalse(context.released)
            self.assertEqual(1, settlement.active_counts()["resource_pending"])
            self.assertFalse(concurrency.stop_release_runtime(time.monotonic() + .02))
            self.assertFalse(settlement.release_eligible(context))
            leave.set()
            context._permit_renewal.thread.join(1)
            item = settlement.responsibility(context)
            item.next_attempt = 0.0
            with patch.object(settlement, "_DEADLINE", time.monotonic() + .1):
                settlement._progress(item)
            self.assertTrue(context.released)
            self.assertEqual(0, settlement.active_counts()["registered"])
            self.assertEqual({}, permit_lifecycle._PERMIT_RENEWALS)
        finally:
            leave.set()
            for thread in threading.enumerate():
                if thread.name == "execution-permit-heartbea":
                    thread.join(1)

    def test_legacy_recovery_cannot_release_while_local_renewal_is_in_io(self):
        entered, leave = threading.Event(), threading.Event()
        actual_event = threading.Event
        class FastEvent(actual_event):
            def wait(self, timeout=None):
                return super().wait(.001 if timeout == 10 else timeout)
        def renew(*args, **kwargs):
            entered.set()
            leave.wait(2)
            return True
        context = concurrency.ExecutionContext("legacy-heartbeat", "legacy-execution", "legacy:7",
            "plan_check", {"id": 7}, domain_schema="offline", _domain_url="offline")
        row = {"permit_id": context.permit_id, "execution_id": context.execution_id,
               "owner": {"host_id": "synthetic"}, "metadata": {}}
        database = _Database([row])
        with patch.object(permit_lifecycle, "_PERMIT_RENEWALS", {}, create=True), \
                patch.object(permit_lifecycle, "validate_execution", return_value=True), \
                patch.object(concurrency.permits, "heartbeat", return_value=True), \
                patch.object(permit_lifecycle, "heartbeat_permit", side_effect=renew), \
                patch.object(permit_lifecycle.threading, "Event", FastEvent):
            try:
                with concurrency.execution_scope(context):
                    self.assertTrue(entered.wait(1))
                with offline_orm.compiled_boundary(), patch.object(permits, "ensure_tables"), \
                        patch.object(permits.postgres, "connect", return_value=database), \
                        patch.object(permits, "owner_liveness", return_value="exited"):
                    recovered = permits.recover_execution_permits()
                self.assertEqual(0, recovered["released"])
                self.assertFalse(row.get("released_at"))
            finally:
                leave.set()
                for thread in threading.enumerate():
                    if thread.name == "execution-permit-legacy-h":
                        thread.join(1)
