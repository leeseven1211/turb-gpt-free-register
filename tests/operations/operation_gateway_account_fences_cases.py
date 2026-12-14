"""账号停用、执行所有权和租约失效用例。"""
from __future__ import annotations
from tests.storage_support import internal_storage_hooks as storage_hooks

import threading
from unittest.mock import patch
from core import db
from core.storage import records as record_store
from core.operations.runtime import OperationAccountDeactivated
from core.operations import task_gateway
from core.storage.operations import store as operation


class GatewayAccountFenceCases:
    def test_stale_execution_or_lease_cannot_overwrite_current_run(self):
        account_id = self._runtime_account("fenced@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_fenced",
            account_id=account_id,
            email="fenced@example.test",
            source_system="synthetic_service",
            source_id="fenced-run-1",
        )
        run_id = int(task["run"]["id"])
        claimed = operation.claim_run(run_id, execution_id="worker-current", worker_pid=101)
        lease = operation.acquire_account_lease(account_id=account_id, run_id=run_id, ttl_seconds=120)
        self.assertTrue(lease)
        with self.assertRaises(PermissionError):
            operation.finish_run(
                run_id, status="success", execution_id="worker-stale", lease_token=lease,
            )
        self.assertEqual("running", operation.get_run(run_id)["status"])
        with self.assertRaises(PermissionError):
            operation.finish_run(
                run_id, status="success", execution_id="worker-current", lease_token="wrong",
            )
        finished = operation.finish_run(
            run_id, status="success", execution_id="worker-current", lease_token=lease,
        )
        self.assertEqual("success", finished["status"])
        self.assertEqual("worker-current", finished["execution_id"])

    def test_deactivated_remote_write_stays_terminal_and_cannot_retry(self):
        account_id = self._runtime_account("deactivated-write@example.test")
        task = operation.create_runtime_task(
            task_type="codex_retry", account_id=account_id, email="deactivated-write@example.test",
        )
        run_id = int(task["run"]["id"])
        operation.claim_run(run_id, execution_id="deactivated-worker", worker_pid=708)
        lease = operation.acquire_account_lease(account_id=account_id, run_id=run_id)
        operation.record_remote_intent(
            run_id, execution_id="deactivated-worker", lease_token=lease, action="codex_oauth",
        )

        result = operation.finish_run(
            run_id,
            execution_id="deactivated-worker",
            lease_token=lease,
            status="deactivated",
            error="账号已废（account_deleted）",
        )

        self.assertEqual("deactivated", result["status"])
        detail = operation.get_task(int(task["id"])) or {}
        self.assertEqual("account_deactivated", detail["target_status"])
        self.assertEqual([], detail["next_actions"])
        with self.assertRaisesRegex(ValueError, "账号已废号"):
            operation.retry_runtime_task(int(task["id"]))

    def test_currently_deactivated_account_blocks_retry_under_account_lock(self):
        account_id = self._runtime_account("deactivated-current@example.test")
        task = operation.create_runtime_task(
            task_type="codex_retry", account_id=account_id, email="deactivated-current@example.test",
        )
        operation.finish_run(int(task["run"]["id"]), status="failed", error="temporary failure")
        self.assertTrue(db.mark_account_deactivated(account_id, reason="account_deleted"))

        with storage_hooks.observe_account_owner_reads() as get_row:
            with self.assertRaisesRegex(ValueError, "账号已废号"):
                operation.retry_runtime_task(int(task["id"]))

        self.assertTrue(any(
            call.kwargs.get("conn") is not None and call.kwargs.get("for_update") is True
            for call in get_row.call_args_list
        ))

    def test_deactivated_account_is_fenced_before_handler_and_lease(self):
        account_id = self._runtime_account("deactivated-fence@example.test")
        task = operation.create_runtime_task(
            task_type="synthetic_deactivated_fence",
            account_id=account_id,
            email="deactivated-fence@example.test",
            source_system="native_operations",
            source_id="deactivated-fence-1",
        )
        run_id = int(task["run"]["id"])
        self.assertTrue(db.mark_account_deactivated(account_id, reason="account_deleted"))
        called = threading.Event()

        def handler(_context):
            called.set()
            return task_gateway.OperationResult.success()

        self._register("synthetic_deactivated_fence", handler)
        result = task_gateway._execute_operation_handler("synthetic_deactivated_fence", run_id)
        self.assertEqual("deactivated", result["status"])
        self.assertFalse(called.is_set())
        self.assertEqual("deactivated", operation.get_run(run_id)["status"])

        active = operation.create_runtime_task(
            task_type="synthetic_deactivated_lease",
            account_id=self._runtime_account("deactivated-lease@example.test"),
            email="deactivated-lease@example.test",
            source_system="native_operations",
            source_id="deactivated-lease-1",
        )
        active_run_id = int(active["run"]["id"])
        operation.claim_run(active_run_id, execution_id="deactivated-lease-worker", worker_pid=709)
        lease_account_id = int(active["account_id"])
        self.assertTrue(db.mark_account_deactivated(lease_account_id, reason="account_deleted"))
        with self.assertRaises(OperationAccountDeactivated):
            operation.acquire_account_lease(
                account_id=lease_account_id,
                run_id=active_run_id,
            )

    def test_heartbeat_exception_latches_lease_loss_without_thread_crash(self):
        with patch.object(threading.Thread, "start"):
            lease = task_gateway.OperationLease(
                run_id=1, account_id=1, resource_family="synthetic", token="synthetic",
                ttl_seconds=120,
            )
        with patch.object(operation, "heartbeat_run", side_effect=RuntimeError("synthetic DB loss")):
            self.assertFalse(lease.heartbeat())
        self.assertTrue(lease.lost)
        with patch.object(operation, "heartbeat_run", return_value=True) as heartbeat:
            self.assertFalse(lease.heartbeat())
        heartbeat.assert_not_called()
