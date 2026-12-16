"""独立 AT 刷新的结构化网络故障分类，不执行请求或改变线路。"""
from __future__ import annotations

_HTTP = frozenset({408, 500, 502, 503, 504, 520, 521, 522, 523, 524})


_CURL = frozenset({5, 6, 7, 16, 18, 28, 35, 52, 55, 56, 60, 92, 95, 97})


_TRANSPORT_TYPES = frozenset({
    "Timeout", "ReadTimeout", "ConnectTimeout", "TimeoutError", "SSLError", "SSLCertVerificationError",
    "ProxyError", "ConnectionError", "ConnectionResetError", "ConnectionAbortedError", "ConnectionRefusedError",
    "ProxyConnectionError", "BrokenPipeError", "CurlError", "RequestsError", "RequestException",
    "TlsError", "BodyError", "DecodingError", "RequestError",
    "ChunkedEncodingError", "IncompleteRead", "gaierror",
})


_BUSINESS_CODES = frozenset({
    "password_rejected", "password_change_required", "password_page_error", "password_missing",
    "passwordless_fallback_unavailable", "password_login_unavailable",
    "mfa_rejected", "mfa_secret_missing", "mfa_secret_invalid", "mfa_factor_missing", "mfa_code_missing",
    "account_deactivated", "account_deleted", "account_banned", "account_profile_required", "profile_completion_required",
    "email_verification_required", "email_otp_no_mail", "email_otp_code_rejected", "email_otp_send_rejected",
    "email_otp_send_unconfirmed", "auth_route_rejected", "auth_cloudflare_challenge", "oauth_callback_rejected",
    "session_identity_mismatch", "access_token_expired", "workspace_missing", "workspace_ambiguous",
    "source_untrusted", "source_authentication_failed", "recipient_mismatch", "recipient_ambiguous",
    "recipient_evidence_missing", "recipient_contract_unsupported", "mailbox_mismatch", "inbound_code_timeout",
    "invalid_key", "service_not_authorized", "cancelled", "stopped", "refresh_cancelled",
    "session_invalid_response", "cached_session_invalid_response", "email_otp_validate_invalid_response",
    "password_verify_invalid_response", "mfa_verify_invalid_response", "auth_redirect_invalid", "auth_redirect_limit",
    "untrusted_auth_url", "auth_context_ambiguous", "roxy_profile_open_failed", "roxy_driver_attach_failed",
    "refresh_protocol_snapshot_retired", "password_verification_requires_fresh_session",
})


_NETWORK_WRAPPERS = frozenset({
    "protocol_auth_unknown_error", "protocol_v2_unknown_error", "protocol_v3_unknown_error", "network_preflight_failed", "protocol_network_error",
    "email_otp_failed", "email_otp_send_failed", "email_otp_validate_failed", "password_result_unknown",
    "password_sentinel_failed", "password_verify_failed", "mfa_issue_challenge_failed", "mfa_verify_failed",
    "oauth_callback_failed", "session_fetch_failed", "auth_navigation_failed", "cached_session_network_failed",
    "cached_session_http_failed",
    "refresh_driver_exception", "roxy_login_failed", "roxy_navigation_failed", "roxy_session_fetch_failed",
    "password_rejected_email_fallback_failed",
})


def _curl_code(value):
    # 传输诊断码（含 curl 与 wreq 映射值）只接受非布尔整数，不接受数字字符串。
    return int(value) if isinstance(value, int) and not isinstance(value, bool) and int(value) in _CURL else None


def result_network_failure(result) -> dict | None:
    """结果码仅辅助排除业务拒绝；换线必须有结构化网络证据。"""
    if not isinstance(result, dict) or result.get("ok"):
        return None
    codes = {str(result.get(key) or "") for key in ("error_code", "error", "status")}
    if codes & _BUSINESS_CODES or result.get("status") in {"deactivated", "cancelled", "stopped"}:
        return None
    diagnostics = result.get("auth_diagnostics")
    diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
    from core.network.response_diagnostics import safe_auth_error

    if safe_auth_error(diagnostics.get("auth_error")).get("category") not in {None, "unknown"}:
        return None
    inner_code = diagnostics.get("cause_code")
    if isinstance(inner_code, str) and inner_code in _BUSINESS_CODES:
        return None
    from core.network.at_transport_recovery import current_scope

    scope = current_scope()
    # 驱动可能只保留 HTTP 状态而丢弃业务响应体，不能把已确认的业务拒绝重新解释成网络故障。
    if scope and scope._last_request_business_error:
        return None
    operation = diagnostics.get("cause_operation") or diagnostics.get("operation")
    kind = diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind")
    if (operation == "email_otp" or diagnostics.get("mailbox_error_code")
            or kind in {"no_mail", "mailbox_error", "imap_error", "manual_timeout", "invalid_code", "rejected"}):
        return None
    status = diagnostics.get("http_status", result.get("http_status"))
    if type(status) is int and status in {400, 401, 403, 409, 422, 429}:
        return None
    proven_operation = isinstance(operation, str) and operation in {
        "network_preflight", "password_sentinel", "password_verify", "email_otp_send", "email_otp_validate",
        "mfa_issue_challenge", "mfa_verify", "workspace_select", "oauth_callback", "session_fetch",
        "protocol_auth", "protocol_v2_auth", "protocol_v3_auth", "session_reuse", "roxy_navigation", "roxy_login",
        "roxy_email_otp", "roxy_session",
    }
    if kind == "transport_error":
        name = diagnostics.get("transport_exception_type") or diagnostics.get("exception_type")
        code = _curl_code(diagnostics.get("curl_error_code"))
        if proven_operation and (isinstance(name, str) and name in _TRANSPORT_TYPES or code is not None):
            observed = type(status) is int and 100 <= status <= 599 and diagnostics.get("response_observed") is True
            result = {"failure_kind": kind, "response_observed": observed}
            if observed:
                result["http_status"] = status
            if isinstance(name, str) and name in _TRANSPORT_TYPES:
                result["exception_type"] = name
            if code is not None:
                result["curl_error_code"] = code
            return result
        network_error = diagnostics.get("network_error") or result.get("network_error")
        browser_kind = {
            "ERR_CONNECTION_RESET": "connection", "ERR_CONNECTION_CLOSED": "connection",
            "ERR_CONNECTION_REFUSED": "connection", "ERR_CONNECTION_TIMED_OUT": "timeout",
            "ERR_TIMED_OUT": "timeout", "ERR_NAME_NOT_RESOLVED": "dns", "ERR_DNS_TIMED_OUT": "dns",
            "ERR_TUNNEL_CONNECTION_FAILED": "proxy", "ERR_PROXY_CONNECTION_FAILED": "proxy",
            "ERR_SSL_PROTOCOL_ERROR": "tls", "ERR_CERT_AUTHORITY_INVALID": "certificate",
            "ERR_CERT_DATE_INVALID": "certificate", "Failed to fetch": "connection",
            "ERR_HTTP2_PROTOCOL_ERROR": "connection", "ERR_HTTP2_PING_FAILED": "connection",
        }.get(network_error) if isinstance(network_error, str) else None
        if browser_kind:
            return {"failure_kind": kind, "network_error": network_error, "transport_kind": browser_kind,
                    "response_observed": False}
    if type(status) is int and status in _HTTP and (codes & _NETWORK_WRAPPERS or kind == "http_error" and proven_operation):
        return {"failure_kind": "http_error", "http_status": status, "response_observed": True}
    if (scope and scope._last_request_failed and codes & _NETWORK_WRAPPERS
            and scope.last_failure and not scope.last_failure.get("recovered")):
        return dict(scope.last_failure)
    return None
