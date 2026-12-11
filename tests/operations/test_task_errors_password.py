# -*- coding: utf-8 -*-
import unittest

from core.operations.error_labels import short_error_label
from core.operations.errors import classify_task_error


class PasswordFailureClassificationTests(unittest.TestCase):
    def test_password_reset_send_request_error_keeps_fixed_cause_and_stage(self):
        info = classify_task_error(
            "重置密码发码请求未完成，未收到远端响应",
            task_type="account_setup_retry",
            stage="network",
            error_code="password_reset_request_failed",
            result_summary={
                "cause_code": "password_reset_request_failed",
                "failure_stage": "email_otp",
                "mutation_submitted": False,
                "action_dispatched": False,
                "remote_receipt_state": "not_submitted",
                "cause_diagnostics": {
                    "operation": "email_otp_send",
                    "response_observed": False,
                    "method": "POST",
                    "endpoint": "password_reset_send_otp",
                    "native_wreq_error": True,
                },
            },
            task_status="failed",
        )

        self.assertEqual("password_reset_request_failed", info["code"])
        self.assertEqual("AUTH-PWD-RESET-012", info["display_code"])
        self.assertEqual("email_otp", info["stage"])
        self.assertEqual("重置密码发码请求未完成，未收到远端响应", info["summary"])
        self.assertNotIn("diagnostics_missing", info["code"])

    def test_password_reset_cooldown_has_its_own_retryable_classification(self):
        cases = (
            {
                "error_code": "password_reset_cooldown",
                "result_summary": {
                    "cause_code": "sensitive_action_cooldown",
                    "retryable": True,
                    "remote_receipt_state": "not_submitted",
                },
            },
            {
                "error_code": "sensitive_action_cooldown",
                "result_summary": {
                    "cause_code": "sensitive_action_cooldown",
                    "remote_receipt_state": "rejected",
                },
            },
        )
        for options in cases:
            with self.subTest(error_code=options["error_code"]):
                info = classify_task_error(
                    "改密请求被限流或冷却",
                    task_type="account_setup_retry",
                    stage="network",
                    task_status="failed",
                    **options,
                )
                self.assertEqual("sensitive_action_cooldown", info["code"])
                self.assertEqual("sensitive_action_cooldown", info["cause_code"])
                self.assertEqual("AUTH-PWD-RESET-013", info["display_code"])
                self.assertEqual("retryable", info["retryability"])
                self.assertEqual("remote_unchanged", info["remote_state_impact"])
                self.assertEqual("retry_after_cooldown", info["next_action"])
                self.assertEqual("重置冷却", short_error_label(info))
                self.assertNotIn("failure_diagnostics_missing", info["code"])

    def test_cooldown_cause_alone_does_not_prove_remote_state_unchanged(self):
        for receipt in (None, "unknown"):
            with self.subTest(receipt=receipt):
                summary = {"cause_code": "sensitive_action_cooldown"}
                if receipt is not None:
                    summary["remote_receipt_state"] = receipt
                info = classify_task_error(
                    "改密请求处于冷却期",
                    task_type="password_change",
                    error_code="password_reset_cooldown",
                    result_summary=summary,
                    task_status="failed",
                )
                self.assertEqual("unknown", info["remote_state_impact"])
                self.assertEqual("retryable", info["retryability"])
        info = classify_task_error(
            "改密结果待核验",
            task_type="password_change",
            error_code="password_reset_request_unknown",
            result_summary={
                "cause_code": "sensitive_action_cooldown",
                "request_unknown": True,
                "remote_receipt_state": "unknown",
            },
            task_status="attention_required",
        )
        self.assertEqual("unknown", info["remote_state_impact"])
        self.assertEqual("manual_only", info["retryability"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_password_reset_other_http_outcomes_keep_their_existing_causes(self):
        cases = (
            (
                "password_reset_rate_limited",
                {"cause_code": "http_429"},
                "password_reset_rate_limited",
                "AUTH-PWD-RESET-006",
            ),
            (
                "password_reset_rejected",
                {"cause_code": "invalid_auth_step"},
                "password_reset_rejected",
                "AUTH-PWD-RESET-005",
            ),
            (
                "password_reset_otp_rejected",
                {"cause_code": "invalid_auth_step"},
                "password_reset_otp_rejected",
                "AUTH-PWD-RESET-003",
            ),
        )
        for error_code, result_summary, expected_code, expected_display in cases:
            with self.subTest(error_code=error_code):
                info = classify_task_error(
                    "改密请求失败",
                    task_type="account_setup_retry",
                    stage="network",
                    task_status="failed",
                    error_code=error_code,
                    result_summary=result_summary,
                )
                self.assertEqual(expected_code, info["code"])
                self.assertEqual(expected_code, info["cause_code"])
                self.assertEqual(expected_display, info["display_code"])
                self.assertNotEqual("sensitive_action_cooldown", info["code"])

    def test_password_page_failure_displays_change_required_and_other_error(self):
        info = classify_task_error(
            "Roxy PasswordPageError: OpenAI 要求修改密码后重新登录",
            task_type="token_refresh", stage="login_password", error_code="password_change_required",
            result_summary={"cause_code": "password_change_required"},
        )
        self.assertEqual("password_change_required", info["code"])
        self.assertEqual("OpenAI 要求修改密码后重新登录", info["summary"])
        info = classify_task_error(
            "Roxy PasswordPageError: 密码登录页返回明确错误：账号暂时不可登录",
            task_type="token_refresh", stage="login_password", error_code="password_page_error",
            result_summary={"cause_code": "password_page_error"},
        )
        self.assertEqual("password_page_error", info["code"])
        self.assertEqual("密码登录页返回明确错误", info["summary"])
        info = classify_task_error(
            "密码登录页返回明确错误：请检查 user@example.com https://example.com/a?token=secret",
            task_type="token_refresh", result_summary={"cause_code": "password_page_error"},
        )
        self.assertNotIn("user@example.com", info["summary"])
        self.assertNotIn("example.com", info["summary"])
        info = classify_task_error(
            "密码登录页返回明确错误：密码：private-secret",
            task_type="token_refresh", result_summary={"cause_code": "password_page_error"},
        )
        self.assertEqual("密码登录页返回明确错误", info["summary"])
        self.assertNotIn("private-secret", str(info))

    def test_password_entry_failures_keep_distinct_recovery_categories(self):
        cases = {
            "password_entry_page_not_hydrated": (
                "workflow.password_entry_not_hydrated",
                "密码入口页面未加载",
                "retry_registration",
            ),
            "password_entry_not_offered": (
                "password_entry_not_offered",
                "认证下一步未提供可识别入口",
                "inspect_failure",
            ),
            "password_entry_recovery_exhausted": (
                "workflow.password_entry_recovery_exhausted",
                "密码入口页面恢复已用尽",
                "retry_registration",
            ),
        }
        for message, (code, label, next_action) in cases.items():
            with self.subTest(message=message):
                info = classify_task_error(
                    f"RuntimeError: 密码注册模式失败：{message}; https://auth.openai.com/email-verification",
                    stage="email_otp",
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(label, info["kind_label"])
                self.assertEqual(next_action, info["next_action"])

    def test_password_submit_unknown_is_manual_reconcile(self):
        info = classify_task_error(
            "request_unknown: _PasswordTransitionTimeout: 密码提交后页面报告账号创建失败，远端结果待确认",
            stage="login_password",
        )
        self.assertEqual(info["code"], "password_result_unknown")
        self.assertEqual(info["retryability"], "manual_only")
        self.assertEqual(info["next_action"], "manual_reconcile")


if __name__ == "__main__":
    unittest.main()
