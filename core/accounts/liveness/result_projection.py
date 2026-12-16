"""刷新 AT 的安全原因码、诊断字段和认证结果投影。"""
from __future__ import annotations

import re

from core.auth.challenge import auth_result_for_operation


_SAFE_REFRESH_CAUSE_CODES = frozenset({
    "access_token_missing", "account_deactivated", "auth_page_unknown",
    "auth_route_rejected", "email_otp_failed", "email_otp_send_failed",
    "mfa_code_missing", "mfa_factor_missing", "mfa_issue_challenge_failed",
    "mfa_issue_challenge_invalid_response", "mfa_rejected", "mfa_secret_invalid",
    "mfa_secret_missing", "mfa_verify_failed", "mfa_verify_invalid_response",
    "network_preflight_failed", "oauth_callback_failed", "oauth_callback_rejected", "password_missing",
    "password_rejected", "password_rejected_email_fallback_failed",
    "password_result_unknown", "password_sentinel_failed", "password_change_required", "password_page_error",
    "auth_operation_timeout", "auth_context_missing",
    "roxy_password_prepare_timeout",
    "password_verify_failed", "password_verify_invalid_response",
    "password_login_unavailable", "email_verification_required",
    "passwordless_fallback_unavailable", "protocol_network_error",
    "protocol_auth_unknown_error", "protocol_v2_unknown_error", "protocol_v3_unknown_error", "protocol_rust_unknown_error",
    "refresh_protocol_snapshot_retired", "password_verification_requires_fresh_session",
    "refresh_driver_exception", "refresh_result_invalid",
    "refresh_cancelled", "refresh_local_commit_failed", "remote_response_missing",
    "roxy_not_configured", "roxy_profile_open_failed", "roxy_driver_attach_failed",
    "roxy_navigation_failed", "roxy_login_failed", "roxy_session_fetch_failed",
    "roxy_authenticated_callback_failed", "email_submit_unconfirmed", "email_otp_no_mail",
    "roxy_proxy_tunnel_failed",
    "roxy_login_page_not_ready", "roxy_login_page_timeout",
    "roxy_login_preflight_timeout", "roxy_login_preflight_failed",
    "password_entry_navigation_failed", "profile_completion_required",
    "identity_mismatch", "identity_unconfirmed", "account_reference_mismatch",
    "workspace_ambiguous", "workspace_missing", "account_profile_required",
    "untrusted_auth_url", "auth_challenge_loop", "cached_session_network_failed",
    "cached_session_http_failed", "cached_session_invalid_response",
    "auth_redirect_invalid", "auth_redirect_limit", "auth_navigation_failed",
    "session_fetch_failed", "session_invalid_response",
    "email_otp_validate_failed", "email_otp_validate_invalid_response",
    "workspace_select_failed", "workspace_select_invalid_response",
    "access_token_expired", "auth_context_ambiguous", "session_identity_mismatch",
    "at_refresh_network_budget_exhausted",
})
_SAFE_AUTH_DIAGNOSTIC_OPERATIONS = frozenset({
    "email_otp", "email_otp_send", "email_otp_validate", "workspace_select", "mfa_issue_challenge", "mfa_verify",
    "network_preflight", "password_email_fallback", "password_verify", "password_sentinel", "password_login",
    "protocol_auth", "protocol_v2_auth", "protocol_v3_auth", "session_reuse", "oauth_callback", "session_fetch",
    "roxy_open", "roxy_driver", "roxy_navigation", "roxy_login", "roxy_email_otp", "roxy_session", "roxy_callback",
})
_SAFE_AUTH_FAILURE_KINDS = frozenset({
    "fallback_failed", "http_error", "imap_error", "invalid_code", "manual_timeout",
    "no_mail", "mailbox_error", "otp_error", "rejected", "runtime_exception", "transport_error",
    "unconfirmed", "invalid_response", "missing_token", "identity_mismatch", "token_expired",
    "redirect_invalid", "redirect_limit",
})


def _safe_refresh_cause_code(result: dict | None) -> str | None:
    """只保存协议适配器定义的稳定码，不能把异常原文当作原因码。"""
    value = result if isinstance(result, dict) else {}
    for key in ("error_code", "error"):
        code = str(value.get(key) or "").strip().lower()
        if code in _SAFE_REFRESH_CAUSE_CODES:
            return code
    return None


