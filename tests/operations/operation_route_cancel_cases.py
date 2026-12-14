"""操作HTTP的cancel主题回归。"""
from __future__ import annotations
from unittest.mock import Mock, patch
from core.operations import action_service, task_gateway
from core.storage.operations import store as operation
from webui.routes import operations


class OperationRouteCancelCases:
    def test_single_delete_reports_active_task_without_hiding_it(self):
        client = self._client()
        with patch.object(
            operations.operation_task_store,
            "delete_tasks",
            create=True,
            return_value={
                "deleted": [],
                "deleted_count": 0,
                "skipped": [{"task_id": 41, "error": "任务仍在执行，不能删除"}],
                "skipped_count": 1,
            },
        ):
            response = client.post("/api/operations/41/delete")

        self.assertEqual(409, response.status_code)
        self.assertFalse(response.get_json()["deleted"])
        self.assertIn("执行", response.get_json()["error"])


    def test_bulk_cancel_rechecks_queued_state_before_dispatch(self):
        from core.operations import task_center_cancel

        client = self._client()
        queued = self._task(status="queued", runs=[{"id": 55, "status": "queued"}])
        with (
            patch.object(operation, "get_action_tasks_many", create=True, return_value={41: queued}),
            patch.object(task_gateway, "operation_action", return_value=None),
            patch.object(task_center_cancel.common, "_connect"),
            patch.object(task_center_cancel.cancellation, "cancel_runs_many", return_value={
                55: {"id": 55, "status": "running", "cancel_skipped": True,
                     "message": "任务状态已变化，请刷新后重试"},
            }) as cancel_many,
            patch.object(action_service.codex_operation_service, "request_cancel",
                         side_effect=AssertionError("批量入口不能回退逐 Run 取消")),
        ):
            response = client.post(
                "/api/operations/bulk",
                json={"action": "cancel", "task_ids": [41]},
            )

        self.assertEqual(200, response.status_code)
        payload = response.get_json()
        self.assertEqual(0, payload["accepted_count"])
        self.assertEqual(1, payload["skipped_count"])
        self.assertIn("状态", payload["skipped"][0]["error"])
        cancel_many.assert_called_once()
        self.assertEqual(cancel_many.call_args.args[1], [
            {"id": 55, "expected_status": "queued", "reason": "用户手动停止 Codex 补跑"},
        ])


    def test_bulk_cancel_does_not_load_selected_tasks_event_history(self):
        client = self._client()
        tasks = {
            task_id: self._task(
                id=task_id, task_type="account_completion", source_system="webui_runtime",
                status="queued", runs=[{"id": task_id + 100, "status": "queued"}],
            )
            for task_id in (41, 42)
        }
        cancel = Mock(side_effect=lambda task: {"ok": True, "state": "cancelled"})
        with (
            patch.object(operation, "get_action_tasks_many", create=True, return_value=tasks) as read,
            patch.object(operation, "get_task", side_effect=AssertionError("unexpected per-task read")),
            patch.object(task_gateway, "operation_action", return_value=cancel),
        ):
            response = client.post(
                "/api/operations/bulk", json={"action": "cancel", "task_ids": [41, 42]},
            )

        self.assertEqual(200, response.status_code)
        self.assertEqual(2, response.get_json()["accepted_count"])
        self.assertEqual(0, response.get_json()["skipped_count"])
        read.assert_called_once_with([41, 42])
        self.assertEqual([41, 42], [call.args[0]["id"] for call in cancel.call_args_list])


    def test_single_cancel_and_terminate_do_not_load_event_history(self):
        client = self._client()
        task = self._task(status="queued", runs=[{"id": 55, "status": "queued"}])

        def read_without_events(task_id, *, include_events=True):
            if include_events:
                raise AssertionError("停止任务不应加载历史事件")
            return task

        for action in ("cancel", "terminate"):
            with (
                self.subTest(action=action),
                patch.object(operations.operation_task_store, "get_task", side_effect=read_without_events),
                patch.object(task_gateway, "operation_action", return_value=lambda task: {
                    "ok": True, "state": "cancelled",
                }),
            ):
                response = client.post(f"/api/operations/41/{action}")
                self.assertEqual(200, response.status_code)
                self.assertEqual("cancelled", response.get_json()["state"])


    def test_bulk_terminate_skips_queued_task(self):
        from core.operations import bulk_terminate_command
        client = self._client()
        with (
            patch.object(bulk_terminate_command, "submit", return_value={
                "ok": True, "accepted": True, "command_id": 81, "task_id": 82, "run_id": 83,
            }) as submit,
            patch.object(action_service, "accept_bulk_operation_action", side_effect=AssertionError("HTTP execution")),
        ):
            response = client.post(
                "/api/operations/bulk",
                json={"action": "terminate", "task_ids": [41, 42]},
            )

        self.assertEqual(202, response.status_code)
        payload = response.get_json()
        self.assertTrue(payload["accepted"])
        self.assertEqual("81", payload["command_id"])
        self.assertNotIn("accepted_count", payload)
        submit.assert_called_once_with([41, 42], request_key=None)
