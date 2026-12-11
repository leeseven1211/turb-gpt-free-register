"""认证、验证码请求及 Team 会话核验的结构化诊断。"""
from __future__ import annotations

import re
from typing import Any

from .cause_catalog import _CAUSE_DETAILS
from .mailbox import _BUTLER_RECIPIENT_CAUSES

_AT_CALLBACK_CAUSE_CODES = frozenset({
    "oauth_callback_failed", "oauth_callback_rejected", "session_fetch_failed", "session_invalid_response",
    "access_token_missing", "session_identity_mismatch", "access_token_expired",
    "auth_redirect_invalid", "auth_redirect_limit",
})


def _at_callback_diagnostic_cause(
    diagnostics: dict[str, Any], *, operation: str, failure_kind: str, code: str,
) -> dict[str, str] | None:
    """回调与 Session 读取分别显示根因，不从网络异常推断凭据或账号状态。"""
    label, network_prefix, http_prefix = {
        "oauth_callback": ("OAuth 回调", "NET-CALLBACK", "OA-CALLBACK"),
        "session_fetch": ("认证后的 Session 读取", "NET-SESSION-READ", "OA-SESSION"),
        "team_auth": ("Team 认证会话核验", "NET-TEAM-AUTH", "OA-TEAM-AUTH"),
    }[operation]
    if operation == "oauth_callback" and (failure_kind == "rejected" or code == "oauth_callback_rejected"):
        display, message = _CAUSE_DETAILS["oauth_callback_rejected"]
        auth_error = diagnostics.get("auth_error")
        auth_code = auth_error.get("code") if isinstance(auth_error, dict) else None
        if isinstance(auth_code, str) and auth_code in {
            "OAuthCallback", "OAuthSignin", "Configuration", "AccessDenied", "invalid_state", "invalid_grant",
        }:
            message += f"（回调错误码：{auth_code}）"
        return {"cause_code": "oauth_callback_rejected", "cause_display_code": display, "cause_summary": message}
    semantic_code = {
        "invalid_response": "session_invalid_response" if operation == "session_fetch" else "auth_redirect_invalid",
        "missing_token": "access_token_missing",
        "identity_mismatch": "session_identity_mismatch",
        "token_expired": "access_token_expired",
        "redirect_invalid": "auth_redirect_invalid",
        "redirect_limit": "auth_redirect_limit",
    }.get(failure_kind)
    if semantic_code is None and code in _AT_CALLBACK_CAUSE_CODES - {"oauth_callback_failed", "session_fetch_failed"}:
        semantic_code = code
    if semantic_code:
        display, message = _CAUSE_DETAILS[semantic_code]
        if semantic_code == "access_token_missing":
            message = "认证后的 Session 响应缺少 AT，登录态尚未建立"
        return {"cause_code": semantic_code, "cause_display_code": display, "cause_summary": message}

    curl_code = diagnostics.get("curl_error_code")
    curl_code = curl_code if isinstance(curl_code, int) and not isinstance(curl_code, bool) else None
    transport = {
        5: ("proxy_dns", "005", "代理域名解析失败"),
        6: ("dns", "006", "目标域名解析失败"),
        7: ("connect", "007", "连接建立失败"),
        18: ("partial_response", "018", "响应传输截断"),
        28: ("timeout", "001", "请求超时"),
        35: ("tls", "002", " TLS 握手失败"),
        52: ("empty_response", "052", "连接关闭且未收到有效响应"),
        55: ("send", "055", "请求发送中断"),
        56: ("connection", "003", "连接中断"),
        60: ("certificate", "004", " TLS 证书校验失败"),
        97: ("proxy", "097", "代理隧道连接失败"),
    }.get(curl_code)
    if transport is None:
        exception_type = str(diagnostics.get("exception_type") or "").strip()
        transport = {
            "Timeout": ("timeout", "001", "请求超时"),
            "ReadTimeout": ("timeout", "001", "请求超时"),
            "ConnectTimeout": ("timeout", "001", "请求超时"),
            "TimeoutError": ("timeout", "001", "请求超时"),
            "SSLCertVerificationError": ("certificate", "004", " TLS 证书校验失败"),
            "SSLError": ("tls", "002", " TLS 握手失败"),
            "ProxyError": ("proxy", "097", "代理隧道连接失败"),
            "ConnectionError": ("connection", "003", "连接中断"),
            "ConnectionResetError": ("connection", "003", "连接中断"),
            "ConnectionAbortedError": ("connection", "003", "连接中断"),
            "IncompleteRead": ("partial_response", "018", "响应传输截断"),
            "ChunkedEncodingError": ("partial_response", "018", "响应传输截断"),
        }.get(exception_type)
    if transport:
        suffix, display, message = transport
        return {"cause_code": f"{operation}_transport_{suffix}",
                "cause_display_code": f"{network_prefix}-{display}", "cause_summary": label + message}
    status = diagnostics.get("http_status")
    if isinstance(status, int) and not isinstance(status, bool) and 400 <= status <= 599:
        return {"cause_code": f"{operation}_http_error", "cause_display_code": f"{http_prefix}-{status}",
                "cause_summary": f"{label}请求返回 HTTP {status}"}
    if failure_kind == "transport_error":
        return {"cause_code": f"{operation}_transport_error", "cause_display_code": f"{network_prefix}-000",
                "cause_summary": f"{label}网络请求失败"}
    return None


