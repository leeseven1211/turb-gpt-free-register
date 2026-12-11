"""Sub2API 上传结算、代际变化及巡检失败的诊断。"""

from contextlib import nullcontext
from unittest import TestCase
from unittest.mock import Mock, patch

from core.integrations.sub2api import jobs, manual_upload, monitor as sub2_monitor
from core.operations.diagnostics import validate_observation


class Sub2ApiTaskDiagnosticsTest(TestCase):
    def test_manual_upload_receipt_failures_preserve_exact_metadata_outcome(self):
        for receipt_index in (0, 1):
            with self.subTest(receipt_index=receipt_index):
                context = Mock(account_id=1, run={"data": {"backend_identity": "fixture"}}, email="fixture@example.test")
                context.lease.return_value = nullcontext()
                outcomes = [None] * receipt_index + [RuntimeError("测试回执写入故障")]
                context.remote_request_receipt.side_effect = outcomes
                with (
                    patch.object(manual_upload, "_bound_reference", return_value={"content": {}, "filename": "fixture.json"}),
                    patch.object(manual_upload.client, "configured_backend_identity", return_value="fixture"),
                    patch.object(manual_upload.sub2api_store, "init"),
                    patch.object(manual_upload.client, "upload_configured_codex_oauth_credential",
                                 return_value={"uploaded": True, "status_code": 200}) as upload,
                    patch.object(manual_upload, "_commit_upload", return_value="fixture.json") as commit,
                ):
                    result = manual_upload._handle(context)
                upload.assert_called_once()
                self.assertEqual(receipt_index, commit.call_count)
                self.assertEqual(receipt_index + 1, context.remote_request_receipt.call_count)
                self.assertEqual("request_unknown", result.status)
                self.assertEqual("sub2api_manual_local_writeback_failed", result.summary["error_code"])
                diagnostic = validate_observation(result.diagnostic)
                self.assertEqual("sub2api_manual_receipt_writeback_failed", diagnostic["primary"]["reason_code"])
                actions = {item["operation"]: item for item in diagnostic["actions"]}
                self.assertEqual("confirmed_success", actions["sub2api_manual_upload"]["business_result"])
                if receipt_index:
                    self.assertEqual("saved", actions["sub2api_metadata_writeback"]["local_result"])
                    self.assertEqual("confirmed_success", actions["sub2api_metadata_readback"]["business_result"])
                    self.assertEqual("save_failed", actions["sub2api_confirmation_receipt"]["local_result"])
                else:
                    self.assertNotIn("sub2api_metadata_writeback", actions)
                    self.assertEqual("save_failed", actions["sub2api_response_receipt"]["local_result"])

    def test_manual_upload_keeps_remote_success_when_local_writeback_fails(self):
        context = Mock(account_id=1, run={"data": {"backend_identity": "fixture"}}, email="fixture@example.test")
        context.lease.return_value = nullcontext()
        with (
            patch.object(manual_upload, "_bound_reference", return_value={"content": {}, "filename": "fixture.json"}),
            patch.object(manual_upload.client, "configured_backend_identity", return_value="fixture"),
            patch.object(manual_upload.sub2api_store, "init"),
            patch.object(manual_upload.client, "upload_configured_codex_oauth_credential",
                         return_value={"uploaded": True, "status_code": 200}) as upload,
            patch.object(manual_upload, "_commit_upload", side_effect=RuntimeError("测试本地写回问题")),
        ):
            result = manual_upload._handle(context)
        upload.assert_called_once()
        self.assertEqual("request_unknown", result.status)
        self.assertTrue(result.summary["uploaded"])
        self.assertNotIn("diagnostic", result.summary)
        diagnostic = validate_observation(result.diagnostic)
        self.assertEqual("sub2api_manual_local_writeback_failed", diagnostic["primary"]["reason_code"])
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["sub2api_manual_upload"]["business_result"])
        self.assertEqual("save_failed", actions["sub2api_metadata_writeback"]["local_result"])

    def test_sub2api_scan_preserves_specific_group_failure(self):
        context = Mock(run={"data": {}})
        with patch.object(sub2_monitor.client, "configured_monitor_group_ids", side_effect=
                          sub2_monitor.client.Sub2ApiSyncError("configuration", "sub2api_config_invalid", "测试配置")):
            result = sub2_monitor._handle_scan(context)
        self.assertEqual("failed", result.status)
        self.assertEqual({"remote_scan_failed": 1}, result.summary["reasons"])
        diagnostic = validate_observation(result.diagnostic)
        self.assertEqual("sub2api_config_invalid", diagnostic["primary"]["reason_code"])

    def test_sub2api_scan_counts_specific_remote_failure_once(self):
        context = Mock(run={"data": {"force": True}})
        failure = sub2_monitor.client.Sub2ApiSyncError("list_accounts", "sub2api_http_error", "测试扫描失败")
        failure.diagnostic_http_status = 503
        with (
            patch.object(sub2_monitor.client, "configured_monitor_group_ids", return_value=[3]),
            patch.object(sub2_monitor.client, "configured_backend_identity", return_value="fixture"),
            patch.object(sub2_monitor.client, "list_configured_error_accounts", side_effect=failure) as fetch,
            patch.object(sub2_monitor.collection_store, "initialize"),
            patch.object(sub2_monitor.jobs, "register_handler"),
            patch.object(sub2_monitor.collection_store, "enqueue_due_many"),
            patch.object(sub2_monitor.task_gateway, "notify_dispatch"),
            patch.object(sub2_monitor.repair_store, "list_repairs", return_value=[]),
            patch.object(sub2_monitor.collection_store, "accounts", return_value=[]),
            patch.object(sub2_monitor.collection_store, "repair_locks", return_value=nullcontext(set())),
            patch.object(sub2_monitor.collection_store, "snapshot", return_value={}),
            patch.object(sub2_monitor.monitor_collections, "Scan", return_value=Mock()),
        ):
            result = sub2_monitor._handle_scan(context)
        fetch.assert_called_once_with(group_ids=[3], expected_backend="fixture")
        self.assertEqual("failed", result.status)
        self.assertEqual({"remote_scan_failed": 1, "sub2api_http_error": 1}, result.summary["reasons"])
        self.assertEqual(("sub2api_http_error", "list_accounts"),
                         (result.summary["error_code"], result.summary["stage"]))
        diagnostic = validate_observation(result.diagnostic)
        self.assertEqual("sub2api_http_error", diagnostic["primary"]["reason_code"])
        self.assertEqual("list_accounts", diagnostic["primary"]["location"]["stage"])
        counts = {group["reason_code"]: group["count"] for group in diagnostic["aggregate"]["reason_groups"]}
        self.assertEqual(1, counts["sub2api_http_error"])
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("received", actions["sub2api_scan"]["response"])
        self.assertEqual("unconfirmed", actions["sub2api_scan"]["business_result"])

    def test_sub2api_scan_uses_actual_terminal_repair_run_instead_of_retained_job_error(self):
        context = Mock(run={"data": {}})
        for run_status in ("queued", "failed"):
            with self.subTest(run_status=run_status):
                job = {"status": "pending", "error_code": "sub2api_timeout", "task_id": 61, "run_id": 62}
                actual_run = {"status": run_status, "id": 62, "task_id": 61, "account_id": 6,
                              "result_summary": {"error_code": "sub2api_auth_rejected"}}
                scan = Mock(runs={62: actual_run}, queue_sync=Mock(return_value={"accepted": True, "items": [job]}))

                def run_once(**kwargs):
                    summary = {"sync_queued": 0, "reasons": {}}
                    token = sub2_monitor._SCAN.set(scan)
                    try:
                        sub2_monitor._queue_sync("fixture", 6, {"stage": "sync_wait"}, "fixture.json", "old", summary)
                    finally:
                        sub2_monitor._SCAN.reset(token)
                    return summary

                with (
                    patch.object(sub2_monitor, "_save", return_value={"remote_account_ids": [63]}),
                    patch.object(sub2_monitor, "_run_once", side_effect=run_once),
                ):
                    result = sub2_monitor._handle_scan(context)
                self.assertEqual("success", result.status)
                related = validate_observation(result.diagnostic)["related_causes"]
                if run_status == "queued":
                    self.assertEqual([], related)
                else:
                    child, = related
                    self.assertEqual(("62", "sub2api_auth_rejected"), (child["run_id"], child["reason_code"]))

    def test_sub2api_retry_keeps_remote_confirmation_when_generation_writeback_loses(self):
        context = Mock(run={"data": {"sync_job_id": 12, "generation": "fixture-generation"}}, run_id=13)
        context.lease.return_value = nullcontext()
        context.is_cancel_requested.return_value = False
        row = {"id": 12, "generation": "fixture-generation", "filename": "fixture.json",
               "remote_account_id": 14, "backend": "fixture",
               "email": "fixture@example.test", "credential_id": 15, "attempt_count": 1}
        credential = {"id": 15, "filename": "fixture.json", "content": {}}
        with (
            patch.object(jobs.store, "begin", return_value=row),
            patch.object(jobs, "_checked_reference", return_value=credential),
            patch.object(jobs, "credential_generation", return_value="fixture-generation"),
            patch.object(jobs.client, "configured_backend_identity", return_value="fixture"),
            patch.object(jobs.client, "update_and_enable_configured_account",
                         return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 14}) as upload,
            patch.object(jobs.store, "finish", return_value=False),
        ):
            result = jobs._handle(context)
        upload.assert_called_once()
        self.assertEqual("success", result.status)
        self.assertFalse(result.summary["synced"])
        diagnostic = validate_observation(result.diagnostic)
        self.assertIsNone(diagnostic["primary"])
        self.assertEqual("sub2api_local_confirmation_conflict", diagnostic["issues"][0]["reason_code"])
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["sub2api_upload"]["business_result"])
        self.assertEqual("confirmed_success", actions["sub2api_enable"]["business_result"])
        self.assertEqual("save_failed", actions["sub2api_metadata_writeback"]["local_result"])

    def test_sub2api_superseded_checkpoint_preserves_confirmed_upload(self):
        context = Mock(run={"data": {"sync_job_id": 12, "generation": "fixture-generation"}}, run_id=13)
        context.lease.return_value = nullcontext()
        context.is_cancel_requested.return_value = False
        row = {"id": 12, "generation": "fixture-generation", "filename": "fixture.json",
               "remote_account_id": 14, "backend": "fixture",
               "email": "fixture@example.test", "credential_id": 15, "attempt_count": 1}
        credential = {"id": 15, "filename": "fixture.json", "content": {}}

        def after_upload(auth, account_id, *, checkpoint, expected_backend):
            jobs.client._checkpoint(checkpoint, config=Mock(backend_identity=expected_backend),
                                    stage="reset_error", account_id=account_id, uploaded=True)

        with (
            patch.object(jobs.store, "begin", return_value=row),
            patch.object(jobs, "_checked_reference", return_value=credential),
            patch.object(jobs, "credential_generation", side_effect=["fixture-generation", "new-generation"]),
            patch.object(jobs.client, "configured_backend_identity", return_value="fixture"),
            patch.object(jobs.client, "update_and_enable_configured_account", side_effect=after_upload),
            patch.object(jobs.store, "requeue_generation") as requeue,
            patch.object(jobs, "_queue") as queue,
            patch.object(jobs.store, "finish") as finish,
        ):
            result = jobs._handle(context)
        self.assertEqual("success", result.status)
        self.assertEqual({"superseded": True}, result.summary)
        requeue.assert_called_once_with(row, credential)
        queue.assert_not_called()
        finish.assert_not_called()
        diagnostic = validate_observation(result.diagnostic)
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["sub2api_upload"]["business_result"])
        self.assertNotEqual("confirmed_success", actions.get("sub2api_enable", {}).get("business_result"))
        self.assertEqual("sub2api_credential_generation_changed", diagnostic["issues"][0]["reason_code"])

    def test_sub2api_post_sync_redirect_preserves_confirmed_remote_actions(self):
        from core.integrations.sub2api import automatic_sync

        context = Mock(run={"data": {"sync_job_id": 12, "generation": "fixture-generation"}}, run_id=13)
        context.lease.return_value = nullcontext()
        context.is_cancel_requested.return_value = False
        row = {"id": 12, "generation": "fixture-generation", "filename": "fixture.json",
               "credential_id": 15, "remote_account_id": None, "backend": "fixture", "trigger": "automatic"}
        redirected = {"status": "pending", "pending": True, "queued": True, "message": "测试同步已排队"}
        with (
            patch.object(jobs.store, "begin", return_value=row),
            patch.object(jobs, "_checked_reference", return_value={"filename": "fixture.json", "content": {}}),
            patch.object(jobs, "credential_generation", return_value="fixture-generation"),
            patch.object(jobs.client, "configured_backend_identity", return_value="fixture"),
            patch.object(jobs.client, "upload_and_enable_configured_codex_oauth_credential",
                         return_value={"uploaded": True, "enabled": True, "sub2api_account_id": 14}),
            patch.object(automatic_sync, "checkpoint", side_effect=[None, automatic_sync.AutomaticSyncRedirected(redirected)]),
            patch.object(jobs.store, "finish") as finish,
        ):
            result = jobs._handle(context)
        self.assertEqual("success", result.status)
        self.assertEqual(redirected, result.summary)
        self.assertEqual("superseded", finish.call_args.kwargs["status"])
        self.assertEqual("redirected", finish.call_args.kwargs["stage"])
        diagnostic = validate_observation(result.diagnostic)
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["sub2api_upload"]["business_result"])
        self.assertEqual("confirmed_success", actions["sub2api_enable"]["business_result"])
        self.assertEqual("confirmed_success", actions["sub2api_sync_queue"]["business_result"])
