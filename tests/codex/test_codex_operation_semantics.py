# -*- coding: utf-8 -*-
import json
import os
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

from core.codex import oauth as codex_oauth
from core.codex import operation_service as codex_operation_service
from core import account_task_store
from core.storage import records as record_store
from core.storage.operations import store as operation_read_store
from core.storage.operations import store as operation
from core.operations import run_log as task_run_log
from core.codex.operation_service import classify_codex_operation_result
from core.operations.runtime import CancellationToken, OperationCancelled
from core.operations.errors import classify_task_error
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture


class CodexCredentialSemanticsTests(unittest.TestCase):
    def test_follow_registration_does_not_enable_registration_only_driver_alias(self):
        from core.codex import oauth

        with (
            patch("config.codex.CODEX_OAUTH_DRIVER", "same_as_registration"),
            patch("config.roxybrowser.REGISTRATION_DRIVER", " CloakBrowser "),
            patch.object(oauth, "BrowserSession", side_effect=AssertionError("不应创建协议会话")),
            patch("core.codex.roxy.oauth.run_roxy_codex_oauth", side_effect=AssertionError("不应执行浏览器授权")),
        ):
            legacy = codex_operation_service._legacy_config_snapshot()
            projected = codex_operation_service._project_config_snapshot({
                "CODEX_OAUTH_DRIVER": "same_as_registration",
                "REGISTRATION_DRIVER": " CloakBrowser ",
            }, 17)
            self.assertEqual("cloakbrowser", legacy["oauth_driver"])
            self.assertEqual("cloakbrowser", projected["oauth_driver"])
            with self.assertRaisesRegex(RuntimeError, "CODEX_OAUTH_DRIVER='cloakbrowser'"):
                oauth.run_codex_oauth("fixture@example.test", proxy="", force=True)

    def test_phone_setting_snapshot_preserves_disabled_choice(self):
        for values in ({"CODEX_PHONE_ENABLED": False}, {"phone_enabled": False}):
            with self.subTest(values=values):
                snapshot = codex_operation_service._project_config_snapshot(values, 17)
                self.assertIs(False, snapshot["phone_enabled"])
        self.assertIs(True, codex_operation_service._project_config_snapshot({}, None)["phone_enabled"])
        with patch("config.codex.CODEX_PHONE_ENABLED", False):
            self.assertIs(False, codex_operation_service._legacy_config_snapshot()["phone_enabled"])

    def test_account_deactivated_result_is_terminal_even_when_wrapped_as_attention(self):
        status, credential_state, error = classify_codex_operation_result(
            {
                "status": "attention_required",
                "message": "账号已废（account_deactivated）",
            },
            confirmed=False,
            callback_submitted=False,
            existing_valid=True,
        )

        self.assertEqual("deactivated", status)
        self.assertEqual("deactivated", credential_state)
        self.assertEqual("账号已废（account_deactivated）", error)

    def test_remote_write_attention_without_deactivation_stays_pending(self):
        status, credential_state, error = classify_codex_operation_result(
            {
                "status": "attention_required",
                "message": "远端凭证待确认",
            },
            confirmed=False,
            callback_submitted=True,
            existing_valid=True,
        )

        self.assertEqual("attention_required", status)
        self.assertEqual("valid", credential_state)
        self.assertEqual("远端凭证待确认", error)

    def test_callback_receipt_is_not_reported_as_saved_credential(self):
        with patch.object(
            codex_oauth, "_save_cpa_local_record",
            return_value=Path("/tmp/codex-user-cpa-callback.json"),
        ):
            result = codex_oauth._remote_callback_result(
                source="cpa",
                email="user@example.com",
                callback_url="http://localhost/callback",
                auth_url="https://auth.example",
                state="state",
                submit_payload={"message": "accepted"},
            )
        self.assertFalse(result["ok"])
        self.assertEqual("attention_required", result["status"])
        self.assertFalse(result["credential_confirmed"])
        self.assertIsNone(result["file_path"])
        self.assertTrue(result["receipt_path"].endswith("-cpa-callback.json"))

    def test_embedded_auth_json_is_confirmed_success(self):
        with patch.object(
            codex_oauth, "_save_cpa_local_record",
            return_value=Path("/tmp/codex-user-free.json"),
        ):
            result = codex_oauth._remote_callback_result(
                source="cpa",
                email="user@example.com",
                callback_url="http://localhost/callback",
                auth_url="https://auth.example",
                state="state",
                submit_payload={"auth_json": {"type": "codex", "access_token": "secret"}},
            )
        self.assertTrue(result["ok"])
        self.assertEqual("success", result["status"])
        self.assertTrue(result["credential_confirmed"])
        self.assertTrue(result["file_path"].endswith("-free.json"))
        self.assertIsNone(result["receipt_path"])

    def test_cpa_reconciliation_confirms_new_remote_credential(self):
        confirmed_path = Path("/tmp/codex-user-free.json")
        with (
            patch.object(
                codex_oauth, "_save_cpa_local_record",
                return_value=Path("/tmp/codex-user-cpa-callback.json"),
            ),
            patch.object(
                codex_oauth, "_confirm_cpa_credential_after_callback",
                return_value=confirmed_path,
            ) as confirm,
        ):
            result = codex_oauth._remote_callback_result(
                source="cpa",
                email="user@example.com",
                callback_url="http://localhost/callback",
                auth_url="https://auth.example",
                state="state",
                submit_payload={"message": "accepted"},
                cpa_baseline={"captured": True, "fingerprint": "old"},
            )
        confirm.assert_called_once()
        self.assertTrue(result["ok"])
        self.assertEqual("success", result["status"])
        self.assertTrue(result["credential_confirmed"])
        self.assertEqual(str(confirmed_path), result["file_path"])
        self.assertIsNone(result["receipt_path"])

    def test_retry_task_rejects_currently_deactivated_account(self):
        task = {
            "id": 41,
            "source_system": "native_operations",
            "account_id": 7,
            "status": "failed",
            "target_status": "failed",
        }
        with (
            patch.object(codex_operation_service.operation_task_store, "get_task", return_value=task),
            patch.object(
                codex_operation_service.db,
                "get_account",
                return_value={"id": 7, "account_status": "deactivated"},
            ),
            patch.object(codex_operation_service.operation_task_store, "active_run_for_account") as active,
            patch.object(codex_operation_service.operation_task_store, "retry_runtime_task") as retry,
        ):
            result = codex_operation_service.retry_task(41)

        self.assertFalse(result["accepted"])
        self.assertTrue(result["deactivated"])
        active.assert_not_called()
        retry.assert_not_called()

    def test_retry_task_overrides_only_new_run_driver_snapshot(self):
        task = {
            "id": 41,
            "task_type": "codex_retry",
            "source_system": "native_operations",
            "account_id": 7,
            "email_snapshot": "user@example.test",
            "status": "attention_required",
        }
        snapshot = {"oauth_driver": "roxy", "auth_source": "local"}
        with (
            patch.object(codex_operation_service.operation_task_store, "get_task", return_value=task),
            patch.object(codex_operation_service.db, "get_account", return_value={"id": 7}),
            patch.object(codex_operation_service.db, "account_is_deactivated", return_value=False),
            patch.object(codex_operation_service.operation_task_store, "active_run_for_account", return_value=None),
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(codex_operation_service, "_config_snapshot", return_value=snapshot) as config,
            patch.object(
                codex_operation_service.operation_task_store,
                "retry_runtime_task",
                return_value={"id": 52, "log_file": None},
            ) as retry,
            patch.object(codex_operation_service.db, "update_account_codex_operation_state"),
            patch.object(codex_operation_service.task_run_log, "append"),
            patch.object(codex_operation_service, "_dispatch") as dispatch,
        ):
            result = codex_operation_service.retry_task(41, driver="roxy")

        self.assertTrue(result["accepted"])
        self.assertEqual(52, result["run_id"])
        config.assert_called_once_with(driver_override="roxy")
        retry.assert_called_once_with(
            41,
            trigger="manual_retry",
            data={"config_snapshot": snapshot},
        )
        dispatch.assert_called_once_with(52)

    def test_retry_task_rejects_unsupported_driver_before_storage_access(self):
        with patch.object(codex_operation_service.operation_task_store, "get_task") as get_task:
            result = codex_operation_service.retry_task(41, driver="api")
        self.assertFalse(result["accepted"])
        get_task.assert_not_called()

    def test_retry_diagnostic_rejects_non_bool_without_storage_access(self):
        for value in ("true", 1, None, {}):
            with self.subTest(value=value), patch.object(codex_operation_service.operation_task_store, "get_task") as get_task:
                result = codex_operation_service.retry_task(41, driver="protocol", diagnostic_after_mfa=value)
                self.assertFalse(result["accepted"])
                get_task.assert_not_called()


