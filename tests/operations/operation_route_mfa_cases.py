"""操作HTTP的mfa主题回归。"""
from __future__ import annotations
from unittest.mock import patch
from core.operations import action_service, task_gateway
from webui.routes import operations


class OperationRouteMfaCases:
    def test_mfa_diagnostic_rejects_other_sources_and_bulk_facts_before_dispatch(self):
        client = self._client()
        overrides = (
            {"task_type": "live_check"},
            {"source_system": "account_action_tasks"},
            {"parent_task_id": 7},
            {"bulk_batch_id": "7"},
            {"bulk_round_id": "7"},
            {"bulk_target_id": "7"},
            {"data": {"bulk_target_round_id": 7}},
            {"runs": [{"id": 50, "data": {"bulk_target_round_id": 7}}]},
        )
        for values in overrides:
            with (
                self.subTest(facts=values),
                patch.object(operations.operation_task_store, "get_task", return_value=self._task(**values)),
                patch("core.bulk_operations.service.retry_managed_task", return_value={"accepted": True}) as managed_retry,
                patch.object(task_gateway, "operation_action") as action,
                patch.object(action_service.codex_operation_service, "retry_task") as retry_task,
            ):
                response = client.post("/api/operations/41/retry", json={
                    "driver": "protocol", "diagnostic_after_mfa": True,
                })
                self.assertEqual(400, response.status_code)
                managed_retry.assert_not_called()
                action.assert_not_called()
                retry_task.assert_not_called()


    def test_mfa_diagnostic_passes_only_to_single_codex_retry_service(self):
        client = self._client()
        queued = {"accepted": True, "task_id": 41, "run_id": 52, "status": "queued"}
        with (
            patch.object(operations.operation_task_store, "get_task", return_value=self._task()),
            patch("core.bulk_operations.service.retry_managed_task", return_value=None) as managed_retry,
            patch.object(task_gateway, "operation_action") as action,
            patch.object(action_service.codex_operation_service, "retry_task", return_value=queued) as retry_task,
        ):
            response = client.post("/api/operations/41/retry", json={
                "driver": "protocol", "diagnostic_after_mfa": True,
            })
        self.assertEqual(202, response.status_code)
        self.assertTrue(response.get_json()["ok"])
        self.assertEqual(52, response.get_json()["run_id"])
        retry_task.assert_called_once_with(
            41, trigger="manual_retry", driver="protocol", diagnostic_after_mfa=True,
        )
        managed_retry.assert_not_called()
        action.assert_not_called()


    def test_mfa_diagnostic_allows_single_task_in_legacy_batch_without_managed_dispatch(self):
        client = self._client()
        queued = {"accepted": True, "task_id": 41, "run_id": 52, "status": "queued"}
        for facts in (
            {"batch_id": 7},
            {"runs": [{"id": 50, "batch_id": 7, "data": {}}]},
            {"batch_id": 7, "parent_task_id": None, "data": {},
             "runs": [{"id": 50, "batch_id": 7, "data": {}}, {"id": 51, "batch_id": 7, "data": {}}]},
        ):
            with (
                self.subTest(facts=facts),
                patch.object(operations.operation_task_store, "get_task", return_value=self._task(**facts)),
                patch("core.bulk_operations.service.retry_managed_task") as managed_retry,
                patch.object(task_gateway, "operation_action") as action,
                patch.object(action_service.codex_operation_service, "retry_task", return_value=queued) as retry_task,
            ):
                response = client.post("/api/operations/41/retry", json={
                    "driver": "protocol", "diagnostic_after_mfa": True,
                })
                self.assertEqual(202, response.status_code)
                self.assertEqual(52, response.get_json()["run_id"])
                retry_task.assert_called_once_with(
                    41, trigger="manual_retry", driver="protocol", diagnostic_after_mfa=True,
                )
                managed_retry.assert_not_called()
                action.assert_not_called()


    def test_false_mfa_diagnostic_keeps_normal_retry_arguments_and_bulk_path(self):
        client = self._client()
        queued = {"accepted": True, "task_id": 41, "run_id": 52, "status": "queued"}
        with (
            patch.object(operations.operation_task_store, "get_task", return_value=self._task()),
            patch("core.bulk_operations.service.retry_managed_task", return_value=None) as managed_retry,
            patch.object(action_service.codex_operation_service, "retry_task", return_value=queued) as retry_task,
        ):
            response = client.post("/api/operations/41/retry", json={
                "driver": "protocol", "diagnostic_after_mfa": False,
            })
        self.assertEqual(202, response.status_code)
        retry_task.assert_called_once_with(41, trigger="manual_retry", driver="protocol")
        managed_retry.assert_called_once_with(41, request_key=None)


    def test_false_mfa_diagnostic_preserves_existing_managed_retry(self):
        client = self._client()
        queued = {"ok": True, "accepted": True, "round_id": "52"}
        with (
            patch.object(operations.operation_task_store, "get_task", return_value=self._task(
                data={"bulk_target_round_id": 7},
            )),
            patch("core.bulk_operations.service.retry_managed_task", return_value=queued) as managed_retry,
            patch.object(task_gateway, "operation_action") as action,
            patch.object(action_service.codex_operation_service, "retry_task") as retry_task,
        ):
            response = client.post("/api/operations/41/retry", json={"diagnostic_after_mfa": False})
        self.assertEqual(202, response.status_code)
        self.assertEqual("52", response.get_json()["round_id"])
        managed_retry.assert_called_once_with(41, request_key=None)
        action.assert_not_called()
        retry_task.assert_not_called()


    def test_unregistered_native_maintenance_type_cannot_fall_through_to_oauth(self):
        client = self._client()
        task = self._task(task_type="live_check")
        with (
            patch.object(operations.operation_task_store, "get_task", return_value=task),
            patch.object(action_service.codex_operation_service, "retry_task") as retry_task,
        ):
            response = client.post("/api/operations/41/retry")

        self.assertEqual(409, response.status_code)
        self.assertIn("历史任务", response.get_json()["error"])
        retry_task.assert_not_called()