def _safe_refresh_auth_diagnostics(value: object) -> dict | None:
    """把认证诊断限制为无凭据的字段和值，再写入任务事件和摘要。"""
    if not isinstance(value, dict):
        return None
    safe: dict = {}
    from core.network.response_diagnostics import safe_auth_error, safe_response_headers
    from core.accounts.liveness.protocol.otp_diagnostics import MAILBOX_ERROR_CODES, OTP_OPERATIONS, TRANSPORT_EXCEPTION_TYPES

    auth_error = safe_auth_error(value.get("auth_error"))
    headers = safe_response_headers(value.get("response_headers"))
    if auth_error:
        safe["auth_error"] = auth_error
    diagnostic_operation = value.get("cause_operation") or value.get("operation")
    diagnostic_kind = value.get("cause_failure_kind") or value.get("failure_kind")
    if diagnostic_operation == "oauth_callback" and diagnostic_kind == "rejected":
        raw_error = value.get("auth_error")
        if isinstance(raw_error, dict) and raw_error.get("code") in {
            "OAuthCallback", "OAuthSignin", "Configuration", "AccessDenied", "invalid_state", "invalid_grant",
        }:
            safe["auth_error"] = {"code": raw_error["code"]}
    if headers:
        safe["response_headers"] = headers
    for key in ("operation", "cause_operation"):
        text = str(value.get(key) or "").strip()
        if text in _SAFE_AUTH_DIAGNOSTIC_OPERATIONS:
            safe[key] = text
    for key in ("failure_kind", "cause_failure_kind"):
        text = str(value.get(key) or "").strip()
        if text in _SAFE_AUTH_FAILURE_KINDS:
            safe[key] = text
    cause_code = str(value.get("cause_code") or "").strip()
    if cause_code in _SAFE_REFRESH_CAUSE_CODES:
        safe["cause_code"] = cause_code
    exception_type = str(value.get("exception_type") or "").strip()
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", exception_type):
        safe["exception_type"] = exception_type
    if diagnostic_operation in OTP_OPERATIONS:
        mailbox_code = value.get("mailbox_error_code")
        if isinstance(mailbox_code, str) and mailbox_code in MAILBOX_ERROR_CODES:
            safe["mailbox_error_code"] = mailbox_code
        transport_type = value.get("transport_exception_type")
        if isinstance(transport_type, str) and transport_type in TRANSPORT_EXCEPTION_TYPES:
            safe["transport_exception_type"] = transport_type
    if diagnostic_operation in {"roxy_navigation", "roxy_login", "roxy_email_otp", "roxy_session", "roxy_callback"}:
        network_error = value.get("network_error")
        if isinstance(network_error, str) and network_error in {
            "ERR_TUNNEL_CONNECTION_FAILED", "ERR_PROXY_CONNECTION_FAILED", "ERR_CONNECTION_RESET",
            "ERR_CONNECTION_CLOSED", "ERR_CONNECTION_REFUSED", "ERR_CONNECTION_TIMED_OUT", "ERR_TIMED_OUT",
            "ERR_NAME_NOT_RESOLVED", "ERR_DNS_TIMED_OUT", "ERR_SSL_PROTOCOL_ERROR",
            "ERR_CERT_AUTHORITY_INVALID", "ERR_CERT_DATE_INVALID", "ERR_HTTP2_PROTOCOL_ERROR",
            "ERR_HTTP2_PING_FAILED", "Failed to fetch",
        }:
            safe["network_error"] = network_error
        if value.get("transport_kind") in {"proxy", "connection", "timeout", "dns", "tls", "certificate"}:
            safe["transport_kind"] = value["transport_kind"]
    status = value.get("http_status")
    if isinstance(status, int) and not isinstance(status, bool) and 100 <= status <= 599:
        safe["http_status"] = status
    if isinstance(value.get("response_observed"), bool):
        safe["response_observed"] = value["response_observed"]
    curl_code = value.get("curl_error_code")
    callback_diagnostic = diagnostic_operation in {"oauth_callback", "session_fetch"}
    curl_codes = {5, 6, 7, 18, 28, 35, 52, 55, 56, 60, 97} if diagnostic_operation in OTP_OPERATIONS else {28, 35, 56, 60}
    if (isinstance(curl_code, int) and not isinstance(curl_code, bool)
            and (1 <= curl_code <= 999 if callback_diagnostic else curl_code in curl_codes)):
        safe["curl_error_code"] = curl_code
    if callback_diagnostic:
        for key, maximum in (("redirect_hop", 12), ("retry_attempt", 1)):
            number = value.get(key)
            if isinstance(number, int) and not isinstance(number, bool) and 0 <= number <= maximum:
                safe[key] = number
        if value.get("target_host") in {"auth.openai.com", "chatgpt.com"}:
            safe["target_host"] = value["target_host"]
        path = str(value.get("target_path") or "")
        if re.fullmatch(r"/[A-Za-z0-9_./-]{0,199}", path):
            safe["target_path"] = path
    return safe or None