def _email_otp_diagnostic_cause(diagnostics: dict[str, Any], *, code: str) -> dict[str, str] | None:
    """按同一次取码、发码或提交请求的证据展示细因，保留驱动原始错误码。"""
    if code not in {"email_otp_failed", "email_otp_send_failed", "email_otp_validate_failed", "protocol_network_error"}:
        return None
    operation = str(diagnostics.get("cause_operation") or diagnostics.get("operation") or "").strip()
    failure_kind = str(diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind") or "").strip()
    request = {
        "email_otp": ("验证码收件服务请求", "NET-MAILBOX", "MAIL-OTP-HTTP"),
        "email_otp_send": ("OpenAI 验证码发送请求", "NET-OTP-SEND", "OA-OTP-SEND"),
        "email_otp_validate": ("OpenAI 验证码提交请求", "NET-OTP-VALIDATE", "OA-OTP-VALIDATE"),
    }.get(operation)
    if request is None:
        return None

    def cause(display_code: str, message: str) -> dict[str, str]:
        return {"cause_code": code, "cause_display_code": display_code, "cause_summary": message}

    if operation == "email_otp":
        mailbox_code = diagnostics.get("mailbox_error_code")
        if isinstance(mailbox_code, str):
            if mailbox_code == "email_resource_invalid":
                return cause(*_CAUSE_DETAILS[mailbox_code])
            if mailbox_code in _BUTLER_RECIPIENT_CAUSES and mailbox_code != "inbound_code_timeout":
                return cause(*_BUTLER_RECIPIENT_CAUSES[mailbox_code])
            if re.fullmatch(r"butler_http_[45][0-9]{2}", mailbox_code):
                status = int(mailbox_code.rsplit("_", 1)[1])
                return cause(f"MAIL-OTP-HTTP-{status}", f"验证码收件服务请求返回 HTTP {status}")
            mailbox_detail = {
                "invalid_key": ("MAIL-BUTLER-AUTH-001", "Email Butler API Key 校验失败"),
                "service_not_authorized": ("MAIL-BUTLER-AUTH-002", "Email Butler 客户端无权使用 OpenAI 服务"),
                "inbound_storage_error": ("MAIL-BUTLER-STORAGE-001", "Email Butler 入站存储查询失败"),
                "inbound_request_failed": ("MAIL-BUTLER-REQUEST-001", "Email Butler 入站取码请求失败"),
            }.get(mailbox_code)
            if mailbox_detail:
                return cause(*mailbox_detail)
        if mailbox_code == "inbound_code_timeout" or failure_kind == "no_mail":
            status = diagnostics.get("http_status")
            if status is None or (type(status) is int and status == 408):
                return cause("MAIL-OTP-002", "未收到新的验证码邮件")
            return cause(*_CAUSE_DETAILS["email_otp_mailbox_failed"])
        if failure_kind == "mailbox_error":
            return cause(*_CAUSE_DETAILS["email_otp_mailbox_failed"])

    if operation == "email_otp_send":
        send_code = {"rejected": "email_otp_send_rejected", "unconfirmed": "email_otp_send_unconfirmed"}.get(failure_kind)
        if send_code:
            return cause(*_CAUSE_DETAILS[send_code])
    if failure_kind == "http_error":
        status = diagnostics.get("http_status")
        if type(status) is int and 400 <= status <= 599:
            return cause(f"{request[2]}-{status}", f"{request[0]}返回 HTTP {status}")

    # 旧记录中的网络类名不能证明异常发生在哪个请求，只在明确传输失败时采用。
    if failure_kind != "transport_error":
        return None
    curl_code = diagnostics.get("curl_error_code")
    curl_code = curl_code if type(curl_code) is int else None
    transport = {
        5: ("005", "代理域名解析失败"),
        6: ("006", "目标域名解析失败"),
        7: ("007", "连接建立失败"),
        18: ("018", "响应传输截断"),
        28: ("001", "超时"),
        35: ("002", " TLS 握手失败"),
        52: ("052", "连接关闭且未收到有效响应"),
        55: ("055", "发送中断"),
        56: ("003", "连接中断"),
        60: ("004", " TLS 证书校验失败"),
        97: ("097", "代理隧道连接失败"),
    }.get(curl_code)
    if transport is None:
        exception_type = diagnostics.get("transport_exception_type") or diagnostics.get("exception_type")
        transport = {
            "Timeout": ("001", "超时"), "ReadTimeout": ("001", "超时"),
            "ConnectTimeout": ("001", "超时"), "TimeoutError": ("001", "超时"),
            "SSLCertVerificationError": ("004", " TLS 证书校验失败"),
            "SSLError": ("002", " TLS 握手失败"), "TlsError": ("002", " TLS 握手失败"),
            "ProxyError": ("097", "代理隧道连接失败"),
            "ProxyConnectionError": ("097", "代理隧道连接失败"), "ConnectionRefusedError": ("007", "连接建立失败"),
            "ConnectionError": ("003", "连接中断"), "ConnectionResetError": ("003", "连接中断"),
            "ConnectionAbortedError": ("003", "连接中断"), "BrokenPipeError": ("055", "发送中断"),
            "IncompleteRead": ("018", "响应传输截断"), "ChunkedEncodingError": ("018", "响应传输截断"),
            "BodyError": ("018", "响应传输截断"), "DecodingError": ("018", "响应解码失败"),
        }.get(exception_type) if isinstance(exception_type, str) else None
    suffix, message = transport or ("000", "失败")
    return cause(f"{request[1]}-{suffix}", request[0] + message)


def _auth_request_diagnostic_cause(diagnostics: dict[str, Any], *, code: str) -> dict[str, str] | None:
    """同一诊断来源内的请求操作和网络细项一起解析，避免跨请求拼接根因。"""
    operation = str(diagnostics.get("cause_operation") or diagnostics.get("operation") or "").strip()
    failure_kind = str(diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind") or "").strip()
    exception_type = str(diagnostics.get("exception_type") or "").strip()
    email_cause = _email_otp_diagnostic_cause(diagnostics, code=code)
    if email_cause is not None:
        return email_cause
    if operation in {"oauth_callback", "session_fetch"}:
        return _at_callback_diagnostic_cause(diagnostics, operation=operation, failure_kind=failure_kind, code=code)
    if not operation and code == "password_sentinel_failed":
        operation = "password_sentinel"
    request_template = {
        "network_preflight": ("认证线路预检", "NET-PREFLIGHT", "OA-PREFLIGHT"),
        "password_sentinel": ("密码认证前置检查", "NET-SENTINEL", "OA-SENTINEL"),
        "password_verify": ("密码验证", "NET-PWD", "OA-PWD"),
        "mfa_verify": ("MFA 验证", "NET-MFA", "OA-MFA"),
    }.get(operation)
    if request_template is None or code in {"password_rejected", "mfa_rejected"}:
        return None
    label, network_prefix, http_prefix = request_template
    curl_code = diagnostics.get("curl_error_code")
    curl_code = curl_code if isinstance(curl_code, int) and not isinstance(curl_code, bool) else None
    transport_detail = {
        28: ("timeout", "001", "请求超时"),
        35: ("tls", "002", " TLS 握手失败"),
        56: ("connection", "003", "连接中断"),
        60: ("certificate", "004", " TLS 证书校验失败"),
    }.get(curl_code)
    if transport_detail is None:
        if exception_type in {"Timeout", "ReadTimeout", "ConnectTimeout", "TimeoutError"}:
            transport_detail = ("timeout", "001", "请求超时")
        elif exception_type == "SSLCertVerificationError":
            transport_detail = ("certificate", "004", " TLS 证书校验失败")
        elif exception_type in {"SSLError", "TlsError"}:
            transport_detail = ("tls", "002", " TLS 握手失败")
        elif exception_type in {"BodyError", "DecodingError"}:
            transport_detail = ("connection", "003", "连接中断")
        elif exception_type in {"ConnectionError", "ConnectionResetError", "ConnectionAbortedError"}:
            transport_detail = ("connection", "003", "连接中断")
    if transport_detail is not None:
        return {
            "cause_code": f"{operation}_transport_{transport_detail[0]}",
            "cause_display_code": f"{network_prefix}-{transport_detail[1]}",
            "cause_summary": f"{label}{transport_detail[2]}",
        }
    status = diagnostics.get("http_status")
    if isinstance(status, int) and not isinstance(status, bool) and 400 <= status <= 599:
        if operation == "password_sentinel" and status < 500:
            code_suffix, message = "http_rejected", f"{label}被拒绝（HTTP {status}）"
        else:
            code_suffix, message = "http_error", f"{label}请求返回 HTTP {status}"
        from core.network.response_diagnostics import safe_auth_error

        auth_error = safe_auth_error(diagnostics.get("auth_error"))
        auth_code = auth_error.get("code")
        if auth_code and auth_code != "unknown":
            message += f"（服务端错误码：{auth_code}）"
        return {
            "cause_code": f"{operation}_{code_suffix}",
            "cause_display_code": f"{http_prefix}-{status}", "cause_summary": message,
        }
    if failure_kind == "transport_error":
        return {
            "cause_code": f"{operation}_transport_error", "cause_display_code": f"{network_prefix}-000",
            "cause_summary": f"{label}网络请求失败",
        }
    return None


def _team_auth_diagnostic_cause(
    summary: dict[str, Any], *, task_type: str, error_code: str,
) -> dict[str, str] | None:
    """只细化 Team 已记录的认证请求，其他任务沿用原分类。"""
    if not str(task_type or "").startswith("team_"):
        return None
    saved_error = summary.get("error_info")
    saved_error = saved_error if isinstance(saved_error, dict) else {}
    code = str(summary.get("error_code") or saved_error.get("code") or error_code or "")
    if code not in {"team_auth_network_failed", "team_auth_required", "team_auth_response_invalid"}:
        return None
    for source in (summary, saved_error):
        for key in ("auth_diagnostics", "request_diagnostics"):
            diagnostics = source.get(key)
            if not isinstance(diagnostics, dict):
                continue
            path = diagnostics.get("request_path")
            if path not in {"/backend-api/accounts/check/v4-2023-04-27", "/api/auth/session"}:
                continue
            method = diagnostics.get("request_method")
            request = f"{method} {path}" if method in {"GET", "POST"} else path
            auth_error = diagnostics.get("auth_error")
            remote_code = diagnostics.get("remote_code") or (
                auth_error.get("code") if isinstance(auth_error, dict) else None
            )
            if diagnostics.get("http_status") == 401 and remote_code == "token_revoked":
                return {
                    "cause_code": "team_auth_token_revoked", "cause_display_code": "TEAM-AUTH-TOKEN-REVOKED",
                    "cause_summary": f"Team 认证 AT 已撤销（HTTP 401，{request}）",
                }
            cause = _at_callback_diagnostic_cause(
                diagnostics, operation="team_auth",
                failure_kind=str(diagnostics.get("failure_kind") or ""), code=code,
            )
            if cause is not None:
                return {**cause, "cause_summary": f"{cause['cause_summary']}（{request}）"}
    return None
