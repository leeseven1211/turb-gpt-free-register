from __future__ import annotations
from unittest.mock import patch
from core.operations import task_gateway
from core.storage.operations import store as operation




class EmailChangeDurableOperationTestsCases1:
    def test_submit_and_account_conflict_use_native_durable_task(self):
        from core.accounts.email_change import service as email_change_service

        with patch(
            "core.runtime.capabilities.require_email_source",
            return_value=(True, ""),
        ):
            first = email_change_service.submit_email_change(
                self.account_id, source="outlook", dispatch=False,
            )
            second = email_change_service.submit_email_change(
                self.account_id, source="outlook", dispatch=False,
            )

        self.assertTrue(first["accepted"])
        self.assertEqual("email_change", first["task_type"])
        self.assertTrue(second["busy"])
        task = operation.get_task(first["task_id"], include_events=False)
        self.assertEqual("native_operations", task["source_system"])
        self.assertEqual("email_change", task["task_type"])

    def test_submit_rejects_configured_but_unavailable_email_source_before_enqueue(self):
        from core.accounts.email_change import service as email_change_service

        with patch(
            "core.runtime.capabilities.require_email_source",
            return_value=(False, "邮箱池没有可用 Outlook 素材"),
        ), patch.object(task_gateway, "submit_durable_operation") as submit:
            result = email_change_service.submit_email_change(
                self.account_id,
                source="outlook",
                dispatch=False,
            )

        self.assertFalse(result["accepted"])
        self.assertIn("邮箱池没有可用", result["error"])
        submit.assert_not_called()

    def test_remote_receipt_phase_can_open_verify_boundary_without_retrying(self):
        created = operation.create_runtime_task(
            task_type="email_change",
            account_id=self.account_id,
            email="queue@example.test",
            trigger="test",
        )
        run = operation.claim_run(
            created["run"]["id"], execution_id="exec-email-change", worker_pid=1,
        )
        context = task_gateway.OperationHandlerContext(run, execution_id="exec-email-change")
        with context.lease():
            context.remote_request_started(
                "change_email.begin", request_id="begin-1",
            )
            context.remote_request_receipt(
                outcome="response_received",
                action="change_email.begin",
                request_id="begin-1",
                detail={"phase_complete": True, "remote_response_confirmed": True},
            )
            context.remote_request_started(
                "change_email.verify", request_id="verify-1",
            )
