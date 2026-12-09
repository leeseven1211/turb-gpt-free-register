# -*- coding: utf-8 -*-
import re
import unittest
from unittest.mock import patch

from core.operations.error_labels import short_error_label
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

    def test_shared_login_page_exception_has_specific_reason_in_other_task_entries(self):
        for task_type in ("registration", "codex_retry"):
            for message, code in (
                ("认证页面操作超时", "auth_operation_timeout"),
                ("登录上下文缺失，需要重新发起登录", "auth_context_missing"),
            ):
                with self.subTest(task_type=task_type, code=code):
                    info = classify_task_error(
                        f"AuthPageError: {message}", task_type=task_type, stage="login_password",
                        error_code="unknown.unclassified",
                    )
                    self.assertEqual(code, info["code"])
                    self.assertEqual(message, info["summary"])

    def test_local_butler_inventory_empty_is_not_unclassified(self):
        info = classify_task_error(
            "RuntimeError: 所选邮箱来源 email_butler 领取失败: local_email_inventory_empty: 本地 Butler 邮箱库存为空，请先手动导入",
            task_type="registration", stage="email", error_code="unknown.unclassified",
        )
        self.assertEqual("local_email_inventory_empty", info["code"])
        self.assertEqual("本地 Butler 邮箱库存为空", info["summary"])
        self.assertEqual("internal", info["source"])

    def test_extract_original_order_reconciliation_uses_specific_evidence(self):
        for reason, message, expected_code, expected_summary in (
            ("remote_not_found", "原单连续查询返回 HTTP 404，已停止自动续查，待核验", "extract_order_not_found", "提链原单查询连续返回 HTTP 404"),
            ("timeout", "原单自动续查已超过总时限，已停止自动续查，待核验", "extract_order_polling_timeout", "提链原单自动续查达到总时限"),
            ("query_failures", "原单连续查询失败达到上限，已停止自动续查，待核验", "extract_order_query_failures", "提链原单连续查询失败达到上限"),
            ("no_progress", "原单长时间没有有效进展，已停止自动续查，待核验", "extract_order_no_progress", "提链原单长时间没有有效进展"),
        ):
            with self.subTest(reason=reason):
                info = classify_task_error(
                    message, task_type="extract_link", stage="access_token",
                    error_code="access_token_receipt_missing", task_status="attention_required",
                    result_summary={"cause_code": "extract_reconcile_halted", "local_reconcile_reason": reason,
                                    "outcome": "request_unknown", "reconcile_required": True},
                )
                self.assertEqual(expected_code, info["code"])
                self.assertEqual(expected_summary, info["summary"])
                self.assertEqual("remote_sync", info["stage"])
                self.assertTrue(info["reconcile_required"])

        from core.operations.stages import stage_label
        self.assertEqual("原单状态查询", stage_label("remote_sync"))

    def test_extract_provider_failure_surfaces_specific_recorded_cause(self):
        for raw, expected_code, expected_summary in (
            ("平台提链失败：失败阶段：Checkout approval｜上游 result=blocked", "extract_checkout_blocked", "Checkout approval 被阻断，原因未记录"),
            ("平台提链失败：失败阶段：零元优惠校验｜原因：今日应付金额不是 0", "extract_nonzero_amount", "零元优惠校验失败：今日应付金额不是 0"),
            ("平台提链失败：失败阶段：OpenAI Checkout 创建｜上游详情：OpenAI Checkout HTTP 400: Billing country must match request country.", "extract_country_mismatch", "OpenAI Checkout 账单国家与请求国家不一致（HTTP 400）"),
            ("平台提链失败：失败阶段：UPI 支付确认｜原因：支付提供商拒绝", "extract_upi_rejected", "UPI 支付确认被支付提供商拒绝"),
            ("平台提链失败：OpenAI Checkout HTTP 401: token_revoked", "extract_checkout_token_revoked", "OpenAI Checkout OAuth Token 已撤销（HTTP 401）"),
            ("平台提链失败：blocked：支付确认被拦截", "extract_payment_blocked", "支付确认被拦截，原因未记录"),
            ("平台提链失败：优惠未生效", "extract_promotion_not_applied", "优惠未生效，具体原因未记录"),
            ("平台提链失败：任务处理失败", "extract_provider_task_failed", "提链平台任务处理失败，具体原因未记录"),
            ("平台提链失败：支付提交失败，请稍后重试。", "extract_payment_submit_failed", "提链平台报告支付提交失败，具体原因未记录"),
            ("平台提链失败：失败阶段：Sentinel 校验｜原因：网络或上游校验异常", "extract_sentinel_failed", "Sentinel 校验发生网络或上游异常，具体原因未记录"),
            ("平台提链失败：网络连接失败，请稍后重试。", "extract_connection_failed", "提链平台报告网络连接失败"),
            ("平台提链失败：支付授权或审批被阻止", "extract_payment_approval_blocked", "支付授权或审批被阻止，具体原因未记录"),
            ("平台提链失败：checkout create failed: HTTP 400: Our systems have detected unusual activity", "extract_checkout_unusual_activity", "Checkout HTTP 400：上游提示异常活动"),
            ("平台提链失败：支付方式设置流程失败", "extract_payment_method_failed", "支付方式设置流程失败，具体原因未记录"),
            ("平台提链失败：上游结账风控拦截", "extract_checkout_risk_blocked", "平台报告上游结账被风控拦截"),
            ("平台已明确拒绝提链请求：CDK is invalid or unavailable", "extract_cdk_invalid", "提链平台报告 CDK 无效或不可用"),
            ("平台提链失败：token_revoked：access_token 已失效，请更换 token。", "extract_token_revoked", "提链平台报告 access_token 已失效（token_revoked）"),
            ("平台提链失败：请求超时，请稍后重试。", "extract_request_timeout", "提链阶段请求超时，具体位置未记录"),
            ("平台提链失败：Failed to perform, curl: (28) Operation timed out", "extract_request_timeout", "提链阶段请求超时，具体位置未记录"),
            ("平台提链失败：Failed to perform, curl: (35) TLS connect error", "extract_tls_error", "提链阶段 TLS 连接失败"),
            ("平台提链失败：Failed to perform, curl: (60) SSL certificate problem", "extract_certificate_error", "提链阶段 TLS 证书校验失败"),
            ("平台提链失败：任务处理失败：curl: (60) SSL certificate problem", "extract_certificate_error", "提链阶段 TLS 证书校验失败"),
            ("平台提链失败：Stripe confirm 后审批/结果查询阶段失败", "extract_approval_query_failed", "Stripe 确认后的审批或结果查询失败"),
        ):
            with self.subTest(raw=raw):
                info = classify_task_error(
                    raw, task_type="extract_link", stage="extraction", error_code="extract_provider_failed",
                    result_summary={"cause_code": "extract_provider_failed"},
                )
                self.assertEqual(expected_code, info["code"])
                self.assertEqual(expected_summary, info["summary"])
                self.assertEqual("extraction", info["stage"])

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

    def test_extract_categories_do_not_infer_cause_from_generic_http(self):
        for raw in ("平台提链失败：HTTP 401", "平台提链失败：HTTP 400", "平台提链失败：原因未知"):
            with self.subTest(raw=raw):
                info = classify_task_error(raw, task_type="extract_link", stage="extraction",
                                           error_code="extract_provider_failed")
                self.assertEqual("extract_provider_failed", info["code"])

    def test_extract_sync_provider_errors_keep_specific_causes_in_storage_projection(self):
        from core.storage.operations.store import _error_fields

        for raw, code in (
            ("Provider TLS 连接失败（异常类型：SSLError）", "extract_tls_error"),
            ("Provider TLS 证书校验失败（异常类型：SSLError）", "extract_certificate_error"),
            ("Provider 请求超时（异常类型：Timeout）", "extract_request_timeout"),
            ("Provider 域名解析失败（异常类型：ConnectionError）", "extract_provider_dns_error"),
            ("Provider 连接失败（异常类型：ConnectionError）", "extract_provider_connection_error"),
            ("Provider 请求异常（异常类型：ValueError）", "extract_provider_request_error"),
            ("Provider 响应读取异常（异常类型：ValueError）", "extract_provider_response_error"),
            ("Provider 响应状态码无效", "extract_provider_response_error"),
            ("Provider 返回格式无效", "extract_provider_response_error"),
        ):
            with self.subTest(raw=raw):
                info = classify_task_error(raw, task_type="extract_link", stage="remote_sync",
                                           error_code="unknown.unclassified", task_status="failed",
                                           result_summary={"message": "同步状态失败，已保留上次平台结果"})
                self.assertEqual(code, info["code"])
                self.assertEqual("external", info["source"])
                self.assertEqual(("external", code, raw), _error_fields(
                    raw, stage="remote_sync", task_type="extract_link", task_status="failed",
                    result_summary={"message": "同步状态失败，已保留上次平台结果"}))

    def test_provider_tls_transport_error_flows_into_extract_task_classification(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        import wreq
        from core.extract_link.contracts import ProviderError, request

        transport = SimpleNamespace(request=Mock(side_effect=wreq.exceptions.TlsError("private-error")))
        with self.assertRaises(ProviderError) as caught:
            request(transport, "GET", "/status")
        info = classify_task_error(str(caught.exception), task_type="extract_link", stage="remote_sync")
        self.assertEqual("extract_tls_error", info["code"])
        self.assertEqual("external", info["source"])
        self.assertNotIn("private-error", str(caught.exception))

    def test_extract_reconcile_reason_only_overrides_provider_error_when_known(self):
        raw = "Provider TLS 连接失败（异常类型：SSLError）"
        for reason_fields in ({}, {"local_reconcile_reason": None}, {"local_reconcile_reason": "unexpected"}):
            with self.subTest(reason_fields=reason_fields):
                info = classify_task_error(
                    raw, task_type="extract_link",
                    result_summary={"cause_code": "extract_reconcile_halted", **reason_fields},
                )
                self.assertEqual("extract_tls_error", info["code"])
        info = classify_task_error(
            raw, task_type="extract_link",
            result_summary={"cause_code": "extract_reconcile_halted", "local_reconcile_reason": "remote_not_found"},
        )
        self.assertEqual("extract_order_not_found", info["code"])

    def test_butler_cutover_and_report_failures_are_classified(self):
        for code in ("email_cutover_target_invalid", "email_cutover_route_changed", "icloud_result_conflict", "icloud_identity_not_found"):
            with self.subTest(code=code):
                info = classify_task_error(f"Butler 操作失败: {code}")
                self.assertEqual(info["code"], code)
                self.assertNotEqual(info["display_code"], "UNK-000")

    def test_butler_recipient_failures_have_specific_causes_for_raw_and_structured_errors(self):
        codes = ("recipient_contract_unsupported", "recipient_evidence_missing", "recipient_ambiguous",
                 "recipient_mismatch", "mailbox_mismatch", "inbound_code_timeout")
        for code in codes:
            for raw, structured in [(f"Email Butler 严格收件取码失败: {code}: 取码失败", ""), ("收件失败", code)]:
                with self.subTest(code=code, structured=bool(structured)):
                    info = classify_task_error(raw, task_type="registration", error_code=structured)
                    self.assertEqual(info["code"], code)
                    self.assertTrue(info["display_code"].startswith("MAIL-RECIPIENT-"))
                    self.assertNotEqual(info["retryability"], "not_retryable")

    def test_butler_source_failures_are_classified_and_allow_conditional_retry(self):
        for code in ("source_untrusted", "source_authentication_failed"):
            for raw, structured in [(f"Email Butler 入站取码失败: {code}", ""), ("来源核验失败", code)]:
                with self.subTest(code=code, structured=bool(structured)):
                    info = classify_task_error(raw, task_type="registration", error_code=structured)
                    self.assertEqual(info["code"], code)
                    self.assertTrue(info["display_code"].startswith("MAIL-"))
                    self.assertEqual(info["retryability"], "conditional")

    def test_unsupported_mailbox_scan_connector_has_specific_retryable_cause(self):
        info = classify_task_error("原收件配置不支持扫描", task_type="deactivation_mail",
            error_code="email_scan_connector_unsupported")
        self.assertEqual(info["code"], "email_scan_connector_unsupported")
        self.assertEqual(info["display_code"], "MAIL-SCAN-001")
        self.assertEqual(info["retryability"], "conditional")

    def test_subaddress_inventory_shortage_is_specific_and_retryable(self):
        for task_type in ('registration', 'email_change'):
            info = classify_task_error(
                '所选邮箱领取失败: email_derivation_inventory_empty: 子地址库存不足，请先生成子邮箱',
                task_type=task_type, error_code='unknown.unclassified')
            self.assertEqual(info['code'], 'email_derivation_inventory_empty')
            self.assertEqual(info['display_code'], 'MAIL-STOCK-001')
            self.assertEqual(info['retryability'], 'retryable')
            self.assertEqual(info['next_action'], 'generate_email_inventory')

    def test_subaddress_structured_causes_are_all_classified(self):
        for code in ('email_derivation_inventory_empty', 'email_derivation_identity_conflict',
                     'email_derivation_source_unsupported', 'email_derivation_profile_unavailable',
                     'email_derivation_capacity_exhausted', 'email_derivation_request_conflict',
                     'email_derivation_source_disabled', 'email_derivation_parent_unavailable',
                     'email_derivation_address_invalid', 'email_derivation_address_collision'):
            with self.subTest(code=code):
                info = classify_task_error('子地址操作失败', error_code=code)
                self.assertEqual(info['code'], code)
                self.assertNotEqual(info['display_code'], 'UNK-000')

    def test_short_lived_mailbox_errors_do_not_offer_verification_resume(self):
        for code in ('email_resource_expired', 'email_resource_expiry_invalid', 'email_resource_read_failed'):
            with self.subTest(code=code):
                info = classify_task_error('邮箱读取失败', stage='email_verification',
                                           task_type='registration', error_code=code)
                self.assertEqual(info['code'], code)
                self.assertTrue(info['display_code'].startswith('MAIL-RESOURCE-'))
                self.assertNotEqual(info['next_action'], 'resume_email_verification')

    def test_invalid_mailbox_keeps_specific_cause_in_registration_and_account_tasks(self):
        from core.operations.diagnostics import get_reason
        from core.registration.service import _registration_request_unknown_facts

        diagnostics = {"operation": "mailbox_wait", "failure_kind": "mailbox_error",
                       "mailbox_error_code": "email_resource_invalid", "otp_received": False,
                       "exception_type": "GenericApiMailError"}
        facts = _registration_request_unknown_facts({
            "cause_code": "email_resource_invalid", "outcome": "request_unknown",
            "registration_diagnostics": diagnostics,
        })
        self.assertEqual("email_resource_invalid", facts.get("cause_code"))
        self.assertEqual(diagnostics, facts.get("registration_diagnostics"))
        for task_type in ("registration", "registration_resume", "token_refresh", "password_setup"):
            with self.subTest(task_type=task_type):
                info = classify_task_error("邮箱读取失败", stage="email_verification", task_type=task_type,
                                           error_code="email_resource_invalid")
                self.assertEqual("email_resource_invalid", info["code"])
                self.assertEqual("MAIL-RESOURCE-004", info["display_code"])
                self.assertEqual("邮箱失效：邮箱不存在或已撤销", info["summary"])
                self.assertEqual("inspect_email_resource", info["next_action"])
                self.assertEqual("conditional", info["retryability"])
        self.assertEqual("resource", get_reason("email_resource_invalid").category)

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

    def test_remail_inventory_shortage_is_displayed_before_coarse_http_failure(self):
        for task_type, message in (
            ("registration", "RuntimeError: 所选邮箱来源 remail 领取失败: Remail 库存不足 (HTTP 422)"),
            ("registration", "registration_failed: RuntimeError: Remail 库存不足 (HTTP 422)"),
            ("email_change", "邮箱换绑失败: Remail 库存不足 (HTTP 422)"),
        ):
            with self.subTest(task_type=task_type, message=message):
                info = classify_task_error(message, task_type=task_type, error_code="unknown.unclassified")
                self.assertEqual(info["code"], "external.email")
                self.assertEqual(info["summary"], "库存不足")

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

    def test_at_otp_butler_causes_keep_the_driver_code_and_receipt_state(self):
        cases = (
            ("inbound_code_timeout", "no_mail", 408, "MAIL-OTP-002", "未收到新的验证码邮件"),
            ("source_authentication_failed", "mailbox_error", 408, "MAIL-SOURCE-002", "验证码邮件的 OpenAI 来源认证失败或矛盾"),
            ("source_untrusted", "mailbox_error", 408, "MAIL-SOURCE-001", "验证码邮件缺少可信 OpenAI 来源证据"),
            ("recipient_ambiguous", "mailbox_error", 408, "MAIL-RECIPIENT-003", "验证码邮件存在同母地址收件歧义"),
            ("recipient_mismatch", "mailbox_error", 408, "MAIL-RECIPIENT-004", "验证码邮件的完整收件地址不匹配"),
            ("mailbox_mismatch", "mailbox_error", 408, "MAIL-RECIPIENT-005", "验证码邮件的最终收件箱不匹配或未配置"),
            ("invalid_key", "mailbox_error", 401, "MAIL-BUTLER-AUTH-001", "Email Butler API Key 校验失败"),
            ("service_not_authorized", "mailbox_error", 403, "MAIL-BUTLER-AUTH-002", "Email Butler 客户端无权使用 OpenAI 服务"),
            ("inbound_storage_error", "mailbox_error", 502, "MAIL-BUTLER-STORAGE-001", "Email Butler 入站存储查询失败"),
            ("inbound_request_failed", "mailbox_error", None, "MAIL-BUTLER-REQUEST-001", "Email Butler 入站取码请求失败"),
        )
        for mailbox_code, kind, status, display, message in cases:
            with self.subTest(mailbox_code=mailbox_code):
                summary = {
                    "cause_code": "email_otp_failed", "outcome": "request_unknown",
                    "auth_diagnostics": {"operation": "email_otp", "failure_kind": kind,
                                         "mailbox_error_code": mailbox_code, "http_status": status,
                                         "exception_type": "EmailButlerClientError"},
                }
                info = classify_task_error(
                    "email_otp_failed", task_type="token_refresh", error_code="email_otp_failed",
                    result_summary=summary, task_status="attention_required",
                )
                self.assertEqual("email_otp_failed", info["code"])
                self.assertEqual("email_otp_failed", info["error_code"])
                self.assertEqual(display, info["display_code"])
                self.assertEqual(message, info["summary"])
                self.assertTrue(info["reconcile_required"])
                self.assertEqual("manual_reconcile", info["next_action"])
                self.assertEqual("request_unknown", summary["outcome"])
                self.assertEqual(mailbox_code, summary["auth_diagnostics"]["mailbox_error_code"])

    def test_historical_roxy_no_mail_uses_exact_saved_receipt_without_rewriting_summary(self):
        message = ("Roxy EmailButlerClientError: inbound_code_timeout: "
                   "等待 Email Butler 验证码超时；尚未收到当前时间窗口内的验证码")
        summary = {"cause_code": "email_otp_failed", "auth_diagnostics": {
            "operation": "roxy_email_otp", "failure_kind": "runtime_exception",
            "exception_type": "EmailButlerClientError"}}
        info = classify_task_error(message, task_type="token_refresh", error_code="email_otp_failed",
                                   result_summary=summary)
        self.assertEqual("MAIL-OTP-002", info["display_code"])
        self.assertEqual("未收到新的验证码邮件", info["summary"])
        self.assertEqual("runtime_exception", summary["auth_diagnostics"]["failure_kind"])
        self.assertNotIn("mailbox_error_code", summary["auth_diagnostics"])
        for changed in (
            {"http_status": 503}, {"mailbox_error_code": "source_authentication_failed"},
            {"operation": "email_otp"}, {"exception_type": "RuntimeError"},
        ):
            with self.subTest(changed=changed):
                candidate = {**summary, "auth_diagnostics": {**summary["auth_diagnostics"], **changed}}
                actual = classify_task_error(message, task_type="token_refresh", error_code="email_otp_failed",
                                             result_summary=candidate)
                self.assertNotEqual("MAIL-OTP-002", actual["display_code"])
        for secondary, expected in (
            ({"operation": "email_otp", "failure_kind": "mailbox_error",
              "mailbox_error_code": "source_authentication_failed"}, "MAIL-SOURCE-002"),
            ({"operation": "email_otp", "failure_kind": "http_error", "http_status": 503}, "MAIL-OTP-HTTP-503"),
        ):
            with self.subTest(secondary=secondary):
                actual = classify_task_error(message, task_type="token_refresh", error_code="email_otp_failed",
                    result_summary={**summary, "cause_diagnostics": secondary})
                self.assertEqual(expected, actual["display_code"])

    def test_at_otp_no_mail_does_not_hide_a_butler_service_failure(self):
        for status, expected in ((None, "MAIL-OTP-002"), (408, "MAIL-OTP-002"),
                                 (503, "MAIL-OTP-READ"), (524, "MAIL-OTP-READ"),
                                 (True, "MAIL-OTP-READ")):
            with self.subTest(status=status):
                info = classify_task_error("email_otp_failed", task_type="token_refresh", result_summary={
                    "cause_code": "email_otp_failed", "auth_diagnostics": {
                        "operation": "email_otp", "failure_kind": "no_mail",
                        "mailbox_error_code": "inbound_code_timeout", "http_status": status,
                        "exception_type": "EmailButlerClientError", "transport_exception_type": "ReadTimeout",
                    },
                })
                self.assertEqual(expected, info["display_code"])
                self.assertEqual("email_otp_failed", info["code"])
        source = classify_task_error("email_otp_failed", task_type="token_refresh", result_summary={
            "cause_code": "email_otp_failed", "auth_diagnostics": {
                "operation": "email_otp", "failure_kind": "no_mail", "http_status": 408,
                "mailbox_error_code": "source_authentication_failed",
            },
        })
        self.assertEqual("MAIL-SOURCE-002", source["display_code"])

    def test_at_otp_transport_keeps_mailbox_send_and_validate_requests_distinct(self):
        for operation, prefix, label in (
            ("email_otp", "NET-MAILBOX", "验证码收件服务请求"),
            ("email_otp_send", "NET-OTP-SEND", "OpenAI 验证码发送请求"),
            ("email_otp_validate", "NET-OTP-VALIDATE", "OpenAI 验证码提交请求"),
        ):
            for detail, suffix, message in (
                ({"exception_type": "ConnectionError"}, "003", "连接中断"),
                ({"exception_type": "EmailButlerClientError", "transport_exception_type": "ReadTimeout"}, "001", "超时"),
                ({"exception_type": "EmailButlerClientError", "transport_exception_type": "SSLError"}, "002", " TLS 握手失败"),
                ({"curl_error_code": 60, "exception_type": "ConnectionError"}, "004", " TLS 证书校验失败"),
                ({"curl_error_code": 97}, "097", "代理隧道连接失败"),
                ({"curl_error_code": True, "exception_type": ["ConnectionError"]}, "000", "失败"),
            ):
                with self.subTest(operation=operation, detail=detail):
                    info = classify_task_error("email_otp_failed", task_type="token_refresh", result_summary={
                        "cause_code": "email_otp_failed", "auth_diagnostics": {
                            "operation": operation, "failure_kind": "transport_error", **detail,
                        },
                    })
                    self.assertEqual("email_otp_failed", info["code"])
                    self.assertEqual(f"{prefix}-{suffix}", info["display_code"])
                    self.assertEqual(label + message, info["summary"])

    def test_at_otp_transport_requires_a_confirmed_failure_kind(self):
        for kind, expected in (("otp_error", "MAIL-OTP-001"), ("mailbox_error", "MAIL-OTP-READ")):
            with self.subTest(kind=kind):
                info = classify_task_error("email_otp_failed", task_type="token_refresh", result_summary={
                    "cause_code": "email_otp_failed", "auth_diagnostics": {
                        "operation": "email_otp", "failure_kind": kind,
                        "exception_type": "ConnectionError", "transport_exception_type": "ReadTimeout",
                        "curl_error_code": 56,
                    },
                })
                self.assertEqual(expected, info["display_code"])
                self.assertNotIn("发送", info["summary"])
        for diagnostics in (
            {"operation": "email_otp", "exception_type": "ConnectionError"},
            {"failure_kind": "transport_error", "exception_type": "ConnectionError"},
            {"operation": "password_verify", "mailbox_error_code": "source_authentication_failed"},
        ):
            with self.subTest(diagnostics=diagnostics):
                info = classify_task_error("email_otp_failed", task_type="token_refresh", result_summary={
                    "cause_code": "email_otp_failed", "auth_diagnostics": diagnostics,
                })
                self.assertEqual("MAIL-OTP-001", info["display_code"])

    def test_at_initial_send_and_v3_validate_failures_keep_their_business_codes(self):
        cases = (
            ("email_otp_send_failed", "email_otp_send", "transport_error", {"exception_type": "ConnectionRefusedError"},
             "NET-OTP-SEND-007", "OpenAI 验证码发送请求连接建立失败"),
            ("email_otp_send_failed", "email_otp_send", "transport_error", {"exception_type": "ProxyConnectionError"},
             "NET-OTP-SEND-097", "OpenAI 验证码发送请求代理隧道连接失败"),
            ("email_otp_validate_failed", "email_otp_validate", "transport_error", {"exception_type": "BrokenPipeError"},
             "NET-OTP-VALIDATE-055", "OpenAI 验证码提交请求发送中断"),
            ("email_otp_validate_failed", "email_otp_validate", "http_error", {"http_status": 400},
             "OA-OTP-VALIDATE-400", "OpenAI 验证码提交请求返回 HTTP 400"),
            ("protocol_network_error", "email_otp_validate", "http_error", {"http_status": 503},
             "OA-OTP-VALIDATE-503", "OpenAI 验证码提交请求返回 HTTP 503"),
            ("email_otp_send_failed", "email_otp_send", "http_error", {"http_status": 429},
             "OA-OTP-SEND-429", "OpenAI 验证码发送请求返回 HTTP 429"),
            ("email_otp_send_failed", "email_otp_send", "rejected", {"http_status": 403},
             "MAIL-SEND-002", "验证码发送请求被拒绝"),
            ("email_otp_send_failed", "email_otp_send", "unconfirmed", {},
             "MAIL-SEND-003", "验证码发送请求缺少有效发码回执"),
        )
        for code, operation, kind, extra, display, message in cases:
            with self.subTest(code=code, operation=operation, kind=kind):
                info = classify_task_error(code, task_type="token_refresh", error_code=code, result_summary={
                    "cause_code": code, "auth_diagnostics": {
                        "operation": operation, "failure_kind": kind, **extra,
                    },
                })
                self.assertEqual(code, info["code"])
                self.assertEqual(code, info["error_code"])
                self.assertEqual(display, info["display_code"])
                self.assertEqual(message, info["summary"])

        for code, operation in (("password_rejected", "email_otp_send"),
                                ("protocol_network_error", "workspace_select")):
            with self.subTest(code=code, operation=operation):
                info = classify_task_error(code, task_type="token_refresh", result_summary={
                    "cause_code": code, "auth_diagnostics": {
                        "operation": operation, "failure_kind": "transport_error", "exception_type": "ConnectionError",
                    },
                })
                self.assertEqual(code, info["code"])
                self.assertFalse(info["display_code"].startswith("NET-OTP-"))

    def test_at_otp_fallback_uses_one_diagnostic_request_without_replacing_the_driver_code(self):
        for key in ("auth_diagnostics", "cause_diagnostics"):
            for cause_operation, kind, extra, expected in (
                ("email_otp", "mailbox_error", {"mailbox_error_code": "source_untrusted"}, "MAIL-SOURCE-001"),
                ("email_otp_send", "transport_error", {"exception_type": "ConnectionError"}, "NET-OTP-SEND-003"),
            ):
                with self.subTest(key=key, cause_operation=cause_operation):
                    info = classify_task_error("email_otp_failed", task_type="token_refresh", result_summary={
                        "cause_code": "email_otp_failed", key: {
                            "operation": "password_email_fallback", "failure_kind": "fallback_failed",
                            "cause_operation": cause_operation, "cause_failure_kind": kind, **extra,
                        },
                    })
                    self.assertEqual("email_otp_failed", info["code"])
                    self.assertEqual(expected, info["display_code"])

    def test_at_otp_unknown_mailbox_code_is_not_exposed_or_guessed(self):
        info = classify_task_error("email_otp_failed", task_type="token_refresh", result_summary={
            "cause_code": "email_otp_failed", "auth_diagnostics": {
                "operation": "email_otp", "failure_kind": "mailbox_error",
                "mailbox_error_code": "private@example.test", "http_status": 401,
            },
        })
        self.assertEqual("MAIL-OTP-READ", info["display_code"])
        self.assertNotIn("private@example.test", str(info))
        self.assertNotIn("Key", info["summary"])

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

    def test_roxy_login_failure_causes_have_specific_display_codes(self):
        cases = (
            ("roxy_login_page_not_ready", "ROXY-REFRESH-007", "Roxy 登录页未就绪，邮箱入口未出现"),
            ("roxy_login_page_timeout", "ROXY-REFRESH-008", "Roxy 登录页未就绪，登录预检请求超时"),
            ("roxy_login_preflight_timeout", "ROXY-REFRESH-009", "Roxy 登录预检请求超时"),
            ("roxy_login_preflight_failed", "ROXY-REFRESH-010", "Roxy 登录预检请求失败"),
            ("password_entry_navigation_failed", "ROXY-REFRESH-011", "页面提供的密码入口未能进入有效密码表单"),
            ("profile_completion_required", "ROXY-REFRESH-012", "密码步骤已推进，服务端要求补全账号资料"),
        )
        for code, display_code, message in cases:
            with self.subTest(code=code):
                info = classify_task_error(
                    "Roxy 浏览器登录未完成", task_type="token_refresh", stage="authenticate",
                    error_code=code, result_summary={"cause_code": code},
                )
                self.assertEqual(code, info["code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(message, info["summary"])

    def test_historical_roxy_login_page_timeout_keeps_existing_receipt_state(self):
        for fallback in (
            "{'ok': False, 'reason': 'nextauth_budget_exhausted', 'stage': 'timeout', 'not_dispatched': True}",
            '{"ok": false, "reason": "nextauth_budget_exhausted", "stage": "timeout", "not_dispatched": true}',
        ):
            with self.subTest(fallback=fallback):
                summary = {"cause_code": "roxy_login_failed", "outcome": "request_unknown"}
                info = classify_task_error(
                    f"Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败：{fallback}",
                    task_type="token_refresh", stage="authenticate", error_code="roxy_login_failed",
                    task_status="attention_required", result_summary=summary,
                )
                self.assertEqual("roxy_login_page_timeout", info["code"])
                self.assertEqual("ROXY-REFRESH-008", info["display_code"])
                self.assertEqual("Roxy 登录页未就绪，登录预检请求超时", info["summary"])
                self.assertTrue(info["reconcile_required"])
                self.assertEqual("manual_only", info["retryability"])
                self.assertEqual("manual_reconcile", info["next_action"])
                self.assertEqual({"cause_code": "roxy_login_failed", "outcome": "request_unknown"}, summary)

    def test_historical_roxy_login_preflight_failure_requires_recorded_evidence(self):
        cases = (
            ("找不到邮箱输入框/邮箱入口（未使用文字识别），state={}", "roxy_login_page_not_ready"),
            (
                "浏览器 NextAuth 登录导航失败: {'ok': False, 'stage': 'timeout', "
                "'reason': 'nextauth_budget_exhausted', 'not_dispatched': True}",
                "roxy_login_preflight_timeout",
            ),
            (
                "邮箱入口未挂载且 NextAuth 兜底失败：{'ok': False, 'stage': 'csrf', "
                "'status': 503, 'error_type': 'csrf_http', 'not_dispatched': True}",
                "roxy_login_preflight_failed",
            ),
        )
        for message, code in cases:
            with self.subTest(code=code):
                info = classify_task_error(
                    f"Roxy RuntimeError: {message}", task_type="token_refresh", stage="authenticate",
                    error_code="roxy_login_failed", result_summary={"cause_code": "roxy_login_failed"},
                )
                self.assertEqual(code, info["code"])
                self.assertNotIn("登录挑战", info["summary"])

    def test_roxy_login_failure_without_challenge_evidence_uses_neutral_title(self):
        info = classify_task_error(
            "Roxy RuntimeError: 已有账号登录挑战未完成：state=unknown",
            task_type="token_refresh", stage="authenticate", error_code="roxy_login_failed",
            result_summary={"cause_code": "roxy_login_failed"},
        )
        self.assertEqual("roxy_login_failed", info["code"])
        self.assertEqual("ROXY-REFRESH-004", info["display_code"])
        self.assertEqual("Roxy 登录未完成", info["summary"])

    def test_roxy_nextauth_timeout_after_possible_submission_is_not_preflight_timeout(self):
        for dispatch_fact in ("", ", 'not_dispatched': False"):
            with self.subTest(dispatch_fact=dispatch_fact):
                info = classify_task_error(
                    "Roxy RuntimeError: 浏览器 NextAuth 登录导航失败: "
                    "{'ok': False, 'stage': 'timeout', 'reason': 'nextauth_budget_exhausted'"
                    f"{dispatch_fact}}}",
                    task_type="token_refresh", stage="authenticate", error_code="roxy_login_failed",
                    result_summary={"cause_code": "roxy_login_failed"},
                )
                self.assertEqual("roxy_login_failed", info["code"])
                self.assertEqual("Roxy 登录未完成", info["summary"])

    def test_roxy_login_page_text_does_not_override_explicit_proxy_tunnel_cause(self):
        info = classify_task_error(
            "Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败："
            "{'ok': False, 'reason': 'nextauth_budget_exhausted', "
            "'stage': 'timeout', 'not_dispatched': True}",
            task_type="token_refresh", stage="authenticate", error_code="roxy_proxy_tunnel_failed",
            result_summary={},
        )
        self.assertEqual("roxy_proxy_tunnel_failed", info["code"])
        self.assertEqual("NET-ROXY-001", info["display_code"])
        self.assertEqual("Roxy 代理隧道连接失败", info["summary"])

    def test_roxy_login_page_text_does_not_override_structured_password_http_cause(self):
        info = classify_task_error(
            "Roxy RuntimeError: 邮箱入口未挂载且 NextAuth 兜底失败："
            "{'ok': False, 'reason': 'nextauth_budget_exhausted', "
            "'stage': 'timeout', 'not_dispatched': True}",
            task_type="token_refresh", stage="authenticate", error_code="roxy_login_failed",
            result_summary={
                "cause_code": "roxy_login_failed",
                "auth_diagnostics": {"operation": "password_verify", "failure_kind": "http_error", "http_status": 401},
            },
        )
        self.assertEqual("password_verify_http_error", info["code"])
        self.assertEqual("OA-PWD-401", info["display_code"])
        self.assertEqual("密码验证请求返回 HTTP 401", info["summary"])

    def test_roxy_nextauth_origin_mismatch_is_not_preflight_failure(self):
        info = classify_task_error(
            "Roxy RuntimeError: 浏览器 NextAuth 登录导航失败: "
            "{'ok': False, 'reason': 'not_on_chatgpt', 'not_dispatched': True}",
            task_type="token_refresh", stage="authenticate", error_code="roxy_login_failed",
            result_summary={"cause_code": "roxy_login_failed"},
        )
        self.assertEqual("roxy_login_failed", info["code"])
        self.assertEqual("ROXY-REFRESH-004", info["display_code"])
        self.assertEqual("Roxy 登录未完成", info["summary"])

    def test_roxy_nextauth_signin_budget_exhausted_after_csrf_is_not_preflight_timeout(self):
        info = classify_task_error(
            "Roxy RuntimeError: 浏览器 NextAuth 登录导航失败: "
            "{'ok': False, 'reason': 'nextauth_budget_exhausted', 'not_dispatched': True}",
            task_type="token_refresh", stage="authenticate", error_code="roxy_login_failed",
            result_summary={"cause_code": "roxy_login_failed"},
        )
        self.assertEqual("roxy_login_failed", info["code"])
        self.assertEqual("ROXY-REFRESH-004", info["display_code"])
        self.assertEqual("Roxy 登录未完成", info["summary"])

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

    def test_proxy_pool_wait_and_reuse_exhaustion_show_specific_reasons(self):
        for message, expected in (
            ("ProxyPoolTimeout: 代理池暂时没有符合要求的可用线路，领取等待超时", "等待可用线路超时"),
            ("ProxyPoolTimeout: 当前线路已达到查询次数上限，等待其他可用线路", "IP 查询次数已用尽，等待换线超时"),
            ("RuntimeError: 1024Proxy 获取失败：上游超时", "代理获取失败"),
        ):
            with self.subTest(message=message):
                info = classify_task_error(message, task_type="plan_check", stage="network")
                self.assertEqual("external.proxy", info["code"])
                self.assertEqual(expected, info["summary"])

    def test_proxy_failure_is_external(self):
        info = classify_task_error("RuntimeError: 1024Proxy 获取失败：上游超时")
        self.assertEqual(info["code"], "external.proxy")
        self.assertEqual(info["error_code"], "external.proxy")
        self.assertEqual(info["stage"], "unknown")
        self.assertEqual(info["retryability"], "retryable")
        self.assertEqual(info["remote_state_impact"], "not_started_or_unknown")
        self.assertEqual(info["next_action"], "retry_with_new_proxy")
        self.assertEqual(info["source_label"], "外部错误")
        self.assertNotIn("RuntimeError:", info["summary"])

    def test_unexpected_page_is_workflow_error(self):
        info = classify_task_error("RuntimeError: 邮箱提交后未识别到密码或验证码分支")
        self.assertEqual(info["code"], "workflow.page_state")
        self.assertEqual(info["kind_label"], "页面状态不符合预期")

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

    def test_imap_otp_timeout_is_email_service_error(self):
        info = classify_task_error("Gmail IMAP 等待验证码超时；尚未收到新的 OpenAI 验证码邮件")
        self.assertEqual(info["code"], "external.email")

    def test_chatgpt_session_timeout_is_openai_error(self):
        info = classify_task_error("等待 /api/auth/session accessToken 超时")
        self.assertEqual(info["code"], "external.openai")

    def test_password_submit_unknown_is_manual_reconcile(self):
        info = classify_task_error(
            "request_unknown: _PasswordTransitionTimeout: 密码提交后页面报告账号创建失败，远端结果待确认",
            stage="login_password",
        )
        self.assertEqual(info["code"], "password_result_unknown")
        self.assertEqual(info["retryability"], "manual_only")
        self.assertEqual(info["next_action"], "manual_reconcile")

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

    def test_old_account_task_known_errors_no_longer_show_unknown(self):
        cases = (
            ("WebUI 重启导致任务中断，请重新执行", "token_refresh", "SYS-002"),
            ("账号已删除或提链状态已被重置", "extract_link", "ACCT-002"),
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

    def test_extract_create_explicit_rejection_uses_exact_safe_message(self):
        for message in (
            "提链创建请求被远端拒绝（HTTP 403）",
            "ExtractCreateRejected: 提链创建请求被远端拒绝（HTTP 403）",
        ):
            with self.subTest(message=message):
                info = classify_task_error(message, task_type="extract_link")
                self.assertEqual("external.extract_link.rejected", info["code"])
                self.assertEqual("LINK-HTTP-403", info["display_code"])
                self.assertEqual("提链创建请求被远端拒绝（HTTP 403）", info["summary"])
        self.assertEqual(
            "extract_link_failure_diagnostics_missing",
            classify_task_error("提链创建请求 HTTP 403", task_type="extract_link")["code"],
        )

    def test_confirmed_provider_failure_has_specific_error_without_reconciliation(self):
        info = classify_task_error(
            "平台提链失败：必须隐藏的远端细项", stage="extraction", task_type="extract_link",
            error_code="extract_provider_failed", task_status="failed",
            result_summary={
                "cause_code": "extract_provider_failed", "remote_result_state": "failed",
                "remote_terminal_failure": True,
            },
        )
        self.assertEqual("extract_provider_failed", info["code"])
        self.assertEqual("extract_provider_failed", info["error_code"])
        self.assertEqual("LINK-FAILED", info["display_code"])
        self.assertEqual("平台提链失败", info["summary"])
        self.assertEqual("extraction", info["stage"])
        self.assertEqual("external", info["source"])
        self.assertNotIn("reconcile_required", info)
        self.assertNotEqual("manual_reconcile", info["next_action"])

    def test_provider_failure_error_code_is_readable_without_summary(self):
        info = classify_task_error(
            "远端细项未保存", task_type="extract_link", error_code="extract_provider_failed",
        )
        self.assertEqual("extract_provider_failed", info["code"])
        self.assertEqual("LINK-FAILED", info["display_code"])
        self.assertEqual("平台提链失败", info["summary"])

    def test_historical_provider_failure_keeps_existing_reconciliation(self):
        info = classify_task_error(
            "平台提链失败", task_type="extract_link", stage="payment",
            error_code="extract_link_receipt_missing", task_status="attention_required",
            result_summary={"outcome": "request_unknown", "reconcile_required": True},
        )
        self.assertEqual("extract_provider_failed", info["code"])
        self.assertEqual("extract_provider_failed", info["error_code"])
        self.assertEqual("extract_link_receipt_missing", info["original_error_code"])
        self.assertEqual("LINK-FAILED", info["display_code"])
        self.assertEqual("平台提链失败", info["summary"])
        self.assertTrue(info["reconcile_required"])
        self.assertEqual("manual_reconcile", info["next_action"])

    def test_historical_provider_failure_only_matches_exact_extract_task_message(self):
        for message, task_type in (
            ("平台提链失败", "registration"),
            ("平台提链失败原因未确认", "extract_link"),
        ):
            with self.subTest(message=message, task_type=task_type):
                info = classify_task_error(message, task_type=task_type)
                self.assertEqual(f"{task_type}_failure_diagnostics_missing", info["code"])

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

    def test_extract_link_unknown_keeps_outcome_and_shows_safe_response_failure(self):
        cases = (
            ("extract_create_invalid_json", "OA-EXTRACT-001", "提链创建响应无法解析"),
            ("extract_create_missing_job_id", "OA-EXTRACT-002", "提链创建响应缺少任务 ID"),
            ("extract_create_transport_error", "NET-EXTRACT-001", "提链创建网络请求中断"),
        )
        for cause_code, display_code, cause_summary in cases:
            with self.subTest(cause_code=cause_code):
                info = classify_task_error(
                    "提链结果待核验", task_type="extract_link", error_code="request_unknown",
                    result_summary={"outcome": "request_unknown", "cause_code": cause_code},
                )
                self.assertEqual(cause_code, info["error_code"])
                self.assertEqual(display_code, info["display_code"])
                self.assertEqual(display_code, info["cause_display_code"])
                self.assertEqual(cause_summary, info["cause_summary"])
        http = classify_task_error(
            "提链结果待核验", task_type="extract_link", error_code="request_unknown",
            result_summary={
                "outcome": "request_unknown", "cause_code": "extract_create_http_unknown",
                "cause_diagnostics": {"http_status": 400},
            },
        )
        self.assertEqual("OA-EXTRACT-HTTP", http["cause_display_code"])
        self.assertEqual("提链创建请求返回 HTTP 400", http["cause_summary"])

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


class CodexPhoneFailureProjectionTests(unittest.TestCase):
    def test_phone_failure_precedes_generic_auth_diagnostics_and_keeps_safe_server_detail(self):
        original = {
            "cause_code": "codex_phone_verification_failed",
            "auth_diagnostics": {
                "operation": "phone_send", "failure_kind": "session_conflict", "http_status": 409,
                "server_code": "invalid_state",
                "server_message": "The authentication flow is not in a valid state.",
                "response_body": "synthetic-private-body",
            },
            "cause_diagnostics": {"operation": "password_verify", "http_status": 401},
        }
        info = classify_task_error(
            "手机验证失败", stage="complete", task_type="codex_retry", task_status="failed",
            result_summary=original,
        )

        self.assertEqual("codex_phone_verification_failed", info["code"])
        self.assertEqual("OA-PHONE-SEND-409", info["display_code"])
        self.assertEqual("phone_otp", info["stage"])
        self.assertIn("invalid_state", info["cause_summary"])
        self.assertIn("The authentication flow is not in a valid state.", info["cause_summary"])
        self.assertNotIn("synthetic-private-", str(info))
        self.assertNotIn("reconcile_required", info)
        self.assertEqual("synthetic-private-body", original["auth_diagnostics"]["response_body"])

    def test_phone_validate_stage_and_unknown_receipt_keep_explicit_failure(self):
        info = classify_task_error(
            "远端结果待确认", stage="complete", task_type="codex_retry", task_status="attention_required",
            result_summary={
                "cause_code": "codex_phone_verification_failed", "outcome": "request_unknown",
                "auth_diagnostics": {
                    "operation": "phone_validate", "failure_kind": "server_error", "http_status": 503,
                },
            },
        )
        self.assertEqual("OA-PHONE-VALIDATE-503", info["display_code"])
        self.assertEqual("phone_otp", info["stage"])
        self.assertTrue(info["reconcile_required"])
        self.assertEqual("manual_only", info["retryability"])
        self.assertEqual("unknown", info["remote_state_impact"])

    def test_historical_exhaustion_only_projects_recorded_retry_fact(self):
        for raw in ("手机号验证重试5次仍失败", "手机号验证重试 5 次仍失败"):
            info = classify_task_error(raw, task_type="codex_retry", task_status="failed")
            self.assertEqual("OA-PHONE-RETRY-EXHAUSTED", info["display_code"])
            self.assertEqual("手机验证重试耗尽（历史响应详情未保留）", info["summary"])
            self.assertNotIn("409", str(info))
            self.assertNotIn("session_conflict", str(info))
        unrelated = classify_task_error("手机号验证重试5次仍失败", task_type="registration", task_status="failed")
        self.assertNotEqual("OA-PHONE-RETRY-EXHAUSTED", unrelated["display_code"])
        structured = classify_task_error(
            "手机号验证重试5次仍失败", task_type="codex_retry", task_status="failed",
            result_summary={
                "cause_code": "codex_phone_verification_failed",
                "auth_diagnostics": {
                    "operation": "phone_send", "failure_kind": "session_conflict", "http_status": 409,
                },
            },
        )
        self.assertEqual("OA-PHONE-SEND-409", structured["display_code"])

    def test_historical_provider_exhaustion_reads_real_legacy_wrappers(self):
        real_error = "RuntimeError: [Codex] 手机号验证重试 10 次仍失败（provider=grizzly）"
        for raw in (
            real_error,
            "RuntimeError: [Codex] 手机号验证重试 10 次仍失败（provider=l）",
            "RuntimeError: [Codex] 手机号验证重试 10 次仍失败（provider=h）",
            "RuntimeError: 手机号验证重试 10 次仍失败",
            "[Codex] 手机号验证重试 10 次仍失败",
        ):
            with self.subTest(raw=raw):
                info = classify_task_error(
                    raw, task_type="codex_retry", task_status="failed", error_code="external.openai",
                )
                self.assertEqual("OA-PHONE-RETRY-EXHAUSTED", info["display_code"])
                self.assertEqual("手机验证重试耗尽（历史响应详情未保留）", info["summary"])
                self.assertNotIn("409", str(info))
                self.assertNotIn("session_conflict", str(info))
        for raw in (
            "RuntimeError: [Codex] 手机号验证重试 10 次仍失败（provider=unknown）",
            real_error + "，号码无效",
        ):
            info = classify_task_error(raw, task_type="codex_retry", task_status="failed")
            self.assertNotEqual("OA-PHONE-RETRY-EXHAUSTED", info["display_code"])
        structured = classify_task_error(
            real_error, task_type="codex_retry", task_status="failed", result_summary={
                "cause_code": "codex_phone_verification_failed",
                "auth_diagnostics": {
                    "operation": "phone_send", "failure_kind": "session_conflict", "http_status": 409,
                },
            },
        )
        self.assertEqual("OA-PHONE-SEND-409", structured["display_code"])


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
        for task_type in ("extract_link", "plan_check", "live_check"):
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
            task_type="extract_link",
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
