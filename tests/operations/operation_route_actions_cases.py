"""操作HTTP的actions主题回归。"""
from __future__ import annotations
from unittest.mock import Mock, patch
from core.operations import action_service, concurrency, task_gateway
from core.storage.operations import store as operation
from webui.routes import operations


class OperationRouteActionsCases:
    def test_registered_maintenance_cancel_action_and_native_codex_cancel_are_separate(self):
        maintenance_type = "deactivation_mail"
        task_gateway.register_operation_handler(
            maintenance_type,
            lambda _context: task_gateway.OperationResult.success(),
            source_systems=("native_operations",),
        )
        try:
            client = self._client()
            maintenance_task = self._task(
                task_type=maintenance_type,
                source_system="native_operations",
                runs=[{"id": 53, "status": "running"}],
            )
            with (
                patch.object(operations.operation_task_store, "get_task", return_value=maintenance_task),
                patch.object(
                    operation,
                    "request_run_cancel",
                    return_value={"id": 53, "status": "cancelling"},
                ) as request_run_cancel,
                patch.object(task_gateway, "notify_dispatch") as notify,
            ):
                response = client.post("/api/operations/41/cancel")
            self.assertEqual(200, response.status_code)
            self.assertEqual("cancelling", response.get_json()["state"])
            request_run_cancel.assert_called_once_with(
                53,
                reason="用户手动停止统一 durable operation",
            )
            notify.assert_called_once()
        finally:
            task_gateway.unregister_operation_handler(maintenance_type)

        native_task = self._task(
            runs=[{"id": 54, "status": "running"}],
        )
        with (
            patch.object(operations.operation_task_store, "get_task", return_value=native_task),
            patch.object(
                action_service.codex_operation_service,
                "request_cancel",
                return_value={"ok": True, "run_id": 54, "state": "cancelling"},
            ) as request_cancel,
        ):
            response = client.post("/api/operations/41/cancel")

        self.assertEqual(200, response.status_code)
        request_cancel.assert_called_once_with(run_id=54)


    def test_registered_maintenance_terminate_action_and_native_codex_terminate_are_separate(self):
        maintenance_type = "deactivation_mail"
        task_gateway.register_operation_handler(
            maintenance_type,
            lambda _context: task_gateway.OperationResult.success(),
            source_systems=("native_operations",),
        )
        try:
            client = self._client()
            maintenance_task = self._task(
                task_type=maintenance_type,
                source_system="native_operations",
                runs=[{"id": 63, "status": "running"}],
            )
            with (
                patch.object(operations.operation_task_store, "get_task", return_value=maintenance_task),
                patch.object(
                    operation,
                    "terminate_run",
                    return_value={"id": 63, "status": "stopped"},
                ) as terminate_run,
                patch.object(task_gateway, "notify_dispatch") as notify,
            ):
                response = client.post("/api/operations/41/terminate")
            self.assertEqual(200, response.status_code)
            self.assertEqual("stopped", response.get_json()["state"])
            terminate_run.assert_called_once_with(
                63,
                reason="用户手动终止统一 durable operation",
            )
            notify.assert_called_once()
        finally:
            task_gateway.unregister_operation_handler(maintenance_type)

        native_task = self._task(
            runs=[{"id": 64, "status": "running"}],
        )
        with (
            patch.object(operations.operation_task_store, "get_task", return_value=native_task),
            patch.object(
                action_service.codex_operation_service,
                "terminate",
                return_value={"ok": True, "run_id": 64, "state": "stopped"},
            ) as terminate,
        ):
            response = client.post("/api/operations/41/terminate")

        self.assertEqual(200, response.status_code)
        terminate.assert_called_once_with(run_id=64)


    def test_bulk_operation_action_reuses_registered_handler_and_skips_active_task(self):
        task_type = "bulk_live_check"
        retry = Mock(return_value={"accepted": True, "busy": False, "run_id": 71})
        with patch.object(concurrency, "resolve_admission_class", return_value=concurrency.POLICIES["live_check"]):
            task_gateway.register_operation_handler(
                task_type,
                lambda _context: task_gateway.OperationResult.success(),
                source_systems=("native_operations",),
                retry_handler=retry,
            )
        tasks = {
            41: self._task(task_type=task_type, status="failed"),
            42: self._task(task_type=task_type, status="running"),
        }
        try:
            client = self._client()
            with (
                patch.object(operation, "get_action_tasks_many", create=True, return_value=tasks),
                patch.object(operation, "get_task", side_effect=AssertionError("unexpected per-task read")),
            ):
                response = client.post(
                    "/api/operations/bulk",
                    json={"action": "retry", "task_ids": [41, 42]},
                )
        finally:
            task_gateway.unregister_operation_handler(task_type)

        self.assertEqual(200, response.status_code)
        payload = response.get_json()
        self.assertEqual(1, payload["accepted_count"])
        self.assertEqual(1, payload["skipped_count"])
        self.assertEqual(41, payload["accepted"][0]["task_id"])
        self.assertEqual(42, payload["skipped"][0]["task_id"])
        self.assertIn("执行", payload["skipped"][0]["error"])
        retry.assert_called_once_with(tasks[41])


    def test_bulk_operation_rejects_unknown_action_and_excessive_task_ids(self):
        client = self._client()

        with patch.object(
            operations.operation_task_store,
            "delete_tasks_many",
            create=True,
            return_value={
                "deleted": [41],
                "deleted_count": 1,
                "skipped": [],
                "skipped_count": 0,
            },
        ) as delete_tasks:
            delete = client.post(
                "/api/operations/bulk",
                json={"action": "delete", "task_ids": [41]},
            )
        self.assertEqual(200, delete.status_code)
        self.assertEqual("delete", delete.get_json()["action"])
        delete_tasks.assert_called_once_with([41])

        invalid = client.post(
            "/api/operations/bulk",
            json={"action": "unsupported", "task_ids": [41]},
        )
        self.assertEqual(400, invalid.status_code)

        excessive = client.post(
            "/api/operations/bulk",
            json={"action": "retry", "task_ids": list(range(1, 102))},
        )
        self.assertEqual(400, excessive.status_code)

        for invalid_id in (1.9, True):
            response = client.post(
                "/api/operations/bulk",
                json={"action": "retry", "task_ids": [invalid_id]},
            )
            self.assertEqual(400, response.status_code)


    def test_single_delete_uses_task_store_and_returns_deleted_task(self):
        client = self._client()
        with patch.object(
            operations.operation_task_store,
            "delete_tasks",
            create=True,
            return_value={
                "deleted": [41],
                "deleted_count": 1,
                "skipped": [],
                "skipped_count": 0,
            },
        ) as delete_tasks:
            response = client.post("/api/operations/41/delete")

        self.assertEqual(200, response.status_code)
        self.assertTrue(response.get_json()["deleted"])
        delete_tasks.assert_called_once_with([41])
