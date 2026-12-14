"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import contextmanager
from concurrent.futures import Future
from unittest.mock import patch
from core.operations import permit_lifecycle
from tests.storage_support import settlement_resource_faults_facts as facts
from core.operations import concurrency, settlement, task_gateway as gateway
from core.storage import postgres
from core.storage.operations import common, permits, settlements, store
from tests.operations.settlement_resource_faults_support import (
    TransactionFault,
)


class ResourceFaultNativePostgresTestsPart2:
    def _pending_negative_entries(self, execution, *, state):
        """Actual outer/future handoff, release API, retry and recovery."""
        self.assertFalse(execution.released, state)
        self.assertFalse(concurrency.release_execution(execution), state)
        # Actual noncancelled Future completion takes this same handoff.
        future = Future()
        future.add_done_callback(lambda completed: gateway._handoff_execution(
            execution, reason="future_completed"))
        future.set_exception(gateway.OperationSettlementPending("original pending"))
        permits.mark_execution_exited(execution.permit_id, execution.execution_id)
        self.assertIn((execution.permit_id, execution.execution_id), permits._LOCAL_EXITS)
        self.assertEqual(0, permits.recover_execution_permits()["released"], state)
        self.assertFalse(execution.released, state)
        self.assertIsNone(self._permit_row(execution)["released_at"], state)
        self.assertNotIn((execution.permit_id, execution.execution_id),
                         permit_lifecycle._RELEASE_PENDING, state)
        self.assertEqual(0, concurrency.release_runtime_status()["pending"], state)
        permit_lifecycle._retry_releases()  # Empty native queue cannot adopt it.
        self.assertIsNone(self._permit_row(execution)["released_at"], state)
        self.assertFalse(settlement.release_eligible(execution), state)
        self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
        with self.assertRaises(gateway.OperationSettlementConflict):
            gateway.rollback_admission(execution, reason="future_retry_must_not_replay")

    def _lease_fault(self, handle, *, rollbacks, ack_losses):
        return TransactionFault(common._connect, lambda sql, params:
            sql.startswith("DELETE") and '"account_operation_leases"' in sql
            and tuple(params or ()) == (handle.run_id, handle.token),
            rollbacks=rollbacks, ack_losses=ack_losses)

    def test_resource_change_notification_covers_committed_state(self):
        task, execution = self._create()
        run_id = task["run"]["id"]
        seen = []

        def read_state():
            with facts.scope_5():
                observed_8 = facts.read_state_facts_8(run_id)
                row = observed_8
                return row[0] if row else None

        @contextmanager
        def observe(resource_run, *, domain):
            self.assertEqual(run_id, resource_run)
            self.assertEqual(execution.settlement_domain, domain)
            seen.append(read_state())
            yield
            seen.append(read_state())

        with patch.object(settlement, 'resource_change', observe, create=True):
            resource = store.register_resource(run_id, resource_type='proxy_lease', external_id='local-test')
            try:
                self.assertTrue(store.release_resource(resource['id'], state='pending'))
            finally:
                self.assertTrue(store.release_resource(resource['id']))
        self.assertEqual([None, 'acquired', 'acquired', 'pending'], seen)
        self.assertEqual('released', read_state())

    def _permit_fault(self, execution):
        return TransactionFault(postgres.connect, lambda sql, params:
            sql.startswith("UPDATE") and '"operation_execution_permits"' in sql
            and "SET released_at=now()" in sql
            and tuple(params or ())[-2:] == (execution.permit_id, execution.execution_id),
            rollbacks=1, ack_losses=1)

    def _one_terminal(self, execution):
        with facts.scope_5():
            observed_5 = facts._one_terminal_facts_5(execution)
            self.assertEqual(1, observed_5[0])
            observed_6 = facts._one_terminal_facts_6(execution)
            self.assertEqual(1, observed_6[0])

    def _finish_permit_faults(self, execution):
        fault = self._permit_fault(execution)
        original_row = self._permit_row(execution)
        with patch.object(postgres, "connect", side_effect=fault.connect):
            self._until(execution, lambda: "sql_rollback" in fault.events)
            self.assertIn("sql_rollback", fault.events)
            self.assertEqual(original_row, self._permit_row(execution))
            self.assertFalse(execution.released)
            self._pending_negative_entries(execution, state="permit_transaction_rolled_back")
            self._until(execution, lambda: "committed_ack_lost" in fault.events)
            self.assertIn("committed_ack_lost", fault.events)
            committed = self._permit_row(execution)
            self.assertIsNotNone(committed["released_at"])
            self.assertFalse(execution.released)
            self._until(execution, lambda: execution.released)
            self.assertTrue(execution.released)
            self.assertEqual(committed, self._permit_row(execution))
        self.assertEqual(1, fault.events.count("sql_rollback"))
        self.assertEqual(["40001"], fault.sqlstates)
        self.assertEqual(1, fault.events.count("committed_ack_lost"))
        self.assertNotIn((execution.permit_id, execution.execution_id), permits._LOCAL_EXITS)
        self.assertEqual(0, concurrency.release_runtime_status()["pending"])
        self._one_terminal(execution)

    def _successor_unchanged(self, task, execution, handle):
        old_intent = settlement.responsibility(execution).intent
        next_run = store.retry_runtime_task(task["id"], trigger="test")
        admitted = gateway.admit_operation_run(store.get_run(next_run["id"]))
        self.assertTrue(admitted.admitted, admitted.blocked_by)
        successor = admitted.context
        self.contexts.append(successor)
        with concurrency.execution_scope(successor):
            self.assertTrue(settlement.callback_started(successor))
            context = gateway.OperationHandlerContext(successor.claimed_run,
                execution_id=successor.execution_id)
            self.handler_contexts[successor.execution_id] = context
            new_handle = context.acquire_lease(scope_kind="final")
            self.handles.append(new_handle)
            before = (store.get_task(task["id"], include_events=False),
                      store.get_run(next_run["id"]), self._lease_row(next_run["id"]),
                      self._permit_row(successor))
            self.assertNotEqual(handle.token, new_handle.token)
            self.assertFalse(store.release_account_lease(handle.run_id, handle.token))
            settlements.submit_intent(old_intent, domain=execution.settlement_domain)
            after = (store.get_task(task["id"], include_events=False),
                     store.get_run(next_run["id"]), self._lease_row(next_run["id"]),
                     self._permit_row(successor))
            self.assertEqual(before, after)
            context.finish(status="cancelled")
        settlement.callback_exited(successor)
        settlement.request_release(successor)
        self._until(successor, lambda: successor.released)

    def test_s04_s05_step_three_sql_rollbacks_ack_loss_and_exact_successor(self):
        task, execution = self._create()
        calls, next_steps = [], []
        captured = {}

        def callback():
            calls.append(1)
            context = gateway.OperationHandlerContext(execution.claimed_run,
                execution_id=execution.execution_id)
            self.handler_contexts[execution.execution_id] = context
            captured["context"] = context
            lease = context.acquire_lease(scope_kind="step")
            captured["lease"] = lease
            self.handles.append(lease)
            with patch.object(common, "_connect", side_effect=fault.connect):
                context.release_lease()
            next_steps.append("must never resume")

        # Match identity only after native acquisition has supplied it.
        fault = TransactionFault(common._connect, lambda sql, params:
            sql.startswith("DELETE") and '"account_operation_leases"' in sql
            and captured.get("lease") is not None
            and tuple(params or ()) == (captured["lease"].run_id, captured["lease"].token),
            rollbacks=3, ack_losses=1)
        with self.assertRaises(gateway.OperationSettlementPending):
            gateway.execute_admitted(execution, callback)
        handle, context = captured["lease"], captured["context"]
        frozen = settlement.responsibility(execution).intent
        self.assertEqual("step_release_unconfirmed", frozen.origin["lease_requirement"])
        self.assertIs(context._lease, handle)
        with self.assertRaises(gateway.OperationSettlementConflict):
            context.acquire_lease()
        with self.assertRaises(ValueError):
            store.retry_runtime_task(task["id"], trigger="test_pending_must_not_replay")
        with patch.object(common, "_connect", side_effect=fault.connect):
            self._pending_negative_entries(execution, state="terminal_unconfirmed")
            for expected in (2, 3):
                self._progress_once(execution)
                self.assertEqual(expected, fault.events.count("sql_rollback"))
                self.assertEqual(handle.token, self._lease_row(handle.run_id)["lease_token"])
                self.assertFalse(handle.released)
                self._pending_negative_entries(execution, state="step_cleanup_pending")
            self._progress_once(execution)
            self.assertIn("committed_ack_lost", fault.events)
            self.assertIsNone(self._lease_row(handle.run_id))
            self.assertFalse(handle.released)
            self.assertIsNone(settlements.read_receipt(frozen, domain=execution.settlement_domain))
            self._pending_negative_entries(execution, state="step_commit_ack_unknown")
            self._progress_once(execution)  # exact missing-token DELETE confirmation
        self._until(execution, lambda: settlement.responsibility(execution).receipt is not None)
        self.assertTrue(handle.released)
        self.assertEqual([1], calls)
        self.assertEqual([], next_steps)
        self.assertEqual(["40001"] * 3, fault.sqlstates)
        self.assertEqual(1, fault.events.count("committed_ack_lost"))
        self.assertIs(settlement.responsibility(execution).intent, frozen)
        # Next progress reaches permit only after durable local cleanup.
        self._finish_permit_faults(execution)
        self._successor_unchanged(task, execution, handle)