def _attach_auth_projection(
    result: dict,
    *,
    auth_method: str,
    remote_identity: str = "existing",
) -> dict:
    """Attach the safe cross-driver authentication result to a task result."""
    if isinstance(result, dict):
        result.setdefault(
            "auth",
            auth_result_for_operation(
                result,
                auth_method=auth_method,
                remote_identity=remote_identity,
            ).as_dict(),
        )
    return result


def _live_observation(
    value, status, *, refresh, boundary, stage, exception, writeback_ok, probe,
    observation_for, diagnostics_for,
):
    """组装本次上报诊断，保留原运行边界和邮箱标记证据。"""
    from core.accounts.email_invalid import marking_diagnostic

    auth = value.get("auth_diagnostics")
    observation = observation_for(
        value, status=status, refresh=refresh, stage=stage, exception=exception,
        diagnostics=diagnostics_for(auth),
        upstream_cause=auth.get("cause_code") if isinstance(auth, dict) else None,
        boundary=boundary, writeback_ok=writeback_ok, probe=probe,
    )
    return marking_diagnostic(observation, value)


def _live_terminal_summary(
    result, selected_refresh_driver, *, cause_code_for, protocol_version_for, diagnostics_for,
):
    """组装任务终态摘要，仅历史选择器保留版本展示。"""
    from contracts.operation_drivers import REFRESH_AT_HISTORICAL_VERSIONS

    return {
        "ok": bool(result.get("ok")),
        "status": result.get("status"),
        "http_status": result.get("http_status"),
        "error_category": result.get("error_category"),
        "cause_code": cause_code_for(result),
        "reconcile_required": bool(result.get("reconcile_required")),
        "manual_reconcile": bool(result.get("manual_reconcile")),
        "next_action": result.get("next_action"),
        "checked_at": result.get("checked_at"),
        "plan": (result.get("session") or {}).get("account", {}).get("planType"),
        "live_check_driver": result.get("live_check_driver"),
        "token_refresh_driver": selected_refresh_driver,
        **({"protocol_version": protocol_version_for(selected_refresh_driver)}
           if selected_refresh_driver in REFRESH_AT_HISTORICAL_VERSIONS else {}),
        "auth_method": result.get("auth_method"),
        "password_auth_status": result.get("password_auth_status"),
        "password_action_dispatched": result.get("password_action_dispatched"),
        "fallback_used": result.get("fallback_used"),
        "debug_browser_kept": bool(result.get("debug_browser_kept")),
        "auth_diagnostics": diagnostics_for(result.get("auth_diagnostics")),
        **({"email_invalid_marking": result["email_invalid_marking"]} if "email_invalid_marking" in result else {}),
        "auth_facts": result.get("auth_facts"),
        "challenge_chain": result.get("challenge_chain"),
        "email_otp_status": result.get("email_otp_status"),
        "mfa_status": result.get("mfa_status"),
        "fingerprint": result.get("fingerprint"),
        "token_expired": result.get("token_expired"),
        "needs_live_check": result.get("needs_live_check"),
        **({"network_recovery": result["network_recovery"]} if "network_recovery" in result else {}),
    }
