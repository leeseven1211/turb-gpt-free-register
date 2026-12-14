"""Gateway 调度的独立主题回归。"""
from __future__ import annotations
import threading
from types import SimpleNamespace
from unittest.mock import patch
from tests.storage_support import operations_gateway_facts as fixture


class DispatcherLifecycleCases:
    def test_dependency_dispatcher_has_one_persistent_thread(self):
        from core.operations import task_gateway

        operation = SimpleNamespace(recover_stale_task_dependencies=lambda: 0)
        with patch.object(task_gateway, "_operation", return_value=operation):
            task_gateway.set_dependency_ready_handler(None)
            self.assertTrue(task_gateway.start_dependency_dispatcher(interval_seconds=0.05))
            self.assertFalse(task_gateway.start_dependency_dispatcher(interval_seconds=0.05))
            status = task_gateway.dependency_dispatcher_status()

        self.assertTrue(status["started"])
        self.assertEqual("operation-dependency-dispatcher", status["claim_owner"])
        self.assertTrue(task_gateway.stop_dependency_dispatcher(timeout=2))


    def test_dependency_dispatcher_recovers_after_capacity_store_error(self):
        """容量读取短暂失败后，原调度线程仍会继续轮询容量。"""
        from core.operations import task_gateway
        from core.storage.runtime_config import RuntimeConfigStoreError

        recovered = threading.Event()
        calls = []

        def available_slots():
            calls.append(1)
            if len(calls) == 1:
                raise RuntimeConfigStoreError("database_OperationalError")
            recovered.set()
            return 0

        operation = SimpleNamespace(recover_stale_task_dependencies=lambda: 0)
        with (
            patch.object(task_gateway, "_operation", return_value=operation),
            patch.object(task_gateway, "_executor", return_value=SimpleNamespace(available_slots=available_slots)),
            self.assertLogs(task_gateway.logger, level="ERROR") as captured,
        ):
            task_gateway.set_dependency_ready_handler(lambda _row: None)
            self.assertTrue(task_gateway.start_dependency_dispatcher(interval_seconds=0.05))
            try:
                self.assertTrue(recovered.wait(2), "读取恢复后调度线程没有继续轮询")
                self.assertTrue(task_gateway.dependency_dispatcher_status()["alive"])
            finally:
                task_gateway.stop_dependency_dispatcher(timeout=2)
        self.assertIn("dependency_scheduler_unavailable", captured.output[0])


    def test_deferred_handler_returns_without_terminal_finish(self):
        from core.operations import task_gateway

        queued = {"id": 7350, "task_id": 7351, "task_type": "maintenance_deferred_test", "data": {}}

        def requeue(_run_id, **kwargs):
            queued.update(status="queued", data=kwargs.get("data") or {})
            return queued

        def fail_terminal(*_args, **_kwargs):
            self.fail("延期执行不能写入终态")

        operation = SimpleNamespace(claim_run=lambda *_args, **_kwargs: queued,
            get_run=lambda *_args: queued,
            is_run_cancel_requested=lambda *_args: False, requeue_claimed_run=requeue,
            finish_run=fail_terminal)

        def handler(context):
            self.assertFalse(context.deferred)
            context.defer(delay_seconds=5, reason="等待远端状态", data={"deferred_poll": True})
            self.assertTrue(context.deferred)

        try:
            with patch.object(task_gateway, "_operation", return_value=operation):
                task_gateway.register_operation_handler("maintenance_deferred_test", handler)
                result = task_gateway._execute_operation_handler("maintenance_deferred_test", 7350)
        finally:
            task_gateway.unregister_operation_handler("maintenance_deferred_test")
        from core.storage.operations import store
        queued.update(store.get_run(7350))
        self.assertEqual(0, fixture.terminal_receipt_count(7350))
        self.assertEqual("deferred", result["status"])
        self.assertEqual("queued", queued["status"])
        self.assertTrue(queued["data"]["deferred_poll"])