class CodexFailureDiagnosticsPersistenceTests(PostgresTestCase):
    def setUp(self):
        self.stack = stack = ExitStack()
        self.addCleanup(self._close_test_resources)
        log_root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(task_run_log, "_LOG_ROOT", log_root))
        stack.enter_context(patch.object(task_run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        stack.enter_context(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        stack.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        stack.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        # TRUNCATE removes the capability marker but retains startup readiness.
        operation.reset_ready()
        operation.init()
        install_native_settlement_fixture(self)

    def tearDown(self):
        self._close_test_resources()

    def _close_test_resources(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        self.stack.close()

    def _execute_oauth_result(self, result, *, snapshot=None, account_state=None, oauth_side_effect=None):
        email = "consent-valid@example.test" if account_state else "consent@example.test"
        account_id = record_store.insert_row(record_store.ACCOUNTS, {
            "email": email,
            "codex_status": "failed",
            "account_status": "active",
            **(account_state or {}),
        })
        store = codex_operation_service.operation_task_store
        task = store.create_runtime_task(
            task_type="codex_retry", account_id=account_id, email=email,
            data={"config_snapshot": snapshot or {"oauth_driver": "protocol"}},
        )
        route = Mock(proxy_url=None, provider="test", mode="direct", region="")
        route.public_dict.return_value = {"network_route": "test-direct"}
        run_id = int(task["run"]["id"])
        with (
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(codex_oauth, "run_codex_oauth", return_value=result, side_effect=oauth_side_effect) as authorize,
        ):
            returned = codex_operation_service._execute_run(run_id)
            self.settlement_fixture.wait_for_run_released(run_id)
        self.authorize_call = authorize.call_args
        detail = store.get_task(int(task["id"]))
        run = store.get_run(run_id)
        return returned, detail, run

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
        self.assertEqual(0, record_store.count_rows(record_store.CODEX_CREDENTIALS))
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

    def _execute_failed_consent(self, diagnostics, *, cause_code="codex_consent_unverifiable", error_category="auth"):
        return self._execute_oauth_result({
            "ok": False,
            "status": "failed",
            "message": "Codex 授权确认页无法继续，需浏览器驱动",
            "cause_code": cause_code,
            "error_category": error_category,
            "auth_diagnostics": diagnostics,
            "raw_response": "synthetic-private-response",
        })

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

    def test_phone_409_details_survive_task_run_and_progress_and_allow_manual_retry(self):
        code = "codex_phone_verification_failed"
        diagnostics = {
            "operation": "phone_send", "failure_kind": "session_conflict", "http_status": 409,
            "server_code": "invalid_state", "server_type": "invalid_request_error",
            "server_message": "The authentication flow is not in a valid state.",
            "attempt": 1, "max_attempts": 5, "number_retry_allowed": False,
            "response_received": True, "oauth_driver": "protocol",
        }
        returned, detail, run = self._execute_oauth_result({
            "ok": False, "status": "failed", "message": "手机验证发送失败（HTTP 409）",
            "cause_code": code, "error_category": "external", "http_status": 409,
            "remote_write_rejected": True,
            "auth_diagnostics": {
                **diagnostics, "response_body": "synthetic-private-response",
                "phone_number": "synthetic-private-phone", "order_id": "synthetic-private-order",
                "access_token": "synthetic-private-access",
            },
        })

        self.assertEqual("failed", returned["status"])
        self.assertEqual("failed", detail["status"])
        self.assertEqual("failed", run["status"])
        for summary in (run["result_summary"], detail["result_summary"], detail["runs"][-1]["result_summary"]):
            self.assertEqual(code, summary["cause_code"])
            self.assertEqual("external", summary["error_category"])
            self.assertEqual(diagnostics, summary["auth_diagnostics"])
            self.assertNotIn("reconcile_required", summary)
            self.assertNotEqual("request_unknown", summary.get("outcome"))
            self.assertNotIn("synthetic-private-", json.dumps(summary))
        projections = [classify_task_error(
            row["error_message"], task_type="codex_retry", task_status=row["status"],
            error_code=row["error_code"], result_summary=row["result_summary"],
        ) for row in (detail, run)]
        progress = operation_read_store.get_run_progress(detail["id"], run["id"])
        for projection in projections:
            self.assertEqual(code, projection["code"])
            self.assertEqual("OA-PHONE-SEND-409", projection["display_code"])
            self.assertEqual("external", projection["source"])
            self.assertEqual("conditional", projection["retryability"])
            self.assertIn("invalid_state", projection["cause_summary"])
            self.assertIn(diagnostics["server_message"], projection["cause_summary"])
            self.assertNotIn("reconcile_required", projection)
        self.assertEqual("ready", progress["diagnostic_state"])
        projection = progress["failure"]["error_info"]
        self.assertEqual("codex_phone_session_conflict", projection["code"])
        self.assertNotIn("retryability", projection)
        primary = progress["diagnostic"]["primary"]
        self.assertEqual("phone_send", primary["location"]["operation"])
        self.assertEqual(409, primary["evidence"]["http_status"])
        self.assertEqual("invalid_state", primary["evidence"]["upstream_code"])
        with (
            patch.object(codex_operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(codex_operation_service, "_dispatch"),
        ):
            retried = codex_operation_service.retry_task(detail["id"])
        self.assertTrue(retried["accepted"])
        self.assertEqual("queued", retried["status"])

    def test_phone_server_failure_preserves_unknown_receipt_and_manual_retry(self):
        code = "codex_phone_verification_failed"
        _, detail, run = self._execute_oauth_result({
            "ok": False, "status": "failed", "message": "手机验证发送失败（HTTP 503）",
            "cause_code": code, "error_category": "external", "http_status": 503,
            "auth_diagnostics": {
                "operation": "phone_send", "failure_kind": "server_error", "http_status": 503,
                "response_received": True, "number_retry_allowed": False,
            },
        })

        self.assertEqual("attention_required", run["status"])
        for summary in (run["result_summary"], detail["result_summary"]):
            self.assertEqual(code, summary["cause_code"])
            self.assertEqual("request_unknown", summary["outcome"])
            self.assertTrue(summary["reconcile_required"])
            self.assertNotEqual("rejected", summary["remote_receipt_state"])
            self.assertNotIn("remote_write_rejected", summary)
        projection = classify_task_error(
            detail["error_message"], task_type="codex_retry", task_status=detail["status"],
            error_code=detail["error_code"], result_summary=detail["result_summary"],
        )
        self.assertEqual("OA-PHONE-SEND-503", projection["display_code"])
        self.assertTrue(projection["reconcile_required"])
        self.assertEqual("manual_only", projection["retryability"])
        with (
            patch.object(codex_operation_service, "_config_snapshot", return_value={"oauth_driver": "protocol"}),
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
            patch.object(codex_operation_service, "_dispatch"),
        ):
            retried = codex_operation_service.retry_task(detail["id"])
        self.assertTrue(retried["accepted"])

    def test_phone_diagnostics_reject_unknown_values_and_private_fields(self):
        _, _, run = self._execute_oauth_result({
            "ok": False, "status": "failed", "message": "手机验证失败",
            "cause_code": "codex_phone_verification_failed", "error_category": "synthetic-private-category",
            "auth_diagnostics": {
                "operation": "synthetic-private-operation", "failure_kind": "synthetic-private-kind",
                "server_code": "synthetic-private-code", "response_body": "synthetic-private-body",
            },
        })

        summary = run["result_summary"]
        self.assertEqual("codex_phone_verification_failed", summary["cause_code"])
        self.assertNotIn("auth_diagnostics", summary)
        self.assertNotIn("error_category", summary)
        self.assertNotIn("synthetic-private-", json.dumps(summary))
        projection = classify_task_error(
            run["error_message"], task_type="codex_retry", task_status=run["status"], result_summary=summary,
        )
        self.assertEqual("OA-PHONE-DETAILS-MISSING", projection["display_code"])
        self.assertEqual("手机验证失败，未保留有效响应详情", projection["cause_summary"])

    def test_consent_diagnostics_reject_unrecognized_values_in_allowlisted_fields(self):
        _, _, run = self._execute_failed_consent({
            "operation": "synthetic-private-operation",
            "failure_kind": "next_step_unverifiable",
            "oauth_driver": "synthetic-private-driver",
            "page_path": "/sign-in-with-chatgpt/codex/consent?state=synthetic-private-state",
        }, error_category="synthetic-private-category")

        summary = run["result_summary"]
        self.assertEqual("codex_consent_unverifiable", summary["cause_code"])
        self.assertNotIn("error_category", summary)
        self.assertEqual({"failure_kind": "next_step_unverifiable"}, summary["auth_diagnostics"])
        self.assertNotIn("synthetic-private-", json.dumps(summary))

    def test_unknown_cause_cannot_persist_arbitrary_diagnostics(self):
        _, _, run = self._execute_failed_consent(
            {"operation": "consent", "response_body": "synthetic-private-body"},
            cause_code="synthetic-private-cause",
        )

        self.assertEqual("attention_required", run["status"])
        self.assertTrue(run["result_summary"]["reconcile_required"])
        self.assertNotIn("cause_code", run["result_summary"])
        self.assertNotIn("error_category", run["result_summary"])
        self.assertNotIn("auth_diagnostics", run["result_summary"])
        self.assertNotIn("synthetic-private-", json.dumps(run.get("diagnostic"), ensure_ascii=False))


class CancellationTokenTests(unittest.TestCase):
    def test_cancellation_is_cooperative_and_scoped_to_run(self):
        requested = {12: False}
        token = CancellationToken(12, "token-12", lambda run_id, _token: requested[run_id], poll_interval=0)
        token.checkpoint()
        requested[12] = True
        with self.assertRaises(OperationCancelled):
            token.checkpoint()


if __name__ == "__main__":
    unittest.main()
