# -*- coding: utf-8 -*-
import unittest

from core.operations.errors import classify_task_error


class RegistrationBrowserFailureCauseTests(unittest.TestCase):
    """真实阶段异常不能被通用网络或回执分类覆盖。"""

    def test_cf_rotation_without_verified_new_ip_keeps_current_cause_and_unknown_semantics(self):
        result = {
            "cause_code": "cf_proxy_new_ip_unverified",
            "cause_diagnostics": {"previous_exit_ip_present": True, "exit_ip_present": True,
                                  "exit_ip_repeated": True},
            "cf_proxy_previous_cause": {
                "cause_code": "auth_cloudflare_challenge",
                "cause_diagnostics": {"http_status": 403, "auth_endpoint": "nextauth_signin",
                                      "response_kind": "cloudflare_challenge"},
            },
            "request_unknown": True,
        }
        info = classify_task_error(
            "cf_proxy_new_ip_unverified: CF换线未获得可核验的新出口IP，保留原任务重跑",
            task_type="registration_resume", stage="auth_redirect", result_summary=result,
        )
        self.assertEqual("cf_proxy_new_ip_unverified", info["code"])
        self.assertEqual("NET-ROXY-CF-001", info["display_code"])
        self.assertEqual("CF 换线后未取得新的出口 IP 证据", info["summary"])
        self.assertTrue(info["reconcile_required"])
        self.assertEqual("manual_only", info["retryability"])
        self.assertEqual("unknown", info["remote_state_impact"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_stored_cf_rotation_error_has_fixed_chinese_cause_without_previous_challenge(self):
        info = classify_task_error(
            "cf_proxy_new_ip_unverified: CF换线未获得可核验的新出口IP",
            task_type="registration", stage="auth_redirect",
        )
        self.assertEqual("cf_proxy_new_ip_unverified", info["cause_code"])
        self.assertEqual("NET-ROXY-CF-001", info["display_code"])
        self.assertEqual("CF 换线后未取得新的出口 IP 证据", info["summary"])
        self.assertFalse(info.get("reconcile_required", False))

    def test_cloudflare_challenge_requires_structured_failure_evidence(self):
        info = classify_task_error(
            "StageTimeout: 邮箱输入准备恢复预算耗尽", task_type="registration",
            result_summary={"cause_code": "auth_cloudflare_challenge"},
        )
        self.assertEqual("auth_cloudflare_challenge", info["code"])
        self.assertEqual("OA-AUTH-CF-CHALLENGE", info["display_code"])
        self.assertEqual("认证请求被 Cloudflare 挑战阻断", info["summary"])
        without_evidence = classify_task_error(
            "auth_cloudflare_challenge", task_type="registration",
        )
        self.assertNotEqual("auth_cloudflare_challenge", without_evidence["code"])

    def test_missing_email_entry_has_a_fixed_cause_without_guessing_the_root_cause(self):
        info = classify_task_error(
            "账号配置补跑失败：RuntimeError: 找不到邮箱输入框/邮箱入口（未使用文字识别），"
            "state={'inputs': [], 'actions': [], 'url': 'https://chatgpt.com/auth/login'}",
            task_type="registration",
        )
        self.assertEqual("email_entry_not_ready", info["code"])
        self.assertEqual("FLOW-EMAIL-003", info["display_code"])
        self.assertEqual("邮箱输入框或邮箱入口尚未就绪", info["summary"])
        self.assertEqual("workflow", info["source"])
        self.assertEqual("unknown", info["remote_state_impact"])

    def test_stage_timeout_alone_is_a_stage_symptom_without_network_evidence(self):
        info = classify_task_error(
            "账号配置补跑失败：StageTimeout: email-entry: 邮箱输入准备恢复预算耗尽",
            task_type="registration",
        )
        self.assertEqual("browser_stage_timeout", info["code"])
        self.assertEqual("FLOW-STAGE-001", info["display_code"])
        self.assertEqual("workflow", info["source"])
        self.assertEqual("浏览器阶段等待预算耗尽，具体原因证据不足", info["summary"])

    def test_more_specific_browser_failure_precedes_generic_stage_timeout(self):
        info = classify_task_error(
            "StageTimeout: 找不到邮箱输入框/邮箱入口（未使用文字识别）",
            task_type="registration",
        )
        self.assertEqual("email_entry_not_ready", info["code"])

    def test_shared_account_login_causes_apply_to_real_setup_types_only(self):
        cases = (
            ("RuntimeError: 找不到邮箱输入框/邮箱入口（未使用文字识别）", "email_entry_not_ready"),
            ("_PasswordTransitionTimeout: request_unknown: 密码提交结果未确认", "password_result_unknown"),
            ("StageTimeout: 邮箱输入准备恢复预算耗尽", "browser_stage_timeout"),
            ("StageTimeout: net::ERR_TUNNEL_CONNECTION_FAILED", "roxy_proxy_tunnel_failed"),
        )
        for task_type in ("twofa_retry", "account_setup_retry", "password_setup", "account_completion"):
            for raw, code in cases:
                with self.subTest(task_type=task_type, code=code):
                    info = classify_task_error(raw, task_type=task_type)
                    self.assertEqual(code, info["code"])
            profile = classify_task_error(
                "RuntimeError: 资料提交后的会话读取未完成", task_type=task_type,
            )
            self.assertNotEqual("profile_session_read_failed", profile["code"])
        for task_type in ("plan_check", "live_check"):
            for raw, code in cases:
                with self.subTest(task_type=task_type, code=code):
                    info = classify_task_error(raw, task_type=task_type)
                    self.assertNotEqual(code, info["code"])

    def test_existing_browser_messages_keep_the_known_failure_stage(self):
        cases = (
            (
                "_EmailSubmissionUnknown: request_unknown: 邮箱提交结果在共享预算内未确认，未重复点击或发送认证请求",
                "registration_receipt_missing", "email_submit_unconfirmed", "FLOW-EMAIL-001",
                "邮箱提交后未取得下一步页面或有效响应", True,
            ),
            (
                "_EmailSubmissionUnknown: request_unknown: 邮箱提交后阶段预算耗尽，远端结果未确认",
                "registration_receipt_missing", "email_submit_unconfirmed", "FLOW-EMAIL-001",
                "邮箱提交后未取得下一步页面或有效响应", True,
            ),
            (
                "_PasswordTransitionTimeout: request_unknown: 已触发密码提交操作，等待 120 秒仍未确认远端结果",
                "external.network", "password_result_unknown", "AUTH-PWD-004",
                "密码提交后未取得有效响应或下一步页面", True,
            ),
            (
                "RuntimeError: request_unknown: 资料提交后的会话读取未完成，已保留原提交",
                "registration_receipt_missing", "profile_session_read_failed", "FLOW-PROFILE-001",
                "资料提交后的会话读取未完成", True,
            ),
            (
                "RuntimeError: request_unknown: 资料提交后的会话尚未确认登录态，已保留原提交",
                "registration_receipt_missing", "profile_session_unconfirmed", "FLOW-PROFILE-002",
                "资料提交后未取得有效登录会话", True,
            ),
            (
                "RuntimeError: request_unknown: 资料提交后进入认证错误页，账号创建结果未确认",
                "registration_receipt_missing", "profile_auth_error", "FLOW-PROFILE-003",
                "资料阶段进入认证错误页", True,
            ),
            (
                "registration_failed: RuntimeError: 邮箱提交/认证跳转超过总预算 240 秒",
                "external.openai", "email_transition_timeout", "FLOW-EMAIL-002",
                "邮箱提交或认证跳转预算耗尽", False,
            ),
            (
                "registration_failed: RuntimeError: 无法切换到创建密码页：create_account_password_navigation_timeout",
                "external.openai", "password_entry_navigation_timeout", "FLOW-PWD-005",
                "密码入口导航超时", False,
            ),
        )
        for task_type in ("registration", "registration_resume"):
            for raw, original_code, code, display, summary, unknown in cases:
                with self.subTest(task_type=task_type, code=code, original_code=original_code):
                    info = classify_task_error(raw, task_type=task_type, error_code=original_code)
                    self.assertEqual(code, info["code"])
                    self.assertEqual(display, info["display_code"])
                    self.assertEqual(summary, info["summary"])
                    self.assertEqual(original_code, info["original_error_code"])
                    self.assertEqual(unknown, info.get("reconcile_required", False))
                    if unknown:
                        self.assertEqual("manual_only", info["retryability"])
                        self.assertEqual("manual_reconcile", info["next_action"])

    def test_specific_structured_diagnostics_keep_precedence(self):
        info = classify_task_error(
            "_PasswordTransitionTimeout: request_unknown: 密码提交结果未确认",
            task_type="registration", result_summary={
                "cause_code": "password_verify_failed",
                "auth_diagnostics": {"operation": "password_verify", "curl_error_code": 35},
            },
        )
        self.assertEqual("password_verify_transport_tls", info["code"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_browser_cause_does_not_reclassify_other_task_types(self):
        info = classify_task_error(
            "RuntimeError: 资料提交后的会话读取未完成",
            task_type="plan_check",
        )
        self.assertNotEqual("profile_session_read_failed", info["code"])

    def test_fixed_summary_does_not_copy_identity_or_credentials(self):
        info = classify_task_error(
            "_PasswordTransitionTimeout: request_unknown: unit@example.test password=unit-secret",
            task_type="registration",
        )
        self.assertEqual("password_result_unknown", info["code"])
        self.assertNotIn("unit@example.test", str(info))
        self.assertNotIn("unit-secret", str(info))

    def test_sentinel_rs_kernel_failures_keep_their_own_cause(self):
        otp_timeout = (
            'registration_failed: 注册流程失败：SentinelRsFailed 内核诊断=N 片段：'
            '{"code":"no_code","message":"暂未收到验证码","retryable":true,"success":false}）'
            " | 第 98 次取码：还没有验证码"
        )
        cases = (
            (otp_timeout, "sentinel_rs_otp_timeout", "SYS-KERNEL-003", "email_otp"),
            ("registration_failed: 注册流程失败：SentinelRsResultInvalid",
             "sentinel_rs_result_invalid", "SYS-KERNEL-002", "complete"),
            ("注册流程失败：SentinelRsFailed 内核诊断=exit=1",
             "sentinel_rs_registration_failed", "SYS-KERNEL-004", "complete"),
            ("SentinelRsUnavailable: 未找到 sentinel-rs 二进制",
             "sentinel_rs_binary_unavailable", "SYS-KERNEL-001", "complete"),
            ("RegistrationProtocolIncompatible: sentinel-rs 注册协议能力不兼容，缺少 core_checkpoint",
             "sentinel_rs_protocol_incompatible", "SYS-KERNEL-008", "complete"),
        )
        for message, code, display, stage in cases:
            with self.subTest(code=code):
                info = classify_task_error(
                    message, stage="complete", task_type="registration", task_status="failed",
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(display, info["display_code"])
                self.assertEqual(code, info["cause_code"])
                self.assertEqual(stage, info["stage"])
                self.assertEqual("internal", info["source"])
                self.assertNotIn("diagnostics_missing", info["code"])

    def test_sentinel_rs_result_invalid_keeps_the_saved_stage(self):
        info = classify_task_error(
            "registration_failed: 注册流程失败：SentinelRsResultInvalid",
            stage="profile", task_type="registration", task_status="failed",
        )
        self.assertEqual("sentinel_rs_result_invalid", info["code"])
        self.assertEqual("profile", info["stage"])

    def test_device_replay_causes_keep_explicit_local_evidence_codes(self):
        from core.operations.errors import _DEVICE_REPLAY_CAUSE_DETAILS

        for cause_code, (display_code, _summary) in _DEVICE_REPLAY_CAUSE_DETAILS.items():
            with self.subTest(cause_code=cause_code):
                info = classify_task_error(
                    cause_code,
                    stage="device_replay",
                    task_type="password_change",
                    error_code=cause_code,
                    task_status="failed",
                    result_summary={"cause_code": cause_code, "stage": "device_replay"},
                )
                self.assertEqual(cause_code, info["code"])
                self.assertEqual(cause_code, info["cause_code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual("internal", info["source"])
                self.assertNotIn("diagnostics_missing", info["code"])
                self.assertEqual("inspect_failure", info["next_action"])

    def test_sentinel_rs_kernel_failure_subtypes_are_refined(self):
        cases = (
            ("registration_failed: warmup 失败：4 次都没拿到 chatgpt.com 的 oai-did cookie"
             "（最后错误: HTTP 403: <html>）：Rust 内核注册进程失败：SentinelRsFailed",
             "auth_cloudflare_challenge", "OA-AUTH-CF-CHALLENGE"),
            ("registration_failed: warmup 失败：4 次都没拿到 chatgpt.com 的 oai-did cookie"
             "（最后错误: 请求失败: GET https://chatgpt.com/api/auth/csrf）："
             "Rust 内核注册进程失败：SentinelRsFailed",
             "protocol_auth_transport_failed", "NET-REG-AUTH"),
            ("registration_failed: 第 1 跳请求失败: https://auth.openai.com/oauth/authorize:"
             " 请求失败：Rust 内核注册进程失败：SentinelRsFailed",
             "protocol_auth_transport_failed", "NET-REG-AUTH"),
            ("获取 sentinel challenge 失败（flow=email_otp）: sentinel/req 请求失败:"
             " 请求失败：Rust 内核注册进程失败：SentinelRsFailed",
             "protocol_auth_transport_failed", "NET-REG-AUTH"),
            ("email-otp/validate 失败: HTTP 401 body={：Rust 内核注册进程失败：SentinelRsFailed"
             " 内核诊断=... Wrong code. Please check it and try again.",
             "email_otp_code_rejected", "OA-OTP-CODE-001"),
            ("registration_failed: Rust 内核未写回可核验的账号结果：SentinelRsResultInvalid；"
             "status=registered_no_token",
             "protocol_session_incomplete", "FLOW-REG-SESSION"),
        )
        for raw, code, display in cases:
            with self.subTest(code=code):
                info = classify_task_error(raw, task_type="registration", task_status="failed")
                self.assertEqual(code, info["code"])
                self.assertEqual(code, info["cause_code"])
                self.assertEqual(display, info["display_code"])
                self.assertNotEqual("registration_failure_diagnostics_missing", info["code"])

    def test_sentinel_rs_otp_timeout_is_not_attributed_to_other_kernels(self):
        info = classify_task_error(
            '"code":"no_code" 第 98 次取码：还没有验证码', task_type="registration",
        )
        self.assertNotEqual("sentinel_rs_otp_timeout", (info or {}).get("code"))


if __name__ == "__main__":
    unittest.main()
