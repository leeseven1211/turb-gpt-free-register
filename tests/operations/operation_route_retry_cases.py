"""操作HTTP的retry主题回归。"""
from __future__ import annotations
from unittest.mock import Mock, patch
from core.operations import action_service, task_gateway
from core.storage.operations import store as operation
from webui import runtime
from webui.routes import operations


class OperationRouteRetryCases:
    def test_real_native_maintenance_types_use_shared_default_retry(self):
        client = self._client()
        task_types = (
            "live_check", "token_refresh", "plan_check", "deactivation_mail",
            "codex_token_refresh",
        )
        registered = []
        try:
            for index, task_type in enumerate(task_types, start=1):
                task_gateway.register_operation_handler(
                    task_type,
                    lambda _context: task_gateway.OperationResult.success(),
                    source_systems=("native_operations",),
                )
                registered.append(task_type)
                task = self._task(task_type=task_type)
                with (
                    patch.object(operations.operation_task_store, "get_task", return_value=task),
                    patch.object(operation, "retry_runtime_task", return_value={"id": 100 + index}) as retry,
                    patch.object(task_gateway, "notify_dispatch") as notify,
                ):
                    response = client.post("/api/operations/41/retry")
                self.assertEqual(202, response.status_code)
                self.assertTrue(response.get_json()["accepted"])
                self.assertFalse(response.get_json()["busy"])
                retry.assert_called_once_with(
                    41,
                    trigger="manual_retry",
                    data={"retry_action": "manual_retry"},
                )
                notify.assert_called_once()
        finally:
            for task_type in registered:
                task_gateway.unregister_operation_handler(task_type)


    def test_native_registered_action_is_not_visible_to_legacy_source(self):
        client = self._client()
        retry = lambda _task: {"accepted": True, "busy": False}
        task_gateway.register_operation_handler(
            "live_check",
            lambda _context: task_gateway.OperationResult.success(),
            source_systems=("native_operations",),
            retry_handler=retry,
        )
        try:
            task = self._task(
                task_type="live_check",
                source_system="account_action_tasks",
            )
            with (
                patch.object(operations.operation_task_store, "get_task", return_value=task),
                patch.object(operation, "retry_runtime_task") as durable_retry,
            ):
                response = client.post("/api/operations/41/retry")
        finally:
            task_gateway.unregister_operation_handler("live_check")

        self.assertEqual(409, response.status_code)
        self.assertIn("历史任务", response.get_json()["error"])
        durable_retry.assert_not_called()


    def test_request_unknown_dispatches_registered_retry_as_a_new_run(self):
        client = self._client()
        task_type = "token_refresh"
        retry = Mock(return_value={"accepted": True, "busy": False, "run_id": 52})
        task_gateway.register_operation_handler(
            task_type,
            lambda _context: task_gateway.OperationResult.success(),
            source_systems=("native_operations",),
            retry_handler=retry,
        )
        try:
            task = self._task(
                task_type=task_type,
                source_system="native_operations",
                status="attention_required",
                result_summary={"outcome": "request_unknown", "reconcile_required": True},
            )
            with (
                patch.object(operations.operation_task_store, "get_task", return_value=task),
                patch.object(task_gateway, "operation_action", wraps=task_gateway.operation_action) as action,
            ):
                response = client.post("/api/operations/41/retry")
        finally:
            task_gateway.unregister_operation_handler(task_type)

        self.assertEqual(202, response.status_code)
        self.assertTrue(response.get_json()["accepted"])
        action.assert_called_once()
        retry.assert_called_once_with(task)


    def test_deactivated_task_is_rejected_before_registered_retry(self):
        client = self._client()
        task_type = "token_refresh"
        retry = Mock(return_value={"accepted": True, "busy": False, "run_id": 52})
        task_gateway.register_operation_handler(
            task_type,
            lambda _context: task_gateway.OperationResult.success(),
            source_systems=("native_operations",),
            retry_handler=retry,
        )
        try:
            task = self._task(
                task_type=task_type,
                status="deactivated",
                target_status="account_deactivated",
            )
            with patch.object(operations.operation_task_store, "get_task", return_value=task):
                response = client.post("/api/operations/41/retry")
        finally:
            task_gateway.unregister_operation_handler(task_type)

        self.assertEqual(409, response.status_code)
        self.assertTrue(response.get_json()["deactivated"])
        retry.assert_not_called()


    def test_retry_resolves_historical_run_source_instead_of_using_operation_id(self):
        task = self._task(
            task_type="plan_check", source_system="account_action_tasks",
            runs=[{"source_system": "account_action_tasks", "source_id": "17"}],
        )
        with (
            patch.object(operation, "get_task", return_value=task),
            patch.object(task_gateway, "operation_action", return_value=None),
            patch.object(action_service, "retry_legacy_account_task", return_value=({"ok": True}, 202)) as retry,
        ):
            response = self._client().post("/api/operations/41/retry")
        self.assertEqual(202, response.status_code)
        retry.assert_called_once()
        self.assertEqual((17,), retry.call_args.args)

    def test_deactivated_legacy_account_task_is_rejected_before_its_retry_service(self):
        client = self._client()
        task = self._task(
            task_type="plan_check",
            source_system="account_action_tasks",
            account_id=7,
        )
        with (
            patch.object(operations.operation_task_store, "get_task", return_value={
                **task, "runs": [{"source_system": "account_action_tasks", "source_id": "17"}],
            }),
            patch.object(action_service.account_task_store, "get_task", return_value={**task, "id": 17}),
            patch.object(
                runtime.db,
                "get_account",
                return_value={"id": 7, "email": "deactivated@example.test", "account_status": "deactivated"},
            ),
            patch.object(runtime.plan_check_service, "enqueue_account_plan_check") as enqueue,
        ):
            response = client.post("/api/operations/41/retry")

        self.assertEqual(409, response.status_code)
        self.assertTrue(response.get_json()["deactivated"])
        enqueue.assert_not_called()


    def test_oauth_deactivated_projection_rejects_legacy_account_task_retry(self):
        client = self._client()
        task = self._task(
            task_type="plan_check",
            source_system="account_action_tasks",
            account_id=7,
        )
        with (
            patch.object(operations.operation_task_store, "get_task", return_value={
                **task, "runs": [{"source_system": "account_action_tasks", "source_id": "17"}],
            }),
            patch.object(action_service.account_task_store, "get_task", return_value={**task, "id": 17}),
            patch.object(
                runtime.db,
                "get_account",
                return_value={
                    "id": 7,
                    "email": "deactivated@example.test",
                    "codex_credential_state": "deactivated",
                },
            ),
            patch.object(runtime.plan_check_service, "enqueue_account_plan_check") as enqueue,
        ):
            response = client.post("/api/operations/41/retry")

        self.assertEqual(409, response.status_code)
        self.assertTrue(response.get_json()["deactivated"])
        enqueue.assert_not_called()
