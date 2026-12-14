"""CodexTokenRefreshSubmissionTests：producer 场景，沿用原测试类收集与夹具。"""
from __future__ import annotations
import threading
from unittest.mock import patch
from core.operations import executor as account_operation_executor
from core.codex import token_refresh_service as service


class CodexTokenRefreshDurableProducerCases:
    def test_manual_submit_uses_durable_fence_when_credential_marker_is_missing(self):
        row = self._row(oauth_refresh_error=None, account_id="provider-account")
        with (
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(
                service.operation_runtime_store,
                "list_reconciliation_accounts",
                return_value=[{
                    "account_id": 17,
                    "run_status": "attention_required",
                    "remote_intent_state": "confirmed",
                    "reconcile_required": True,
                }],
            ) as list_fence,
            patch.object(service, "_durable_submit") as submit,
            patch.object(service.requests, "post") as post,
        ):
            blocked = service.enqueue_refresh(row["filename"])

        self.assertFalse(blocked["accepted"])
        self.assertEqual(service.NEEDS_RECONCILIATION, blocked["error_code"])
        self.assertTrue(blocked["reconcile_required"])
        self.assertEqual([17], list_fence.call_args.kwargs["account_ids"])
        submit.assert_not_called()
        post.assert_not_called()


    def test_reconcile_flag_blocks_clean_credential_before_durable_submit(self):
        row = self._row(oauth_refresh_error=None, account_id="provider-account")
        with (
            patch.object(service.db, "get_codex_account", return_value=row),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(
                service.operation_runtime_store,
                "list_reconciliation_accounts",
                return_value=[],
            ) as list_fence,
            patch.object(service.operation_runtime_store, "active_run_for_account", return_value=None),
            patch.object(service, "_register_worker"),
            patch.object(
                service,
                "_durable_submit",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "reused": False,
                    "task_id": 18,
                    "run_id": 19,
                    "status": "queued",
                },
            ) as submit,
            patch.object(service, "_update_account_state"),
            patch.object(service.requests, "post") as post,
        ):
            blocked = service.enqueue_refresh(
                row["filename"], reconcile=True, idempotency_key="clean-reconcile-attempt",
            )

        self.assertFalse(blocked["accepted"])
        self.assertEqual(service.NEEDS_RECONCILIATION, blocked["error_code"])
        self.assertEqual("manual_reconcile", blocked["next_action"])
        self.assertTrue(blocked["reconcile_required"])
        self.assertEqual([17], list_fence.call_args.kwargs["account_ids"])
        submit.assert_not_called()
        post.assert_not_called()


    def test_registration_is_once_only_under_concurrent_calls(self):
        service._HANDLER_REGISTERED = False
        with (
            patch.object(service.task_gateway, "register_operation_handler") as register,
            patch.object(service.task_gateway, "notify_dispatch"),
        ):
            threads = [threading.Thread(target=service._register_worker) for _ in range(8)]
            for thread in threads:
                thread.start()
            for thread in threads:
                thread.join(timeout=2)

        self.assertEqual(1, register.call_count)
        self.assertEqual(service.TASK_TYPE, register.call_args.args[0])


    def test_resume_only_lists_and_wakes_queued_runs(self):
        service._HANDLER_REGISTERED = False
        with (
            patch.object(service, "_register_worker"),
            patch.object(service.task_gateway, "notify_dispatch") as notify,
            patch.object(
                service.operation_runtime_store,
                "list_queued_runs",
                return_value=[{"task_type": service.TASK_TYPE}, {"task_type": "other"}],
            ),
            patch.object(service.operation_runtime_store, "claim_run") as claim,
        ):
            resumed = service.resume_queued()

        self.assertEqual(1, resumed)
        notify.assert_called_once_with()
        claim.assert_not_called()


    def test_cancel_is_durable_and_does_not_touch_process_local_executor(self):
        with (
            patch.object(
                service.operation_runtime_store,
                "request_run_cancel",
                return_value={"id": 72, "status": "cancelling"},
            ) as cancel,
            patch.object(service, "_update_account_state"),
            patch.object(service.task_gateway, "notify_dispatch") as notify,
            patch.object(account_operation_executor.executor, "submit") as direct_submit,
        ):
            result = service.request_cancel(run_id=72, email="submit@example.test")

        self.assertTrue(result["ok"])
        self.assertEqual("cancelling", result["state"])
        cancel.assert_called_once_with(72, reason="用户手动停止 Codex token refresh")
        notify.assert_called_once_with()
        direct_submit.assert_not_called()


    def test_producer_resolves_provider_account_id_before_fence_query(self):
        row = self._row(account_id="chatgpt-provider-account")
        with (
            patch.object(service._cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True),
            patch.object(service.db, "list_codex_accounts", return_value=[row]),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}) as get_account,
            patch.object(service, "_reconcile_abandoned_refresh_markers", return_value=0),
            patch.object(
                service.operation_runtime_store,
                "list_reconciliation_accounts",
                return_value=[],
            ) as list_fence,
            patch.object(service, "enqueue_refresh", return_value={"accepted": True}) as enqueue,
        ):
            result = service.enqueue_due_credentials()

        self.assertEqual(1, result["started"])
        get_account.assert_called()
        self.assertEqual([17], list_fence.call_args.kwargs["account_ids"])
        enqueue.assert_called_once_with(
            row["filename"], trigger="codex_token_refresh_scheduled",
        )


    def test_producer_fence_read_failure_is_fail_closed(self):
        row = self._row(account_id=17)
        with (
            patch.object(service._cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True),
            patch.object(service.db, "list_codex_accounts", return_value=[row]),
            patch.object(service.db, "get_account_by_email", return_value={"id": 17}),
            patch.object(service, "_reconcile_abandoned_refresh_markers", return_value=0),
            patch.object(
                service.operation_runtime_store,
                "list_reconciliation_accounts",
                side_effect=RuntimeError("synthetic fence outage"),
            ),
            patch.object(service, "enqueue_refresh", return_value={"accepted": True}) as enqueue,
        ):
            result = service.enqueue_due_credentials()

        self.assertEqual(0, result["started"])
        self.assertEqual(1, result["skipped"])
        enqueue.assert_not_called()


    def test_producer_queries_all_candidate_accounts_in_bounded_batches(self):
        rows = [
            self._row(
                filename=f"codex-candidate-{index}.json",
                email="",
                account_id=str(index),
            )
            for index in range(1, 1002)
        ]
        with (
            patch.object(service._cfg, "CODEX_TOKEN_AUTO_REFRESH_ENABLED", True),
            patch.object(service.db, "list_codex_accounts", return_value=rows),
            patch.object(service, "_reconcile_abandoned_refresh_markers", return_value=0),
            patch.object(
                service.operation_runtime_store,
                "list_reconciliation_accounts",
                return_value=[],
            ) as list_fence,
            patch.object(service, "enqueue_refresh", return_value={"accepted": True}),
        ):
            service.enqueue_due_credentials()

        self.assertEqual(3, list_fence.call_count)
        queried = [
            account_id
            for call in list_fence.call_args_list
            for account_id in call.kwargs["account_ids"]
        ]
        self.assertEqual(list(range(1, 1002)), queried)
        self.assertTrue(all(len(call.kwargs["account_ids"]) <= 500 for call in list_fence.call_args_list))
