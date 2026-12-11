"""从持久化原因码和单个请求的证据选择具体原因。"""
from __future__ import annotations

from typing import Any

from .auth_diagnostics import _auth_request_diagnostic_cause
from .cause_catalog import _CAUSE_DETAILS
from .mailbox import _OTP_PAGE_NETWORK_CAUSES
from .registration import (
    REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES,
    registration_diagnostic_cause_code,
    safe_registration_diagnostics,
)
from .sales import _SALES_CONTEXT_ERROR_DETAILS, SALES_ERROR_DETAILS


def _specific_error_cause(summary: dict[str, Any], *, task_type: str = "") -> dict[str, str] | None:
    """从固定原因码和安全诊断选出主错误，不让远端回执状态盖住失败原因。"""
    diagnostic_sources = [value for key in ("auth_diagnostics", "cause_diagnostics")
                          if isinstance(value := summary.get(key), dict)]
    diagnostics = diagnostic_sources[0] if diagnostic_sources else {}
    code = str(summary.get("cause_code") or "").strip()
    if code == "password_reset_cooldown":
        code = "sensitive_action_cooldown"
    if not code:
        setup_code = str(summary.get("error_code") or "").strip()
        if setup_code.startswith("password_setup_") and setup_code in _CAUSE_DETAILS:
            code = setup_code
    task_key = str(task_type or "").strip().lower()
    sales_details = SALES_ERROR_DETAILS
    if task_key in {"sales_sync", "sales_listing"}:
        sales_details = {**_SALES_CONTEXT_ERROR_DETAILS, **SALES_ERROR_DETAILS}
    if code in sales_details:
        display_code, cause_summary = sales_details[code]
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": cause_summary}
    if code == "codex_phone_verification_failed":
        from core.codex.phone_errors import phone_failure_cause

        return phone_failure_cause(diagnostics) or {
            "cause_code": code,
            "cause_display_code": "OA-PHONE-DETAILS-MISSING",
            "cause_summary": "手机验证失败，未保留有效响应详情",
        }
    if code in _OTP_PAGE_NETWORK_CAUSES:
        # OTP 页面已有明确传输细因时，不拼接其他认证请求的旧诊断。
        display_code, cause_summary = _OTP_PAGE_NETWORK_CAUSES[code]
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": cause_summary}
    registration_cause = registration_diagnostic_cause_code(summary.get("registration_diagnostics"))
    registration_diagnostics = safe_registration_diagnostics(summary.get("registration_diagnostics"))
    if (code == "protocol_failure_evidence_missing"
            and registration_diagnostics.get("failure_stage") == "email_otp"
            and registration_diagnostics.get("otp_received") is not True
            and registration_diagnostics.get("failure_kind") == "unknown"
            and registration_diagnostics.get("operation") == "other"):
        # 历史记录只有阶段事实；不推断实际是否发码、投递或取码超时。
        return {"cause_code": "email_otp_evidence_missing", "cause_display_code": "MAIL-OTP-EVIDENCE",
                "cause_summary": "邮箱验证码阶段失败，未保留具体原因"}
    if registration_cause and code in ({"", "registration_failed", "user_register_result_unknown"} | {
        item for item in REGISTRATION_REQUEST_UNKNOWN_CAUSE_CODES if item.startswith("protocol_")
    }):
        code = registration_cause
    if code == "password_rejected_email_fallback_failed":
        inner_code = str(diagnostics.get("cause_code") or "").strip()
        if inner_code in _CAUSE_DETAILS:
            code = inner_code
    if code.startswith("roxy_") and diagnostics.get("failure_kind") == "transport_error":
        browser_error = diagnostics.get("network_error")
        browser_transport = {
            "ERR_CONNECTION_RESET": ("connection", "003", "连接中断"),
            "ERR_CONNECTION_CLOSED": ("connection", "003", "连接中断"),
            "ERR_CONNECTION_REFUSED": ("connect", "007", "连接建立失败"),
            "ERR_HTTP2_PROTOCOL_ERROR": ("connection", "003", "HTTP/2 连接中断"),
            "ERR_HTTP2_PING_FAILED": ("connection", "003", "HTTP/2 连接中断"),
            "Failed to fetch": ("connection", "003", "请求连接中断"),
            "ERR_CONNECTION_TIMED_OUT": ("timeout", "028", "网络请求超时"),
            "ERR_TIMED_OUT": ("timeout", "028", "网络请求超时"),
            "ERR_NAME_NOT_RESOLVED": ("dns", "006", "域名解析失败"),
            "ERR_DNS_TIMED_OUT": ("dns", "006", "域名解析超时"),
            "ERR_SSL_PROTOCOL_ERROR": ("tls", "035", "TLS 握手失败"),
            "ERR_CERT_AUTHORITY_INVALID": ("certificate", "060", "TLS 证书校验失败"),
            "ERR_CERT_DATE_INVALID": ("certificate", "060", "TLS 证书有效期校验失败"),
            "ERR_TUNNEL_CONNECTION_FAILED": ("proxy", "097", "代理隧道连接失败"),
            "ERR_PROXY_CONNECTION_FAILED": ("proxy", "097", "代理连接失败"),
        }.get(browser_error) if isinstance(browser_error, str) else None
        if browser_transport:
            kind, suffix, message = browser_transport
            return {"cause_code": f"roxy_at_transport_{kind}", "cause_display_code": f"NET-ROXY-AT-{suffix}",
                    "cause_summary": "Roxy AT 刷新" + message}
    for diagnostic_source in diagnostic_sources:
        cause = _auth_request_diagnostic_cause(diagnostic_source, code=code)
        if cause is not None:
            return cause
    failure_kind = str(diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind") or "").strip()
    if code == "email_otp_failed":
        detail = {
            "no_mail": ("MAIL-OTP-002", "未收到新的验证码邮件"),
            "imap_error": ("MAIL-IMAP-001", "转发邮箱读取失败"),
            "manual_timeout": ("MAIL-OTP-003", "等待手动验证码超时"),
            "invalid_code": ("MAIL-OTP-004", "邮箱验证码被拒绝"),
        }.get(failure_kind)
        if detail:
            return {"cause_code": code, "cause_display_code": detail[0], "cause_summary": detail[1]}
    if code == "email_change_verify_prepare_failed" and summary.get("remote_begin_accepted") is True:
        return {
            "cause_code": code,
            "cause_display_code": "OA-EMAIL-VERIFY-001",
            "cause_summary": "新邮箱验证请求在本地准备阶段失败；begin 已接受，验证未执行",
        }
    if code in _CAUSE_DETAILS:
        display_code, cause_summary = _CAUSE_DETAILS[code]
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": cause_summary}
    return None
