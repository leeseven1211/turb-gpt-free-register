"""Codex 和同步任务的独立动作及兼容结算。"""

from contextlib import nullcontext
from unittest import TestCase
from unittest.mock import Mock, patch

from core.codex import token_refresh_service as refresh
from core.integrations.c2a import monitor as c2a_monitor
from core.integrations.sub2api import jobs, manual_upload, monitor as sub2_monitor
from core.operations.diagnostics import normalize_diagnostic, validate_observation
from core.operations.diagnostics.adapters import codex as adapter
from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic


class CodexTaskDiagnosticsTest(TestCase):
    def test_historical_nested_request_identity_is_preserved_and_conflicts_are_rejected(self):
        base = {"task_type": "codex_retry", "status": "attention_required", "id": 52,
                "task_id": 51, "execution_id": "current"}
        phone = {"operation": "phone_send", "failure_kind": "session_conflict", "http_status": 409,
                 "response_received": True, "request_id": "phone-request", "run_id": 52, "execution_id": "current"}
        upload = {"stage": "upload", "status": "failed", "error_code": "sub2api_auth_rejected",
                  "request_id": "upload-request", "run_id": 52, "execution_id": "current"}
        for task_status, nested_key, nested, code in (
            ("attention_required", "auth_diagnostics", phone, "codex_phone_session_conflict"),
            ("success", "sub2api_sync", upload, "sub2api_auth_rejected"),
        ):
            for conflict in ({}, {"execution_id": "old"}, {"scope": {"run_id": 53}},
                             {"relation": "recovered"}, {"scope": {"relation": "child"}},
                             {"scope": {"request_id": "other-request"}}):
                with self.subTest(nested=nested_key, conflict=conflict):
                    row = {**base, "status": task_status, "result_summary": {
                        nested_key: {**nested, **conflict},
                        **({"cause_code": "codex_phone_verification_failed"} if nested_key == "auth_diagnostics" else {}),
                    }}
                    result = normalize_diagnostic(
                        context={**row, "run_id": row["id"]},
                        observation=adapt_historical_diagnostic(row), evidence=(), legacy=row,
                    )
                    problems = (result["primary"], *result["issues"])
                    matching = [item for item in problems if item and item["reason_code"] == code]
                    matching_actions = [item for item in result["actions"]
                                        if item["operation"] in {"phone_send", "sub2api_upload"}]
                    if conflict:
                        self.assertEqual([], matching)
                        self.assertEqual([], matching_actions)
                    else:
                        issue, = matching
                        action, = matching_actions
                        for evidence in (issue["location"]["evidence_ref"], action["evidence_ref"]):
                            self.assertEqual("request", evidence["kind"])
                            self.assertEqual(nested["request_id"], evidence["request_id"])
                            self.assertEqual(("52", "current"), (evidence["run_id"], evidence["execution_id"]))

    def test_refresh_response_and_submission_remain_independent_three_state_observations(self):
        for submitted in (True, False, None):
            for received in (True, False, None):
                with self.subTest(submitted=submitted, received=received):
                    summary = {}
                    if submitted is not None:
                        summary["action_dispatched"] = submitted
                    if received is not None:
                        summary["remote_response_received"] = received
                    row = {"task_type": "codex_token_refresh", "status": "attention_required", "id": 52,
                           "result_summary": summary}
                    result = adapter.historical_observation(row, ())
                    if submitted is None and received is None:
                        self.assertIsNone(result)
                        continue
                    action, = validate_observation(result)["actions"]
                    self.assertEqual({True: "submitted", False: "not_submitted", None: "unobserved"}[submitted],
                                     action["submission"])
                    self.assertEqual({True: "received", False: "not_received", None: "unobserved"}[received],
                                     action["response"])

    def test_scan_reads_normalized_child_reason_only_with_validated_revision(self):
        run = {
            "id": 62, "task_id": 61, "account_id": 6, "status": "failed", "execution_id": "child-owner",
            "result_summary": {"cause_code": "sub2api_auth_rejected"}, "diagnostic_revision": 7,
            "diagnostic": {
                "scope": {"run_id": "62", "task_id": "61", "execution_id": "child-owner"},
                "basis": {"terminal_status": "failed"}, "primary": {"reason_code": "internal.storage"},
            },
        }
        for state in (None, "stale", "ready"):
            with self.subTest(state=state):
                observation = adapter.ScanObservation("sub2api")
                observation.child_run({**run, "diagnostic_state": state}, "repair_failed", run_id=62, task_id=61, account_id=6)
                child, = validate_observation(observation.finish({}))["related_causes"]
                self.assertEqual("internal.storage" if state == "ready" else "sub2api_auth_rejected", child["reason_code"])
                self.assertEqual(7 if state == "ready" else None, child.get("diagnostic_revision"))

    def test_c2a_http_503_is_remote_service_evidence(self):
        from core.integrations.c2a import client

        remote_error = client._http_error("create_account", 503)
        self.assertEqual("c2a_server_error", remote_error.code)
        self.assertEqual("remote_service", adapter.get_reason(remote_error.code).category)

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

    def test_historical_oauth_preserves_confirmed_credential_and_unknown_saved_sync_code(self):
        record = {
            "task_type": "codex_retry", "status": "success", "id": 52, "execution_id": "fixture-execution",
            "result_summary": {"credential_confirmed": True, "callback_submitted": True,
                               "sub2api_sync": {"status": "failed", "stage": "upload",
                                               "error_code": "legacy_new_sync_code"}},
        }
        diagnostic = validate_observation(adapter.historical_observation(record, ()))
        self.assertIsNone(diagnostic["primary"])
        issue, = diagnostic["issues"]
        self.assertEqual(("legacy_new_sync_code", "missing"), (issue["reason_code"], issue["resolution"]))
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["codex_credential_confirm"]["business_result"])
        self.assertEqual("unconfirmed", actions["sub2api_upload"]["business_result"])
        self.assertIsNone(adapter.historical_observation({**record, "result_summary": {"error_code": "request_unknown"}}, ()))

    def test_historical_scan_does_not_associate_foreign_run_or_newly_queued_child(self):
        record = {"task_type": "c2a_scan", "status": "success", "id": 52, "task_id": 51,
                  "execution_id": "fixture-execution",
                  "result_summary": {"child_tasks": [{"task_id": 65, "run_id": 66, "status": "queued"}]}}
        events = [
            {"run_id": 53, "detail": {"relation": "child", "child_task_id": 55, "child_run_id": 56,
                                     "error_code": "c2a_timeout"}},
            {"run_id": 52, "execution_id": "fixture-execution",
             "detail": {"relation": "child", "child_task_id": 57, "child_run_id": 58,
                        "error_code": "c2a_auth_rejected"}},
        ]
        diagnostic = validate_observation(adapter.historical_observation(record, events))
        child, = diagnostic["related_causes"]
        self.assertEqual(("57", "58", "c2a_auth_rejected"),
                         (child["task_id"], child["run_id"], child["reason_code"]))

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

    def test_synchronous_refresh_preserves_credential_success_and_upload_problem(self):
        with (
            patch.object(refresh, "_load_credential", return_value=({
                "email": "fixture@example.test", "refresh_token": "fixture-old"}, "fixture.json", "fixture-old")),
            patch.object(refresh, "_request_refresh", return_value={"access_token": "fixture-new"}) as post,
            patch.object(refresh, "_persist_refreshed_credential"),
            patch.object(refresh, "_sync_sub2_if_needed", return_value={
                "status": "failed", "stage": "enable", "error_code": "sub2api_operation_rejected",
                "error": "测试启用失败", "uploaded": True,
            }),
        ):
            result = refresh.refresh_credential("fixture.json")
        post.assert_called_once()
        self.assertEqual("success", result["status"])
        diagnostic = validate_observation(result["diagnostic"])
        self.assertIsNone(diagnostic["primary"])
        self.assertEqual("sub2api_sync", diagnostic["issues"][0]["location"]["stage"])
        self.assertEqual("sub2api_operation_rejected", diagnostic["issues"][0]["reason_code"])
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["codex_credential_save"]["business_result"])
        self.assertEqual("confirmed_success", actions["codex_credential_readback"]["business_result"])
        self.assertEqual("confirmed_success", actions["sub2api_upload"]["business_result"])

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

    def test_sync_refresh_readback_failure_keeps_successful_grant_and_write(self):
        with (
            patch.object(refresh, "_load_credential", return_value=({
                "email": "fixture@example.test", "refresh_token": "fixture-old"}, "fixture.json", "fixture-old")),
            patch.object(refresh, "_request_refresh", return_value={"access_token": "fixture-new"}) as post,
            patch.object(refresh.db, "write_codex_credential") as write,
            patch.object(refresh.db, "read_codex_credential", return_value=('{}', "fixture.json")),
            patch.object(refresh, "_mark_unknown"),
        ):
            with self.assertRaises(refresh.TokenRefreshRequestUnknownError) as failed:
                refresh.refresh_credential("fixture.json")
        post.assert_called_once()
        write.assert_called_once()
        diagnostic = validate_observation(failed.exception.diagnostic)
        self.assertEqual("codex_refresh_credential_readback_failed", diagnostic["primary"]["reason_code"])
        actions = {item["operation"]: item for item in diagnostic["actions"]}
        self.assertEqual("confirmed_success", actions["codex_token_refresh"]["business_result"])
        self.assertEqual("saved", actions["codex_credential_save"]["local_result"])
        self.assertEqual("unconfirmed", actions["codex_credential_readback"]["business_result"])

    def test_sub2api_retry_keeps_remote_confirmation_when_generation_writeback_loses(self):
        context = Mock(run={"data": {"sync_job_id": 12, "generation": "fixture-generation"}}, run_id=13)
        context.lease.return_value = nullcontext()
        context.is_cancel_requested.return_value = False
        row = {"id": 12, "generation": "fixture-generation", "filename": "fixture.json",
               "remote_account_id": 14, "backend": "fixture"}
        with (
            patch.object(jobs.store, "begin", return_value=row),
            patch.object(jobs, "_checked_reference", return_value={"filename": "fixture.json", "content": {}}),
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
               "remote_account_id": 14, "backend": "fixture"}

        def after_upload(auth, account_id, *, checkpoint, expected_backend):
            jobs.client._checkpoint(checkpoint, config=Mock(backend_identity=expected_backend),
                                    stage="reset_error", account_id=account_id, uploaded=True)

        with (
            patch.object(jobs.store, "begin", return_value=row),
            patch.object(jobs, "_checked_reference", return_value={"filename": "fixture.json", "content": {}}),
            patch.object(jobs, "credential_generation", side_effect=["fixture-generation", "new-generation"]),
            patch.object(jobs.client, "configured_backend_identity", return_value="fixture"),
            patch.object(jobs.client, "update_and_enable_configured_account", side_effect=after_upload),
            patch.object(jobs, "_queue") as queue,
            patch.object(jobs.store, "finish") as finish,
        ):
            result = jobs._handle(context)
        self.assertEqual("success", result.status)
        self.assertEqual({"superseded": True}, result.summary)
        queue.assert_called_once_with("fixture.json", remote_account_ids=[14],
                                      trigger="generation_changed", backend="fixture")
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

    def test_c2a_scan_preserves_associated_failed_refresh_run(self):
        context = Mock(run={"data": {"backend_identity": "fixture"}})
        refresh_target = {"task_id": 41, "run_id": 42, "outcome": "failed", "reason_code": "token_refresh_failed"}

        def scan(*args, **kwargs):
            from collections import Counter

            summary = {"ok": True, "reasons": Counter(), "diagnostics": [], "accounts": 1}
            row = {"stage": "refresh_wait", "round_id": 13, "refresh_failure_count": 0}
            c2a_monitor._after_refresh(row, refresh_target, None, set(), summary, 1000)
            return summary

        with (
            patch.object(c2a_monitor.client, "configured_backend_identity", return_value="fixture"),
            patch.object(c2a_monitor, "_scan", side_effect=scan),
        ):
            result = c2a_monitor._handle_scan(context)
        self.assertEqual("success", result.status)
        diagnostic = normalize_diagnostic(
            context={"task_type": "c2a_scan", "task_id": 51, "run_id": 52, "status": "success"},
            observation=result.diagnostic, evidence=(), legacy={},
        )
        self.assertIsNone(diagnostic["primary"])
        child, = diagnostic["related_causes"]
        self.assertEqual(("41", "42", "token_refresh_failed"),
                         (child["task_id"], child["run_id"], child["reason_code"]))
