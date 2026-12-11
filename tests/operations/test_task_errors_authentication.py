# -*- coding: utf-8 -*-
import unittest

from core.operations.errors import classify_task_error


class AuthFailureClassificationTests(unittest.TestCase):
    def test_roxy_at_network_facts_keep_specific_cause_and_unknown_receipt(self):
        for marker, suffix, kind, message in (
            ("ERR_SSL_PROTOCOL_ERROR", "035", "tls", "TLS 握手失败"),
            ("ERR_HTTP2_PING_FAILED", "003", "connection", "HTTP/2 连接中断"),
            ("ERR_TUNNEL_CONNECTION_FAILED", "097", "proxy", "代理隧道连接失败"),
            ("ERR_NAME_NOT_RESOLVED", "006", "dns", "域名解析失败"),
        ):
            with self.subTest(marker=marker):
                summary = {"cause_code": "roxy_login_failed", "outcome": "request_unknown",
                           "auth_diagnostics": {"operation": "roxy_login", "failure_kind": "transport_error",
                                                "network_error": marker}}
                info = classify_task_error(
                    "Roxy 登录未完成", task_type="token_refresh", stage="authenticate",
                    error_code="request_unknown", result_summary=summary, task_status="attention_required",
                )
                self.assertEqual(f"roxy_at_transport_{kind}", info["code"])
                self.assertEqual(f"NET-ROXY-AT-{suffix}", info["display_code"])
                self.assertIn(message, info["summary"])
                self.assertTrue(info["reconcile_required"])
                self.assertEqual("request_unknown", summary["outcome"])

    def test_auth_page_errors_display_the_page_reason_without_changing_receipt(self):
        cases = (
            ("auth_operation_timeout", "AUTH-PAGE-TIMEOUT", "认证页面操作超时"),
            ("auth_context_missing", "AUTH-PAGE-CONTEXT", "登录上下文缺失，需要重新发起登录"),
        )
        for code, display_code, message in cases:
            with self.subTest(code=code):
                summary = {"cause_code": code, "outcome": "request_unknown"}
                info = classify_task_error(
                    message, task_type="token_refresh", stage="authenticate",
                    error_code=code, result_summary=summary, task_status="attention_required",
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(message, info["summary"])
                self.assertTrue(info["reconcile_required"])
                self.assertEqual({"cause_code": code, "outcome": "request_unknown"}, summary)

    def test_invalid_auth_page_response_headers_keep_a_fixed_runtime_cause(self):
        info = classify_task_error(
            "AuthPageResponseHeadersError: response headers are not readable",
            task_type="token_refresh",
            stage="authenticate",
            error_code="auth_page_response_headers_invalid",
            result_summary={
                "cause_code": "auth_page_response_headers_invalid",
                "error_category": "runtime",
            },
            task_status="failed",
        )
        self.assertEqual("auth_page_response_headers_invalid", info["code"])
        self.assertEqual("SYS-AUTH-PAGE-001", info["display_code"])
        self.assertEqual("认证页面响应头格式无法解析", info["summary"])
        self.assertEqual("internal", info["source"])
        self.assertNotIn("diagnostics_missing", info["code"])

    def test_sentinel_transport_diagnostics_identify_specific_primary_failure(self):
        cases = (
            (28, "Timeout", "password_sentinel_transport_timeout", "NET-SENTINEL-001", "密码认证前置检查请求超时"),
            (35, "RequestsError", "password_sentinel_transport_tls", "NET-SENTINEL-002", "密码认证前置检查 TLS 握手失败"),
            (56, "RequestsError", "password_sentinel_transport_connection", "NET-SENTINEL-003", "密码认证前置检查连接中断"),
            (60, "RequestsError", "password_sentinel_transport_certificate", "NET-SENTINEL-004", "密码认证前置检查 TLS 证书校验失败"),
        )
        for curl_code, exception_type, code, display_code, message in cases:
            with self.subTest(curl_code=curl_code):
                info = classify_task_error(
                    "密码认证前置检查失败", stage="login_password", error_code="request_unknown",
                    result_summary={
                        "outcome": "request_unknown", "cause_code": "password_sentinel_failed",
                        "auth_diagnostics": {
                            "operation": "password_sentinel", "failure_kind": "transport_error",
                            "curl_error_code": curl_code, "exception_type": exception_type,
                        },
                    },
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(code, info["error_code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(message, info["summary"])

    def test_sentinel_http_status_and_timeout_exception_are_safe_diagnostics(self):
        http = classify_task_error(
            "request_unknown", result_summary={
                "cause_code": "password_sentinel_failed",
                "cause_diagnostics": {"operation": "password_sentinel", "http_status": 403},
            },
        )
        self.assertEqual("password_sentinel_http_rejected", http["code"])
        self.assertEqual("OA-SENTINEL-403", http["display_code"])
        self.assertEqual("密码认证前置检查被拒绝（HTTP 403）", http["summary"])
        timeout = classify_task_error(
            "", result_summary={
                "cause_code": "password_sentinel_failed",
                "auth_diagnostics": {"operation": "password_sentinel", "exception_type": "ReadTimeout"},
            },
        )
        self.assertIsNotNone(timeout)
        self.assertEqual("password_sentinel_transport_timeout", timeout["code"])

    def test_submitted_auth_transport_errors_display_the_underlying_network_failure(self):
        cases = (
            ("password_verify", "password_result_unknown", 35, "password_verify_transport_tls", "NET-PWD-002", "密码验证 TLS 握手失败"),
            ("password_verify", "password_result_unknown", 28, "password_verify_transport_timeout", "NET-PWD-001", "密码验证请求超时"),
            ("mfa_verify", "protocol_network_error", 56, "mfa_verify_transport_connection", "NET-MFA-003", "MFA 验证连接中断"),
        )
        for operation, cause_code, curl_code, code, display_code, message in cases:
            with self.subTest(operation=operation, curl_code=curl_code):
                info = classify_task_error(
                    "远端结果待确认", task_type="token_refresh", error_code="request_unknown",
                    result_summary={
                        "outcome": "request_unknown", "cause_code": cause_code,
                        "action_dispatched": True, "mutation_submitted": True,
                        "auth_diagnostics": {
                            "operation": operation, "failure_kind": "transport_error",
                            "curl_error_code": curl_code, "exception_type": "RequestsError",
                        },
                    },
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(code, info["error_code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(message, info["summary"])
                self.assertTrue(info["reconcile_required"])
                self.assertEqual("manual_reconcile", info["next_action"])

    def test_mfa_http_failure_displays_response_status_above_coarse_protocol_error(self):
        info = classify_task_error(
            "远端结果待确认", error_code="request_unknown", result_summary={
                "outcome": "request_unknown", "cause_code": "protocol_network_error",
                "auth_diagnostics": {"operation": "mfa_verify", "failure_kind": "http_error", "http_status": 503},
            },
        )
        self.assertEqual("mfa_verify_http_error", info["code"])
        self.assertEqual("OA-MFA-503", info["display_code"])
        self.assertEqual("MFA 验证请求返回 HTTP 503", info["summary"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_password_401_displays_observed_status_without_inferring_password_rejection(self):
        info = classify_task_error(
            "密码提交结果未知", task_type="token_refresh", stage="login_password",
            error_code="password_verify_http_error", task_status="attention_required",
            result_summary={"outcome": "request_unknown", "cause_code": "password_result_unknown",
                            "auth_diagnostics": {"operation": "password_verify", "failure_kind": "http_error",
                                                 "http_status": 401, "response_observed": True}},
        )
        self.assertEqual("password_verify_http_error", info["code"])
        self.assertEqual("密码验证请求返回 HTTP 401", info["cause_summary"])
        self.assertEqual("login_password", info["stage"])

    def test_auth_error_summary_includes_only_recognized_server_code(self):
        summary = {"cause_code": "password_result_unknown", "auth_diagnostics": {
            "operation": "password_verify", "failure_kind": "http_error", "http_status": 401,
            "auth_error": {"code": "session_expired", "type": "authentication_error"},
        }}
        info = classify_task_error("密码验证失败", task_type="token_refresh", result_summary=summary)
        self.assertEqual("密码验证请求返回 HTTP 401（服务端错误码：session_expired）", info["summary"])
        summary["auth_diagnostics"]["auth_error"]["code"] = "private-secret"
        info = classify_task_error("密码验证失败", task_type="token_refresh", result_summary=summary)
        self.assertNotIn("private-secret", str(info))

    def test_mfa_403_diagnostics_override_incorrect_saved_password_stage(self):
        info = classify_task_error(
            "账号已停用", task_type="token_refresh", stage="login_password",
            error_code="mfa_verify_http_error", task_status="deactivated",
            result_summary={"cause_code": "account_deactivated",
                            "auth_diagnostics": {"operation": "mfa_verify", "failure_kind": "http_error",
                                                 "http_status": 403, "response_observed": True}},
        )
        self.assertEqual("mfa_verify_http_error", info["code"])
        self.assertEqual("MFA 验证请求返回 HTTP 403", info["cause_summary"])
        self.assertEqual("mfa_challenge", info["stage"])

    def test_mfa_stage_projection_is_limited_to_terminal_account_auth_tasks(self):
        summary = {"cause_code": "protocol_network_error", "auth_diagnostics": {
            "operation": "mfa_verify", "failure_kind": "http_error", "http_status": 403}}
        for task_type, status, expected_stage in (
            ("live_check", "failed", "mfa_challenge"),
            ("token_refresh", "running", "login_password"),
            ("registration", "failed", "login_password"),
        ):
            with self.subTest(task_type=task_type, status=status):
                info = classify_task_error("认证失败", task_type=task_type, stage="login_password",
                                           task_status=status, result_summary=summary)
                self.assertEqual(expected_stage, info["stage"])

    def test_password_email_fallback_mfa_failure_uses_nested_operation_stage(self):
        for operation, cause_operation, expected_stage in (
            ("password_email_fallback", "mfa_verify", "mfa_challenge"),
            ("password_email_fallback", "email_otp", "login_password"),
            ("password_verify", "mfa_verify", "login_password"),
        ):
            with self.subTest(operation=operation, cause_operation=cause_operation):
                info = classify_task_error(
                    "密码认证后验证失败", task_type="token_refresh", stage="login_password", task_status="failed",
                    result_summary={"cause_code": "password_rejected_email_fallback_failed",
                                    "auth_diagnostics": {"operation": operation, "cause_operation": cause_operation,
                                                         "cause_failure_kind": "http_error", "http_status": 403}},
                )
                self.assertEqual(expected_stage, info["stage"])


if __name__ == "__main__":
    unittest.main()
