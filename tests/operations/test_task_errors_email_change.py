# -*- coding: utf-8 -*-
import unittest

from core.operations.errors import classify_task_error


class EmailChangeFailureClassificationTests(unittest.TestCase):
    def test_email_change_forbidden_is_actionable(self):
        info = classify_task_error(
            "/backend-api/accounts/change_email/begin 返回 403",
            task_type="email_change",
        )
        self.assertEqual(info["code"], "external.openai.email_change_forbidden")
        self.assertEqual(info["kind_label"], "邮箱换绑请求被拒绝")
        self.assertEqual(info["next_action"], "reauthenticate_before_retry")

    def test_email_change_failures_are_projected_with_safe_actionable_causes(self):
        cases = {
            "/backend-api/accounts/change_email/begin 返回 422 (email_domain_rejected)": (
                "external.openai.email_domain_rejected",
                "目标邮箱域名被拒绝",
                "change_email_domain",
                "OpenAI 拒绝该目标邮箱域名，请更换域名后再试",
            ),
            "/backend-api/accounts/change_email/begin 返回 400 (email_change_account_too_new)": (
                "external.openai.email_change_account_too_new",
                "账号注册时间不足",
                "wait_for_account_age",
                "账号注册时间不足，暂不允许换绑邮箱",
            ),
            "/backend-api/accounts/change_email/begin 返回 422": (
                "external.openai.email_change_rejected",
                "邮箱换绑请求被拒绝",
                "inspect_remote_rejection",
                "OpenAI 拒绝邮箱换绑请求（HTTP 422，未返回可识别细码）",
            ),
            "Recent Login 失败: AuthorizeRouteRejectedError": (
                "external.openai.email_change_recent_login",
                "Recent Login 认证失败",
                "reauthenticate_before_retry",
                "Recent Login 认证失败，尚未提交目标邮箱",
            ),
            "邮箱准备失败: Email Butler 领取失败（HTTP 409）": (
                "external.email.email_butler_prepare",
                "EmailButler 邮箱准备失败",
                "retry_email_prepare",
                "EmailButler 未能准备目标邮箱（HTTP 409）",
            ),
        }
        for message, (code, label, next_action, summary) in cases.items():
            with self.subTest(message=message):
                info = classify_task_error(message, task_type="email_change")
                self.assertEqual(info["code"], code)
                self.assertEqual(info["kind_label"], label)
                self.assertEqual(info["next_action"], next_action)
                self.assertEqual(info["summary"], summary)

    def test_email_change_local_email_conflicts_are_known_and_not_submitted(self):
        cases = {
            "目标邮箱已被本地账号占用，已停止换绑": (
                "account.email_already_used",
                "ACCT-003",
                "目标邮箱已被使用",
                "目标邮箱已被本地账号使用，换绑尚未提交；请更换邮箱后重试",
            ),
            "领取到的邮箱与当前邮箱相同，已停止换绑": (
                "account.email_matches_current",
                "ACCT-004",
                "目标邮箱与当前邮箱相同",
                "领取到的邮箱与当前邮箱相同，换绑尚未提交；请重新领取邮箱后重试",
            ),
        }
        for message, (code, display_code, label, summary) in cases.items():
            with self.subTest(message=message):
                info = classify_task_error(
                    message,
                    task_type="email_change",
                    stage="email",
                    error_code="unknown.unclassified",
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(code, info["error_code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(label, info["kind_label"])
                self.assertEqual(summary, info["summary"])
                self.assertEqual("retryable", info["retryability"])
                self.assertEqual("not_started", info["remote_state_impact"])

    def test_email_change_projection_upgrades_coarse_persisted_error_code(self):
        info = classify_task_error(
            "/backend-api/accounts/change_email/begin 返回 422 (email_domain_rejected)",
            task_type="email_change",
            error_code="external.openai",
        )

        self.assertEqual(info["error_code"], "external.openai.email_domain_rejected")
        self.assertEqual(info["original_error_code"], "external.openai")

    def test_email_change_begin_local_prepare_has_specific_code(self):
        info = classify_task_error(
            "邮箱换绑失败: begin 请求本地准备失败", task_type="email_change",
        )
        self.assertEqual("internal.request_prepare", info["code"])
        self.assertEqual("SYS-REQ-001", info["display_code"])
        self.assertEqual("邮箱换绑 begin 请求在本地准备阶段失败", info["summary"])
        self.assertNotEqual(
            "internal.request_prepare",
            classify_task_error("邮箱换绑失败: verify 请求本地准备失败", task_type="email_change")["code"],
        )

    def test_email_change_verify_prepare_failure_keeps_begin_reconciliation(self):
        info = classify_task_error(
            "邮箱换绑结果待核验", task_type="email_change", error_code="request_unknown",
            result_summary={
                "outcome": "request_unknown",
                "cause_code": "email_change_verify_prepare_failed",
                "remote_begin_accepted": True,
            },
        )
        self.assertEqual("email_change_verify_prepare_failed", info["error_code"])
        self.assertEqual("OA-EMAIL-VERIFY-001", info["display_code"])
        self.assertEqual("OA-EMAIL-VERIFY-001", info["cause_display_code"])
        self.assertEqual(
            "新邮箱验证请求在本地准备阶段失败；begin 已接受，验证未执行",
            info["cause_summary"],
        )


if __name__ == "__main__":
    unittest.main()
