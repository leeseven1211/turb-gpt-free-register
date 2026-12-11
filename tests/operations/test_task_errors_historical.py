# -*- coding: utf-8 -*-
import unittest

from core.operations.errors import classify_task_error


class HistoricalFailureClassificationTests(unittest.TestCase):
    def test_existing_account_without_session_keeps_specific_cause_and_unknown_outcome(self):
        info = classify_task_error(
            "request_unknown: 既存账号完整登录态尚未确认",
            task_type="registration_resume", error_code="request_unknown",
            result_summary={"outcome": "request_unknown", "cause_code": "account_create_user_already_exists"},
        )
        self.assertEqual("account_create_user_already_exists", info["error_code"])
        self.assertEqual("OA-REG-EXISTS-001", info["display_code"])
        self.assertEqual("远端提示账号已存在，本次未取得完整登录会话", info["summary"])
        self.assertTrue(info["reconcile_required"])

    def test_existing_account_cause_survives_registration_fact_allowlist(self):
        from core.registration.service import _registration_request_unknown_facts

        facts = _registration_request_unknown_facts({
            "cause_code": "account_create_user_already_exists", "register_response_confirmed": True,
            "response_body": "必须丢弃的私有正文",
        })
        self.assertEqual({"outcome": "request_unknown", "cause_code": "account_create_user_already_exists",
                          "register_response_confirmed": True}, facts)

    def test_structured_cause_is_primary_error_even_when_remote_receipt_is_missing(self):
        info = classify_task_error(
            "远端结果待确认：查活失败",
            task_type="token_refresh",
            error_code="request_unknown",
            result_summary={
                "outcome": "request_unknown",
                "cause_code": "email_otp_failed",
                "auth_diagnostics": {"operation": "email_otp", "failure_kind": "no_mail"},
            },
        )
        self.assertEqual("email_otp_failed", info["code"])
        self.assertEqual("email_otp_failed", info["error_code"])
        self.assertEqual("MAIL-OTP-002", info["display_code"])
        self.assertEqual("未收到新的验证码邮件", info["summary"])
        self.assertEqual(info["display_code"], info["cause_display_code"])
        self.assertEqual(info["summary"], info["cause_summary"])
        self.assertTrue(info["reconcile_required"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_remote_outcome_does_not_replace_known_raw_registration_rejection(self):
        info = classify_task_error(
            "request_unknown: registration_failed: HTTP Error 400: 远端结果待确认",
            task_type="registration",
            error_code="request_unknown",
            result_summary={"outcome": "request_unknown"},
        )
        self.assertEqual("external.openai.registration_rejected", info["code"])
        self.assertEqual(info["code"], info["error_code"])
        self.assertEqual("OA-REG-400", info["display_code"])
        self.assertEqual("注册请求被拒绝（HTTP 400）", info["summary"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_different_diagnostic_sources_do_not_mix_operations_and_transport_details(self):
        info = classify_task_error(
            "远端结果待确认", result_summary={
                "outcome": "request_unknown", "cause_code": "protocol_network_error",
                "auth_diagnostics": {"operation": "mfa_verify", "failure_kind": "transport_error"},
                "cause_diagnostics": {"operation": "password_sentinel", "curl_error_code": 35},
            },
        )
        self.assertEqual("mfa_verify_transport_error", info["code"])
        self.assertEqual("MFA 验证网络请求失败", info["summary"])

    def test_coarse_driver_causes_do_not_hide_specific_raw_failure(self):
        for cause_code, raw, code, display_code in (
            ("refresh_driver_exception", "DuplicateProxyError: 代理分配重复", "external.proxy", "PROXY-001"),
            ("protocol_v2_unknown_error", "ConnectionResetError: connection reset", "external.network", "NET-001"),
            ("post_register_failure", "UndefinedColumn: 数据库列不存在", "internal.storage", "SYS-DB-001"),
        ):
            with self.subTest(cause_code=cause_code):
                info = classify_task_error(raw, result_summary={"outcome": "request_unknown", "cause_code": cause_code})
                self.assertEqual(code, info["code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual("manual_reconcile", info["next_action"])

    def test_unknown_historical_receipt_uses_known_task_or_stage_without_inventing_cause(self):
        stage = classify_task_error(
            "远端结果待确认", stage="login_password", task_type="token_refresh", error_code="request_unknown",
        )
        self.assertEqual("login_password_receipt_missing", stage["code"])
        self.assertEqual("AUTH-PWD-RECEIPT", stage["display_code"])
        self.assertEqual("密码验证阶段未保留回执或失败细项", stage["summary"])
        task = classify_task_error(
            "远端结果待确认", task_type="email_change", error_code="request_unknown",
        )
        self.assertEqual("email_change_receipt_missing", task["code"])
        self.assertEqual("邮箱换绑任务未保留回执或失败细项", task["summary"])

    def test_unknown_untrusted_cause_never_becomes_display_text(self):
        info = classify_task_error(
            "远端结果待确认", task_type="registration", result_summary={
                "outcome": "request_unknown", "cause_code": "secret@example.test",
                "auth_diagnostics": {"operation": "password_sentinel", "exception_type": "secret@example.test"},
            },
        )
        self.assertEqual("login_password_receipt_missing", info["code"])
        self.assertNotIn("secret@example.test", str(info))

    def test_generic_receipt_message_does_not_invent_a_failure_from_stage_name(self):
        for stage, code, message in (
            ("codex", "codex_receipt_missing", "Codex 授权阶段未保留回执或失败细项"),
            ("twofa", "twofa_receipt_missing", "Authenticator 2FA阶段未保留回执或失败细项"),
        ):
            with self.subTest(stage=stage):
                info = classify_task_error("远端结果待确认", stage=stage, error_code="request_unknown")
                self.assertEqual(code, info["code"])
                self.assertEqual(message, info["summary"])

    def test_historical_safe_cause_code_is_primary_without_structured_summary(self):
        info = classify_task_error("request_unknown: password_sentinel_failed", stage="login_password")
        self.assertEqual("password_sentinel_failed", info["code"])
        self.assertEqual("AUTH-PWD-005", info["display_code"])
        self.assertEqual("密码认证前置检查失败", info["summary"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_refresh_failure_causes_keep_concrete_primary_errors(self):
        cases = (
            ("refresh_result_invalid", "SYS-REFRESH-RESULT", "AT 刷新驱动返回结果无效"),
            ("refresh_cancelled", "USR-REFRESH-001", "AT 刷新已取消"),
            ("refresh_local_commit_failed", "SYS-REFRESH-WRITEBACK", "AT 刷新本地写回或读回未完成"),
            ("account_setup_local_commit_failed", "SYS-SETUP-WRITEBACK", "账号配置本地写回或读回未完成"),
            ("remote_response_missing", "REQ-RESPONSE-001", "远端响应缺失"),
        )
        for code, display_code, message in cases:
            with self.subTest(code=code):
                info = classify_task_error(
                    "远端结果待确认", task_type="token_refresh", error_code="request_unknown",
                    result_summary={"outcome": "request_unknown", "cause_code": code},
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(code, info["error_code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(message, info["summary"])
                self.assertEqual("manual_reconcile", info["next_action"])

    def test_chatgpt_session_timeout_is_openai_error(self):
        info = classify_task_error("等待 /api/auth/session accessToken 超时")
        self.assertEqual(info["code"], "external.openai")

    def test_known_registration_failures_do_not_fall_into_unknown(self):
        cases = {
            "Roxy API 返回失败 POST /browser/open: 窗口额度不足": "external.roxy_capacity",
            "Roxy API 返回失败 POST /browser/open: socket hang up": "external.roxy",
            "otp_request_unconfirmed: 验证码重发控件未能完成或缺少确认": "external.email",
            "WebUI 进程重启导致任务中断；浏览器和接码资源将在启动恢复阶段回收": "service.interrupted",
        }
        for message, code in cases.items():
            with self.subTest(message=message):
                info = classify_task_error(message, stage="email_otp")
                self.assertEqual(code, info["code"])
                self.assertNotEqual("unknown.unclassified", info["error_code"])

    def test_old_account_task_known_errors_no_longer_show_unknown(self):
        cases = (
            ("WebUI 重启导致任务中断，请重新执行", "token_refresh", "SYS-002"),
            ("HTTP 403", "plan_check", "OA-PLAN-403"),
            ("Cloudflare 邮箱凭据缺失：请配置只读接口", "deactivation_mail", "CFG-001"),
            ("账号配置重试未返回结果", "account_setup_retry", "SYS-CODE-001"),
            ("StaleElementReferenceException: stale element reference", "password_setup", "SYS-BROWSER-001"),
            ("InvalidSessionIdException: browser session closed", "account_setup_retry", "SYS-BROWSER-001"),
            ("JavascriptException: script execution failed", "account_completion", "SYS-BROWSER-001"),
            ("账号设置中未找到“Add password/设置密码”入口", "password_setup", "FLOW-PWD-004"),
        )
        for message, task_type, display_code in cases:
            with self.subTest(message=message):
                info = classify_task_error(message, task_type=task_type)
                self.assertEqual(display_code, info["display_code"])
                self.assertNotEqual("unknown.unclassified", info["code"])
        self.assertEqual(
            "password_setup_failure_diagnostics_missing",
            classify_task_error("HTTP 403", task_type="password_setup")["code"],
        )

    def test_codex_consent_cause_keeps_remote_reconciliation_fence(self):
        info = classify_task_error(
            "Codex 授权确认页无法继续，需浏览器驱动",
            task_type="codex_retry", task_status="attention_required",
            result_summary={
                "outcome": "request_unknown", "reconcile_required": True,
                "cause_code": "codex_consent_unverifiable", "error_category": "auth",
            },
        )

        self.assertEqual("codex_consent_unverifiable", info["error_code"])
        self.assertEqual("OA-CODEX-CONSENT-001", info["display_code"])
        self.assertEqual("manual_only", info["retryability"])
        self.assertEqual("manual_reconcile", info["next_action"])
        self.assertEqual("codex_consent_unverifiable", info["cause_code"])
        self.assertEqual("OA-CODEX-CONSENT-001", info["cause_display_code"])
        self.assertEqual("Codex 授权确认页无法继续，需浏览器驱动", info["cause_summary"])


if __name__ == "__main__":
    unittest.main()
