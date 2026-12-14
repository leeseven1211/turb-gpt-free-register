"""CodexFailureDiagnosticsPersistenceTests：settlement 场景，沿用原测试类收集与夹具。"""
import json
from pathlib import Path
from unittest.mock import Mock, patch
from core.codex import oauth as codex_oauth
from core.codex import operation_service as codex_operation_service
from core.operations.errors import classify_task_error
from tests.storage_support import integration_record_reads


class CodexOperationSemanticsSettlementCases:
    def test_same_team_other_member_callback_never_saves_or_uploads(self):
        from types import SimpleNamespace
        from tests.codex.test_codex_task_member_identity import member_credential

        real_authorize = codex_oauth.run_codex_oauth
        callback = "http://localhost:1455/auth/callback?code=synthetic&state=synthetic"

        def authorize(email, **options):
            return real_authorize(email, **{**options, "proxy": ""})

        with (
            patch("core.codex.workspace_target.resolve_workspace_target", return_value={
                "kind": "team", "workspace_id": "shared-team",
            }),
            patch.object(codex_oauth, "BrowserSession"),
            patch.object(codex_oauth, "CodexAuthPageSession", return_value=SimpleNamespace(close=Mock())),
            patch.object(codex_oauth, "_codex_auth_url_source", return_value="sub2"),
            patch.object(codex_oauth, "_request_sub2_authorize_url", return_value={
                "state": "synthetic", "auth_url": "https://auth.example.test", "session_id": "synthetic",
            }),
            patch.object(codex_oauth, "network_preflight"),
            patch.object(codex_oauth, "human_delay"),
            patch.object(codex_oauth, "_bootstrap_authorize"),
            patch.object(codex_oauth, "_submit_email", return_value=("callback", callback, 100.0)),
            patch.object(codex_oauth, "_login_target", return_value=(callback, True)),
            patch.object(codex_oauth, "_extract_code", return_value="synthetic"),
            patch.object(codex_oauth, "_submit_sub2_callback", return_value={
                "auth_json": member_credential("other-member@example.test"),
            }),
            patch("core.codex.sub2api_sync.sync_confirmed_credential", return_value={
                "status": "success", "uploaded": True, "enabled": True,
            }) as sync,
        ):
            returned, detail, run = self._execute_oauth_result(
                None, snapshot={"oauth_driver": "protocol", "auto_upload_sub2api": True},
                oauth_side_effect=authorize,
            )

        self.assertFalse(returned["credential_confirmed"])
        self.assertNotEqual("success", returned["status"])
        self.assertEqual("codex_workspace_mismatch", run["result_summary"]["cause_code"])
        self.assertEqual(0, integration_record_reads.count_codex_credentials())
        account = codex_operation_service.db.get_account(detail["account_id"])
        self.assertNotEqual("valid", account.get("codex_credential_state"))
        sync.assert_not_called()


    def test_session_diagnostic_stops_without_changing_credential_or_syncing(self):
        for existing in (False, True):
            with self.subTest(existing=existing):
                with patch("core.codex.sub2api_sync.sync_confirmed_credential") as sync:
                    returned, detail, run = self._execute_oauth_result({
                        "status": "interrupted", "ok": False,
                        "message": "MFA 会话诊断已完成，按计划停止",
                        "diagnostic_complete": True,
                        "session_diagnostics": {"mfa_verified": True, "dump_attempted": True, "dump_http_status": 200, "raw_private": "synthetic-private-response"},
                    }, snapshot={"oauth_driver": "protocol", "diagnostic_after_mfa": True, "auto_upload_sub2api": True},
                        account_state={"codex_credential_state": "valid", "codex_status": "success"} if existing else {})
                sync.assert_not_called()
                self.assertIsNotNone(self.authorize_call, {
                    key: returned.get(key) for key in ("status", "reason", "blocked_by")
                })
                self.assertTrue(self.authorize_call.kwargs["diagnostic_after_mfa"])
                self.assertEqual("interrupted", returned["status"])
                self.assertEqual("interrupted", run["status"])
                self.assertEqual("read", run["data"]["remote_intent"]["kind"])
                summary = run["result_summary"]
                self.assertFalse(summary["credential_confirmed"])
                self.assertNotIn("reconcile_required", summary)
                self.assertNotIn("synthetic-private-", json.dumps(summary))
                self.assertTrue(summary["session_diagnostics"]["mfa_verified"])
                account = codex_operation_service.db.get_account(detail["account_id"])
                self.assertNotEqual("retrying", account["codex_status"])
                self.assertNotEqual("pending_confirmation", account["codex_credential_state"])
                if existing:
                    self.assertEqual("valid", account["codex_credential_state"])
                    self.assertEqual("success", account["codex_status"])
                with patch.object(codex_operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}), patch.object(
                    codex_operation_service, "_feature_ready", return_value=(True, "")
                ), patch.object(codex_operation_service, "_dispatch"):
                    ordinary = codex_operation_service.retry_task(detail["id"])
                self.assertTrue(ordinary["accepted"])
                next_run = codex_operation_service.operation_task_store.get_run(ordinary["run_id"])
                self.assertEqual("queued", next_run["status"])
                self.assertNotIn("diagnostic_after_mfa", next_run["data"]["config_snapshot"])
                stopped = codex_operation_service.request_cancel(run_id=ordinary["run_id"], expected_status="queued")
                self.assertEqual("cancelled", stopped["state"])


    def test_unknown_login_diagnostic_preserves_credential_asset(self):
        returned, detail, run = self._execute_oauth_result({
            "status": "attention_required", "ok": False, "message": "登录验证结果未知",
            "outcome": "request_unknown", "reconcile_required": True,
        }, snapshot={"oauth_driver": "protocol", "diagnostic_after_mfa": True})
        account = codex_operation_service.db.get_account(detail["account_id"])
        self.assertNotEqual("pending_confirmation", account["codex_credential_state"])
        self.assertFalse(run["result_summary"]["credential_confirmed"])
        self.assertEqual("attention_required", returned["status"])


    def test_disabled_phone_failure_is_classified_terminal_and_can_retry(self):
        code = "codex_phone_verification_disabled"
        message = "Codex OAuth 需要手机号验证，但手机接码已关闭，已退出授权"
        expected = {"operation": "phone_verification", "failure_kind": "phone_verification_disabled"}
        with patch("config.codex.CODEX_PHONE_ENABLED", True):
            returned, detail, run = self._execute_oauth_result({
                "ok": False, "status": "failed", "message": message,
                "error_code": code, "cause_code": code, "error_category": "configuration",
                "remote_write_rejected": True,
                "auth_diagnostics": {**expected, "response_body": "synthetic-private-body"},
            }, snapshot={"oauth_driver": "protocol", "phone_enabled": False})

        self.assertIs(False, self.authorize_call.kwargs["phone_enabled"])
        self.assertEqual("failed", returned["status"])
        self.assertEqual("failed", run["status"])
        self.assertEqual("failed", detail["status"])
        for summary in (run["result_summary"], detail["result_summary"]):
            self.assertEqual(code, summary["cause_code"])
            self.assertEqual("configuration", summary["error_category"])
            self.assertEqual(expected, summary["auth_diagnostics"])
            self.assertNotIn("reconcile_required", summary)
            self.assertNotEqual("request_unknown", summary.get("outcome"))
            self.assertNotIn("synthetic-private-", json.dumps(summary))
        projection = classify_task_error(
            detail["error_message"], task_type=detail["task_type"],
            task_status=detail["status"], error_code=detail["error_code"],
            result_summary=detail["result_summary"],
        )
        self.assertEqual(code, projection["code"])
        self.assertEqual("CFG-CODEX-PHONE-001", projection["display_code"])
        self.assertEqual("configuration", projection["source"])
        self.assertEqual("conditional", projection["retryability"])
        self.assertEqual("fix_configuration", projection["next_action"])
        self.assertNotIn("reconcile_required", projection)
        with (
            patch.object(codex_operation_service, "_config_snapshot", return_value={
                "oauth_driver": "protocol", "phone_enabled": True,
            }),
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(codex_operation_service, "_dispatch"),
        ):
            retried = codex_operation_service.retry_task(detail["id"])
        self.assertTrue(retried["accepted"])
        self.assertEqual("queued", retried["status"])
        self.assertNotEqual(run["id"], retried["run_id"])
        new_run = codex_operation_service.operation_task_store.get_run(retried["run_id"])
        self.assertIs(True, new_run["data"]["config_snapshot"]["phone_enabled"])


    def test_consent_cause_survives_run_and_task_projection_without_secret_fields(self):
        expected = {
            "operation": "consent",
            "failure_kind": "next_step_unverifiable",
            "oauth_driver": "protocol",
            "page_path": "/sign-in-with-chatgpt/codex/consent",
        }
        returned, detail, run = self._execute_failed_consent({
            **expected,
            "access_token": "synthetic-private-access",
            "cookie": "synthetic-private-cookie",
            "response_body": "synthetic-private-body",
            "opaque_value": "synthetic-private-opaque",
        })

        self.assertEqual("attention_required", returned["status"])
        self.assertEqual("attention_required", run["status"])
        for summary in (run["result_summary"], detail["result_summary"], detail["runs"][-1]["result_summary"]):
            self.assertEqual("request_unknown", summary["outcome"])
            self.assertTrue(summary["reconcile_required"])
            self.assertEqual("codex_consent_unverifiable", summary["cause_code"])
            self.assertEqual("auth", summary["error_category"])
            self.assertEqual(expected, summary["auth_diagnostics"])
            self.assertNotIn("raw_response", summary)
        projection = classify_task_error(
            detail["error_message"], task_type=detail["task_type"],
            task_status=detail["status"], error_code=detail["error_code"],
            result_summary=detail["result_summary"],
        )
        self.assertEqual("OA-CODEX-CONSENT-001", projection["display_code"])
        self.assertEqual("manual_reconcile", projection["next_action"])
        self.assertEqual("OA-CODEX-CONSENT-001", projection["cause_display_code"])
        self.assertEqual("Codex 授权确认页无法继续，需浏览器驱动", projection["cause_summary"])
        audit = json.dumps({"summary": run["result_summary"], "events": detail["events"]}, ensure_ascii=False)
        audit += Path(run["log_file"]).read_text(encoding="utf-8")
        self.assertNotIn("synthetic-private-", audit)
