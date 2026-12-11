# -*- coding: utf-8 -*-
import re
import unittest
from unittest.mock import patch

from core.operations.errors import classify_task_error


class TaskErrorClassificationTests(unittest.TestCase):
    def test_legacy_message_cause_keeps_whole_word_and_priority_without_recompiling(self):
        cases = (
            ("email_otp_no_mail: registration_checkpoint_failed", "registration_checkpoint_failed"),
            ("边界（registration_checkpoint_failed）", "registration_checkpoint_failed"),
            ("前registration_checkpoint_failed", "registration_failure_diagnostics_missing"),
            ("registration_checkpoint_failed_suffix", "registration_failure_diagnostics_missing"),
            ("REGISTRATION_CHECKPOINT_FAILED", "registration_failure_diagnostics_missing"),
        )
        with patch.object(re, "escape", wraps=re.escape) as escape:
            for message, expected in cases:
                info = classify_task_error(message, stage="complete", task_type="registration", task_status="failed")
                self.assertEqual(expected, info["code"])
        self.assertNotIn("registration_checkpoint_failed", [call.args[0] for call in escape.call_args_list])

    def test_failed_records_without_registered_details_are_classified_by_saved_stage(self):
        for status in ("failed", "attention_required", "partial_success"):
            original = {"failure_stage": "email_otp", "failure_evidence": "unconfirmed"}
            info = classify_task_error(
                "opaque_failure_123", stage="complete", task_type="token_refresh", task_status=status,
                result_summary=original,
            )
            self.assertEqual("email_otp_failure_diagnostics_missing", info["code"])
            self.assertEqual("email_otp", info["stage"])
            self.assertEqual("邮箱验证阶段失败，诊断记录缺少错误细项", info["summary"])
            self.assertEqual("internal", info["source"])
            self.assertNotIn("opaque_failure_123", str(info))
            self.assertNotIn("reconcile_required", info)
            self.assertEqual({"failure_stage": "email_otp", "failure_evidence": "unconfirmed"}, original)

    def test_only_registered_request_operations_can_supply_a_missing_failure_stage(self):
        for operation, expected in (("session_fetch", "token"), ("email_otp_validate", "email_otp"),
                                    ("mfa_issue_challenge", "mfa_challenge")):
            info = classify_task_error(
                "", stage="complete", task_type="token_refresh", task_status="failed",
                result_summary={"auth_diagnostics": {"operation": operation}},
            )
            self.assertEqual(expected, info["stage"])
            self.assertEqual(f"{expected}_failure_diagnostics_missing", info["code"])
        info = classify_task_error("", stage="private@example.test", task_type="token_refresh", task_status="failed",
                                   result_summary={"failure_stage": "private@example.test",
                                                   "auth_diagnostics": {"operation": "private@example.test"}})
        self.assertEqual("token_refresh_failure_diagnostics_missing", info["code"])
        self.assertNotIn("private@example.test", str(info))

    def test_concrete_structured_errors_survive_empty_or_generic_messages(self):
        cases = (
            ("password_result_unknown", {"operation": "password_verify", "failure_kind": "http_error",
                                         "http_status": 409, "auth_error": {"code": "invalid_state"}},
             "password_verify_http_error", "OA-PWD-409"),
            ("email_otp_failed", {"operation": "email_otp", "failure_kind": "no_mail",
                                  "mailbox_error_code": "inbound_code_timeout"}, "email_otp_failed", "MAIL-OTP-002"),
            ("access_token_missing", {"operation": "session_fetch", "failure_kind": "missing_token",
                                      "http_status": 200}, "access_token_missing", "AUTH-AT-001"),
        )
        for cause, diagnostics, expected, display in cases:
            for message in ("", "远端结果待确认"):
                original = {"cause_code": cause, "auth_diagnostics": diagnostics, "outcome": "request_unknown"}
                info = classify_task_error(message, task_type="token_refresh", task_status="attention_required",
                                           result_summary=original, stage="complete")
                self.assertEqual(expected, info["code"])
                self.assertEqual(display, info["display_code"])
                self.assertTrue(info["reconcile_required"])
                self.assertEqual("request_unknown", original["outcome"])
                self.assertFalse(any(word in info["summary"] for word in ("待确认", "未确认", "待核验")))

    def test_bulk_contract_failures_have_registered_local_causes(self):
        for code in ("refresh_confirmation_missing", "plan_result_confirmation_missing", "setup_confirmation_missing",
                     "codex_credential_confirmation_missing", "completion_confirmation_missing", "adapter_status_unmapped",
                     "adapter_operation_unmapped", "diagnostic_cause_unresolved"):
            info = classify_task_error("", error_code=code, task_status="failed")
            self.assertEqual(code, info["code"])
            self.assertEqual("internal", info["source"])
            self.assertTrue(info["display_code"].startswith("SYS-BULK-"))
            self.assertFalse(any(word in info["summary"] for word in ("待确认", "未确认", "待核验")))

    def test_preflight_partial_response_timeout_keeps_transport_cause(self):
        for kind in ("runtime_exception", "transport_error"):
            with self.subTest(kind=kind):
                info = classify_task_error(
                    "network_preflight_failed", task_type="token_refresh", error_code="network_preflight_failed",
                    result_summary={"cause_code": "network_preflight_failed", "auth_diagnostics": {
                        "operation": "network_preflight", "failure_kind": kind, "exception_type": "Timeout",
                        "http_status": 200, "response_observed": True,
                    }},
                )
                self.assertEqual("network_preflight_transport_timeout", info["code"])
                self.assertEqual("NET-PREFLIGHT-001", info["display_code"])
                self.assertEqual("认证线路预检请求超时", info["summary"])

    def test_unsupported_payment_method_is_explicit_unsupported_error(self):
        info = classify_task_error("当前账号不支持 MoMo 支付方式")
        self.assertEqual(info["code"], "workflow.unsupported")
        self.assertEqual(info["kind_label"], "当前功能不支持")
        self.assertEqual(info["retryability"], "not_retryable")

    def test_missing_api_key_is_configuration_error(self):
        info = classify_task_error("CloudMail API Key 为空，请填写配置")
        self.assertEqual(info["code"], "configuration.missing")

    def test_empty_error_has_no_projection(self):
        self.assertIsNone(classify_task_error(""))

    def test_explicit_error_code_is_preserved_with_structured_metadata(self):
        info = classify_task_error(
            "OpenAI account was deactivated",
            stage="codex_result",
            error_code="account_deactivated",
        )
        self.assertEqual(info["error_code"], "account_deactivated")
        self.assertEqual(info["stage"], "codex")
        self.assertIn("retryability", info)

    def test_current_task_center_errors_have_short_codes_and_summaries(self):
        cases = (
            ("用户手动取消", "user.interrupted", "USR-001", "任务已取消", {}),
            ("AT已过期/失效，请手动查活刷新", "external.openai.credential_expired", "AUTH-001", "授权已失效，请刷新 AT", {}),
            (
                "远端写请求尚未完成整条任务核验，结果未知，已保留原记录，可重新执行：查活失败",
                "token_refresh_receipt_missing", "AUTH-REFRESH-RECEIPT", "AT 刷新任务未保留回执或失败细项", {"task_type": "token_refresh"},
            ),
            (
                "TokenRefreshReauthRequiredError: reauth_required: refresh_token_reused",
                "external.openai.auth_reauth_required", "AUTH-002", "授权已失效，请重新登录", {"task_type": "codex_token_refresh"},
            ),
            (
                "Email Butler 请求失败 (/signals/scan): HTTP 502; None",
                "external.email.service_unavailable", "MAIL-002", "邮箱服务暂时不可用", {"task_type": "deactivation_mail"},
            ),
            (
                "Email Butler 请求失败 (/signals/scan): HTTP 404; email account not found",
                "external.email.account_missing", "MAIL-003", "邮箱服务账号不存在", {"task_type": "deactivation_mail"},
            ),
            (
                "原注册邮箱不再处于保留状态（source=icloud_hide, status=available），不能改用其他邮箱重跑",
                "workflow.retry_blocked", "FLOW-RETRY-001", "原邮箱不可用，不能安全重试", {"task_type": "registration"},
            ),
            ("account_deactivated", "account.deactivated", "ACCT-001", "账号已停用", {"task_type": "token_refresh"}),
            (
                "registration_failed: HTTP Error 403:",
                "external.openai.registration_rejected", "OA-REG-403", "注册请求被拒绝（HTTP 403）", {"task_type": "registration"},
            ),
            (
                "auth_route_rejected: Auth authorize 路由被拒绝: HTTP 403",
                "external.openai.auth_route_rejected", "OA-AUTH-403", "授权路由被拒绝（HTTP 403）", {"task_type": "registration"},
            ),
            ("SyntaxError: invalid syntax (roxy.py, line 1)", "internal.code", "SYS-CODE-001", "本地代码错误", {}),
            (
                "registration_failed: RuntimeError: 资料页点击提交后 45 秒仍未离开",
                "workflow.page_state", "FLOW-PAGE-001", "页面未进入下一步", {"task_type": "registration"},
            ),
            ("邮箱换绑未完成", "external.openai.email_change_incomplete", "OA-EMAIL-001", "邮箱换绑未完成", {"task_type": "email_change"}),
            ("远端拒绝邮箱换绑请求", "external.openai.email_change_rejected", "OA-EMAIL-005", "邮箱换绑请求被拒绝", {"task_type": "email_change"}),
            ("邮箱换绑失败: UndefinedColumn", "internal.storage", "SYS-DB-001", "数据存储异常", {"task_type": "email_change"}),
            ("套餐查询待处理: 套餐查询已入队", "task.pending", "STATE-001", "套餐查询等待执行", {"task_type": "plan_check"}),
            ("任务在取得账号 lease 前收到取消请求", "user.interrupted", "USR-001", "任务已取消", {"task_type": "account_completion"}),
        )
        for message, code, display_code, summary, options in cases:
            with self.subTest(message=message):
                info = classify_task_error(message, **options)
                self.assertEqual(code, info["code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(summary, info["summary"])

    def test_unknown_error_has_safe_short_fallback(self):
        info = classify_task_error("某个尚未建立映射的内部异常：opaque_failure_123")
        self.assertEqual("task_failure_diagnostics_missing", info["code"])
        self.assertEqual("SYS-DIAG-001", info["display_code"])
        self.assertEqual("任务失败，诊断记录缺少错误细项", info["summary"])
        self.assertEqual("内部错误", info["source_label"])
        self.assertEqual("任务失败，诊断记录缺少错误细项", info["kind_label"])
        self.assertEqual("manual_only", info["retryability"])
        self.assertEqual("manual_reconcile", info["next_action"])
        self.assertNotIn("opaque_failure_123", info["summary"])


if __name__ == "__main__":
    unittest.main()
