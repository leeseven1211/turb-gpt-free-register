# -*- coding: utf-8 -*-
import unittest

from core.operations.errors import classify_task_error


class TaskFailureOutcomeTests(unittest.TestCase):
    def test_plan_country_failure_reports_stage_without_inventing_cause(self):
        info = classify_task_error(
            "全部国家查询失败：JP、VN、IN", task_type="plan_check", stage="plan_check",
            error_code="unknown.unclassified",
        )
        self.assertEqual("plan_country_queries_failed", info["code"])
        self.assertEqual("诊断记录不完整，缺少逐国套餐失败证据", info["summary"])
        self.assertEqual("plan_check", info["stage"])

    def test_plan_country_failure_uses_structured_causes_and_legacy_http(self):
        from core.accounts.plans.errors import classify_plan_failure

        for evidence in (
            {"country_failures": [classify_plan_failure({"http_status": 401}, country="JP")]},
            {"promotion_query_history": [{"country": "JP", "ok": False, "http_status": 401}]},
        ):
            with self.subTest(evidence=evidence):
                info = classify_task_error("全部国家查询失败：JP", task_type="plan_check",
                                           stage="complete", result_summary=evidence)
                self.assertEqual("token_http_401", info["code"])
                self.assertEqual("plan_check", info["stage"])
                self.assertIn("JP：套餐接口返回 HTTP 401", info["summary"])
                self.assertNotIn("本地", info["summary"])

    def test_plan_country_mixed_failures_and_auto_refresh_cause(self):
        from core.accounts.plans.errors import classify_plan_failure

        summary = {"country_failures": [
            classify_plan_failure({"http_status": 401}, country="JP"),
            classify_plan_failure({"error": "TimeoutError: 请求超时"}, country="VN"),
        ]}
        info = classify_task_error("全部国家查询失败：JP、VN", task_type="plan_check", result_summary=summary)
        self.assertEqual("plan_country_mixed_failures", info["code"])
        self.assertIn("VN：套餐查询超时", info["summary"])
        summary["auto_refresh_at"] = {"attempted": True, "ok": False,
                                       "error": "OTP 被拒绝", "cause_code": "mfa_rejected"}
        info = classify_task_error("全部国家查询失败：JP、VN", task_type="plan_check", result_summary=summary)
        self.assertEqual("mfa_rejected", info["code"])
        self.assertIn("自动刷新 AT 失败：MFA 验证被拒绝", info["summary"])

    def test_cancelled_plan_check_with_cancel_evidence_is_user_interrupted(self):
        info = classify_task_error(
            "OperationCancelled",
            task_type="plan_check",
            stage="plan_check",
            task_status="cancelled",
            result_summary={"cancelled": True},
        )
        self.assertEqual("user.interrupted", info["code"])
        self.assertEqual("USR-001", info["display_code"])
        self.assertEqual("任务已取消", info["summary"])

    def test_cancel_evidence_keeps_unknown_remote_receipt_metadata(self):
        info = classify_task_error(
            "远端结果待确认", task_type="plan_check", task_status="cancelled",
            result_summary={"cancelled": True, "outcome": "request_unknown"},
        )
        self.assertEqual("user.interrupted", info["code"])
        self.assertTrue(info["reconcile_required"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_missing_remote_receipt_keeps_recovery_action_and_primary_cause(self):
        info = classify_task_error(
            "远端结果待确认：查活失败",
            task_type="token_refresh",
            error_code="request_unknown",
            task_status="attention_required",
            result_summary={
                "outcome": "request_unknown",
                "cause_code": "email_otp_failed",
                "auth_diagnostics": {"operation": "email_otp", "failure_kind": "no_mail"},
            },
        )
        self.assertEqual("email_otp_failed", info["code"])
        self.assertEqual("MAIL-OTP-002", info["display_code"])
        self.assertEqual("MAIL-OTP-002", info["cause_display_code"])
        self.assertEqual("未收到新的验证码邮件", info["cause_summary"])

    def test_request_unknown_uses_safe_historical_evidence_without_guessing(self):
        timeout = classify_task_error(
            "远端结果待确认：查活失败",
            error_code="request_unknown",
            result_summary={
                "outcome": "request_unknown",
                "auth_diagnostics": {
                    "operation": "mfa_verify", "failure_kind": "transport_error",
                    "exception_type": "Timeout",
                },
            },
        )
        self.assertEqual("NET-MFA-001", timeout["cause_display_code"])
        self.assertEqual("MFA 验证请求超时", timeout["cause_summary"])
        email_stage = classify_task_error(
            "远端结果待确认：查活失败",
            task_type="token_refresh",
            error_code="request_unknown",
            result_summary={
                "outcome": "request_unknown", "error_category": "email",
                "auth_method": "email_otp",
            },
        )
        self.assertEqual("MAIL-RECEIPT", email_stage["cause_display_code"])
        self.assertIn("未保留回执或失败细项", email_stage["cause_summary"])
        other_email_stage = classify_task_error(
            "邮箱换绑结果待核验",
            task_type="email_change",
            error_code="request_unknown",
            result_summary={"outcome": "request_unknown", "error_category": "email"},
        )
        self.assertEqual("MAIL-RECEIPT", other_email_stage["cause_display_code"])
        self.assertEqual("邮箱验证阶段未保留回执或失败细项", other_email_stage["cause_summary"])
        missing = classify_task_error(
            "邮箱换绑结果待核验",
            error_code="request_unknown",
            result_summary={"outcome": "request_unknown"},
        )
        self.assertEqual("TASK-RECEIPT-000", missing["cause_display_code"])
        self.assertEqual("任务未保留回执或失败细项", missing["cause_summary"])

    def test_remote_receipt_status_does_not_hide_registration_http_status(self):
        info = classify_task_error(
            "registration_failed: HTTP Error 400: 远端结果待确认",
            task_type="registration",
            error_code="request_unknown",
            task_status="request_unknown",
        )
        self.assertEqual("external.openai.registration_rejected", info["code"])
        self.assertEqual("OA-REG-400", info["display_code"])
        self.assertEqual("manual_reconcile", info["next_action"])
        from_summary = classify_task_error(
            "registration_failed: HTTP Error 400",
            task_type="registration",
            error_code="external.openai.registration_rejected",
            result_summary={"outcome": "request_unknown"},
        )
        self.assertEqual("OA-REG-400", from_summary["display_code"])
        self.assertEqual("external.openai.registration_rejected", from_summary["error_code"])
        self.assertEqual("external.openai.registration_rejected", from_summary["original_error_code"])

    def test_registration_unknown_shows_only_confirmed_stage_cause(self):
        causes = {
            "user_register_result_unknown": "账号创建请求缺少有效响应和失败细项",
            "registration_checkpoint_failed": "注册检查点本地写入失败",
            "user_register_continue_url_missing": "账号创建响应缺少后续验证地址",
            "email_otp_send_rejected": "验证码发送请求被拒绝",
            "email_otp_send_failed": "验证码发送请求失败",
            "email_otp_send_unconfirmed": "验证码发送请求缺少有效发码回执",
            "email_otp_send_no_response": "验证码发送请求未收到响应",
            "email_otp_send_unknown": "验证码发送请求缺少响应记录",
            "email_otp_no_mail": "等待窗口内未取得符合条件的验证码",
            "post_register_failure": "注册请求之后流程失败（细项未记录）",
        }
        for cause_code, cause_summary in causes.items():
            with self.subTest(cause_code=cause_code):
                info = classify_task_error(
                    "远端结果待确认", task_type="registration",
                    result_summary={"outcome": "request_unknown", "cause_code": cause_code},
                )
                self.assertEqual(cause_code, info["code"])
                self.assertEqual(cause_code, info["error_code"])
                self.assertNotEqual("REMOTE-001", info["display_code"])
                self.assertEqual(cause_summary, info["summary"])
                self.assertEqual(cause_summary, info["cause_summary"])
        generic = classify_task_error(
            "远端结果待确认", task_type="registration",
            result_summary={"outcome": "request_unknown", "cause_code": "registration_failed"},
        )
        self.assertEqual("registration_receipt_missing", generic["code"])
        self.assertEqual("注册任务未保留回执或失败细项", generic["summary"])


if __name__ == "__main__":
    unittest.main()
