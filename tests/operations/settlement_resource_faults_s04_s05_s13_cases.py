"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import os
import uuid
from unittest.mock import patch
from tests.storage_support import bulk_record_facts
from core.operations import settlement, task_gateway as gateway
from core.storage import postgres
from core.storage.operations import common, settlements, store


class ResourceFaultNativePostgresTestsPart3:
    def test_s04_s05_s13_terminal_residual_delete_and_permit_transaction_faults(self):
        # Resource assembly is synthetic; both native Runs and exact
        # account-lease DELETE below are real storage, with no remote call.
        account_id = bulk_record_facts.create_account( {
            "email": f"residual-{uuid.uuid4().hex}@example.test"})
        resource_task = store.create_runtime_task(task_type="plan_check", account_id=account_id,
            email="", resource_family="residual_resource", trigger="test")
        resource_run = resource_task["run"]["id"]
        resource_execution = uuid.uuid4().hex
        self.assertTrue(store.claim_run(resource_run, execution_id=resource_execution,
                                       worker_pid=os.getpid()))
        self.resource_runs.append((resource_run, resource_execution))
        token = store.acquire_account_lease(account_id=account_id, run_id=resource_run,
                                           resource_family="residual_resource")
        task, execution = self._create(account=False, task_type="maintenance_check")
        handle = gateway.OperationLease(run_id=resource_run, account_id=account_id,
            resource_family="residual_resource", token=token,
            domain=execution.settlement_domain, execution_id=resource_execution)
        self.handles.append(handle)
        calls = []

        def callback():
            calls.append(1)
            context = gateway.OperationHandlerContext(execution.claimed_run,
                execution_id=execution.execution_id)
            self.handler_contexts[execution.execution_id] = context
            context.register_cleanup(handle, key=f"native-residual:{resource_run}:{handle.scope_id}")
            context.finish(status="success", result_summary={"local_business_writeback_confirmed": True})

        gateway.execute_admitted(execution, callback)
        item = settlement.responsibility(execution)
        receipt = settlements.read_receipt(item.intent, domain=execution.settlement_domain)
        self.assertEqual("success", receipt["status"])
        fault = self._lease_fault(handle, rollbacks=3, ack_losses=1)
        with patch.object(common, "_connect", side_effect=fault.connect):
            for expected in (1, 2, 3):
                self._progress_once(execution)
                self.assertEqual(expected, fault.events.count("sql_rollback"))
                self.assertEqual(token, self._lease_row(resource_run)["lease_token"])
                self.assertFalse(handle.released)
                self._pending_negative_entries(execution, state="terminal_confirmed_residual_pending")
                self.assertEqual(receipt, settlements.read_receipt(item.intent,
                                                    domain=execution.settlement_domain))
            self._progress_once(execution)
            self.assertIsNone(self._lease_row(resource_run))
            self.assertFalse(handle.released)
            self._pending_negative_entries(execution, state="residual_commit_ack_unknown")
        # Isolate the real permit rollback/ACK transaction before the
        # confirmation tick can proceed from cleanup into permit release.
        permit_fault = self._permit_fault(execution)
        original_permit = self._permit_row(execution)
        with patch.object(postgres, "connect", side_effect=permit_fault.connect):
            self._until(execution, lambda: "sql_rollback" in permit_fault.events)
            self.assertTrue(handle.released)
            self.assertIn("sql_rollback", permit_fault.events)
            self.assertEqual(original_permit, self._permit_row(execution))
            self.assertFalse(execution.released)
            self._pending_negative_entries(execution, state="residual_done_permit_transaction_rolled_back")
            self._until(execution, lambda: "committed_ack_lost" in permit_fault.events)
            self.assertIsNotNone(self._permit_row(execution)["released_at"])
            self.assertFalse(execution.released)
            committed = self._permit_row(execution)
            self._until(execution, lambda: execution.released)
            self.assertTrue(execution.released)
            self.assertEqual(committed, self._permit_row(execution))
        self.assertEqual(1, permit_fault.events.count("sql_rollback"))
        self.assertEqual(["40001"] * 3, fault.sqlstates)
        self.assertEqual(["40001"], permit_fault.sqlstates)
        self.assertEqual(1, permit_fault.events.count("committed_ack_lost"))
        self.assertEqual([1], calls)
        self._one_terminal(execution)
        self.assertEqual(receipt, settlements.read_receipt(item.intent, domain=execution.settlement_domain))
        self.assertEqual("success", store.get_run(execution.claimed_run["id"])["status"])
        store.finish_run(resource_run, status="cancelled", execution_id=resource_execution)
        self.assertEqual("cancelled", store.get_run(resource_run)["status"])
        self.assertIsNone(self._lease_row(resource_run))
        self._successor_unchanged(resource_task, execution, handle)
