"""维护任务的持久交接和本地缓存所有权。"""
from __future__ import annotations
from pathlib import Path
import threading
import types
from unittest.mock import Mock, patch
from tests.runtime.support_handoff import HandoffFixture


class SentinelHandoffTests(HandoffFixture):
    def test_sentinel_acceptance_creates_durable_run_without_lease_or_executor(self):
        service = self.sentinel_service()
        receipt = service.start_check()
        self.assertTrue(receipt["accepted"])
        self.assertTrue(receipt["started"])
        self.assertEqual((11, 19, "queued"), (receipt["task_id"], receipt["run_id"], receipt["status"]))
        service._lease.assert_not_called()
        service.executor.assert_not_called()
        self.gateway._execute_operation_handler.assert_not_called()
        submitted = self.gateway.submit_durable_operation.call_args.kwargs
        self.assertEqual({"cache_key": self.sentinel._cache_key(service)}, submitted["data"])
        self.assertFalse(submitted["dispatch"])

    def test_sentinel_duplicate_reuses_persisted_task_run_across_service_instances(self):
        self.queue.request_check.side_effect = None
        self.queue.request_check.return_value = {"accepted": True, "reused": True, "task_id": 11, "run_id": 19, "status": "queued"}
        service = self.sentinel_service()
        receipt = service.start_check()
        self.assertFalse(receipt["started"])
        self.assertTrue(receipt["running"])
        self.assertEqual((11, 19), (receipt["task_id"], receipt["run_id"]))
        self.gateway.submit_durable_operation.assert_not_called()
        service._lease.assert_not_called()

    def test_sentinel_status_after_web_restart_reads_durable_activity_without_claim(self):
        service = self.sentinel_service()
        self.queue.active_check.return_value = {"task_id": 11, "run_id": 19, "status": "queued"}
        self.assertTrue(service.status()["running"])
        self.queue.active_check.assert_called_once_with(self.sentinel._cache_key(service))
        service._lease.assert_not_called()
        service.executor.assert_not_called()

    def test_sentinel_worker_rebuilds_from_trusted_cache_and_acquires_only_at_execution(self):
        self.role, self.open = "worker", True
        service = self.sentinel_service()
        lease = Mock()
        service._lease.side_effect = None
        service._lease.return_value = lease
        service._run_check = Mock(return_value=self.assetcheck("refreshed"))
        service.status = Mock(return_value={"last_status": "refreshed"})
        context = types.SimpleNamespace(run={"data": {"cache_key": self.sentinel._cache_key(service)}},
            run_id=19, task_id=11, checkpoint=Mock(), defer=Mock())
        with patch.object(self.sentinel, "get_service", return_value=service):
            self.sentinel._SERVICE_INSTANCES.clear()
            result = self.sentinel._handle_check(context)
        self.assertEqual("success", result.status)
        service._lease.assert_called_once_with(create=True)
        service._run_check.assert_called_once_with(lease)
        self.assertEqual((19, 11), (service._queued_run_id, service._queued_task_id))

    def test_sentinel_closed_gate_defers_same_run_before_cache_lease(self):
        service = self.sentinel_service()
        context = types.SimpleNamespace(run={"data": {"cache_key": self.sentinel._cache_key(service)}},
            run_id=19, task_id=11, checkpoint=Mock(), defer=Mock(return_value={"status": "deferred"}))
        with patch.object(self.sentinel, "get_service", return_value=service):
            result = self.sentinel._handle_check(context)
        self.assertEqual("deferred", result["status"])
        service._lease.assert_not_called()
        self.gateway.submit_durable_operation.assert_not_called()

    def test_sentinel_terminal_receipt_does_not_report_its_own_run_as_active(self):
        self.role, self.open = "worker", True
        service = self.sentinel_service()
        lease = Mock()
        service._lease.side_effect = None
        service._lease.return_value = lease
        def finish(current):
            current.close()
            service._running = False
            service._last_status = "refreshed"
            return self.assetcheck("refreshed")
        service._run_check = Mock(side_effect=finish)
        self.queue.active_check.return_value = {"task_id": 11, "run_id": 19, "status": "running"}
        context = types.SimpleNamespace(run={"data": {"cache_key": self.sentinel._cache_key(service)}},
            run_id=19, task_id=11, checkpoint=Mock())
        with patch.object(self.sentinel, "get_service", return_value=service):
            result = self.sentinel._handle_check(context)
        self.assertFalse(result.summary["running"])
        self.assertEqual("refreshed", result.summary["last_status"])
        self.queue.active_check.assert_not_called()

    def test_sentinel_changed_trusted_cache_does_not_fetch_original_or_new_location(self):
        self.role, self.open = "worker", True
        service = self.sentinel_service()
        context = types.SimpleNamespace(run={"data": {"cache_key": "different"}}, run_id=19, task_id=11, checkpoint=Mock())
        with patch.object(self.sentinel, "get_service", return_value=service):
            result = self.sentinel._handle_check(context)
        self.assertEqual("maintenance_cache_changed", result.summary["error_code"])
        service._lease.assert_not_called()

    def test_sentinel_owner_loss_after_cache_lease_defers_and_closes_before_remote(self):
        self.role, self.open = "worker", True
        service = self.sentinel_service()
        lease = Mock()
        def acquire(*, create):
            self.open = False
            return lease
        service._lease.side_effect = acquire
        service._run_check = Mock(side_effect=AssertionError("must not start remote check"))
        context = types.SimpleNamespace(run={"data": {"cache_key": self.sentinel._cache_key(service)}},
            run_id=19, task_id=11, checkpoint=Mock(), defer=Mock(return_value={"status": "deferred"}))
        with patch.object(self.sentinel, "get_service", return_value=service):
            self.assertEqual("deferred", self.sentinel._handle_check(context)["status"])
        lease.close.assert_called_once()
        self.assertFalse(service._running)

    def test_sentinel_cancel_checkpoint_after_lease_closes_without_remote(self):
        self.role, self.open = "worker", True
        service = self.sentinel_service()
        lease = Mock()
        service._lease.side_effect = None
        service._lease.return_value = lease
        service._run_check = Mock(side_effect=AssertionError("must not start remote check"))
        context = types.SimpleNamespace(run={"data": {"cache_key": self.sentinel._cache_key(service)}},
            run_id=19, task_id=11, checkpoint=Mock(side_effect=[None, RuntimeError("cancel requested")]))
        with patch.object(self.sentinel, "get_service", return_value=service), self.assertRaisesRegex(RuntimeError, "cancel requested"):
            self.sentinel._handle_check(context)
        lease.close.assert_called_once()
        self.assertFalse(service._running)

    def test_web_actions_register_without_execution_handler_or_thread(self):
        self.assertTrue(hasattr(self.sentinel, "register_actions"))
        with patch.object(threading, "Thread", side_effect=AssertionError("no request thread")):
            self.sentinel.register_actions()
        self.gateway.register_operation_handler.assert_not_called()
        values = self.gateway.register_operation_actions.call_args
        self.assertEqual("sentinel_maintenance_check", values.args[0])
        self.assertIs(self.sentinel._retry_check, values.kwargs["retry_handler"])
        self.assertIs(self.sentinel._cancel_check, values.kwargs["cancel_handler"])

    def test_sentinel_acceptance_failure_is_safe_and_does_not_write_cache_or_cancel(self):
        service = self.sentinel_service()
        self.queue.request_check.side_effect = RuntimeError("private database endpoint")
        result = service.start_check()
        self.assertFalse(result["started"])
        self.assertEqual("scheduler_store_unavailable", result["error_code"])
        self.assertNotIn("private", repr(result))
        service._lease.assert_not_called()
        service._persist_check.assert_not_called()
        self.gateway.default_operation_cancel.assert_not_called()

    def test_sentinel_cancel_only_writes_durable_cancel_request(self):
        service = self.sentinel_service()
        lease = service._pending_lease = Mock()
        service._queued_task_id = 11
        self.sentinel._SERVICE_INSTANCES["key"] = service
        self.sentinel._cancel_check({"id": 11})
        self.gateway.default_operation_cancel.assert_called_once_with({"id": 11})
        lease.close.assert_not_called()

    def test_explicit_sentinel_retry_uses_same_cache_lock_and_original_task(self):
        self.assertTrue(hasattr(self.sentinel, "_retry_check"), "cache-key retry seam absent")
        key = "a" * 64
        task = {"id": 11, "data": {"cache_key": key}, "source_system": "native_operations", "status": "failed"}
        receipt = self.sentinel._retry_check(task)
        self.assertEqual((11, 23), (receipt["task_id"], receipt["run_id"]))
        self.queue.request_check.assert_called_once()
        self.assertEqual(key, self.queue.request_check.call_args.args[0])
        self.assertEqual(11, self.operations.retry_runtime_task.call_args.args[0])
        self.gateway.submit_durable_operation.assert_not_called()

    def test_explicit_sentinel_retry_reuses_active_run_before_creating_attempt(self):
        self.assertTrue(hasattr(self.sentinel, "_retry_check"), "cache-key retry seam absent")
        self.queue.request_check.side_effect = None
        self.queue.request_check.return_value = {"accepted": True, "reused": True, "task_id": 11, "run_id": 19, "status": "queued"}
        receipt = self.sentinel._retry_check({"id": 11, "data": {"cache_key": "a" * 64}, "status": "failed"})
        self.assertEqual((11, 19), (receipt["task_id"], receipt["run_id"]))
        self.operations.retry_runtime_task.assert_not_called()

    def test_sentinel_busy_lease_defers_existing_run_without_replacement(self):
        self.role, self.open = "worker", True
        service = self.sentinel_service()
        service._lease.side_effect = None
        service._lease.return_value = None
        context = types.SimpleNamespace(run={"data": {"cache_key": self.sentinel._cache_key(service)}},
            run_id=19, task_id=11, checkpoint=Mock(), defer=Mock(return_value={"status": "deferred"}))
        with patch.object(self.sentinel, "get_service", return_value=service):
            self.assertEqual({"status": "deferred"}, self.sentinel._handle_check(context))
        context.defer.assert_called_once_with(delay_seconds=1, reason="maintenance_cache_busy")
        self.gateway.submit_durable_operation.assert_not_called()

    def test_cache_directory_configuration_is_explicit_stable_and_not_hot_switched(self):
        self.assertTrue(hasattr(self.sentinel, "configure_cache_directory"))
        with self.assertRaises(ValueError):
            self.sentinel.configure_cache_directory(Path("relative/cache"))
        self.sentinel.configure_cache_directory(Path("/fixture/stable/sentinel"))
        service = self.sentinel.get_service()
        self.assertEqual(Path("/fixture/stable/sentinel"), service.manager.cache_dir)
        self.sentinel.configure_cache_directory(Path("/fixture/stable/sentinel"))
        with self.assertRaises(RuntimeError):
            self.sentinel.configure_cache_directory(Path("/fixture/other"))
