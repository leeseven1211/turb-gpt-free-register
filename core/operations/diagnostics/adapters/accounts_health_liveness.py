"""将账号查活、刷新 AT 与其回执转成诊断观察。"""
from __future__ import annotations

from core.accounts.plans.errors import classify_plan_failure

from ..catalog import DIAGNOSTIC_OPERATIONS, REASONS, get_reason
from ..legacy import identifier, mapping
from .accounts_health_common import issue, location, stopped

_GAP = "task_failure_diagnostics_missing"
_AUTH_STAGES = {
    "email_otp": "email_otp", "email_otp_send": "email_otp", "email_otp_validate": "email_otp",
    "mfa_issue_challenge": "mfa_challenge", "mfa_verify": "mfa_challenge", "password_verify": "login_password",
    "password_login": "login_password", "password_sentinel": "login_password", "network_preflight": "network",
    "session_fetch": "token", "roxy_session": "token", "roxy_open": "browser", "roxy_driver": "browser",
    "roxy_navigation": "page",
}
_CURL_TRANSPORT = {
    5: ("network_dns_failed", "proxy_dns"), 6: ("network_dns_failed", "dns"),
    7: ("network_connection_failed", "connection"), 28: ("timeout", "timeout"),
    35: ("network_tls_failed", "tls"), 56: ("network_connection_failed", "connection"),
    60: ("network_tls_failed", "certificate"),
}
_TRANSPORT_REASONS = {
    "dns": "network_dns_failed", "tls": "network_tls_failed", "certificate": "network_tls_failed",
    "timeout": "timeout", "connection": "network_connection_failed", "proxy": "proxy_connect_failed",
}
_COARSE_AUTH_CODES = {
    "email_otp_failed", "mfa_verify_failed", "mfa_issue_challenge_failed", "network_preflight_failed",
    "protocol_network_error", "oauth_callback_failed", "roxy_login_failed", "session_fetch_failed",
    "password_verify_failed", "password_rejected_email_fallback_failed",
}
_RECEIPT_ACTIONS = {
    "not_submitted": ("not_submitted", "not_applicable", "not_applicable", "not_attempted"),
    "rejected": ("submitted", "received", "confirmed_failure", "unobserved"),
    "response_received": ("submitted", "received", "unconfirmed", "unobserved"),
    "local_commit_required": ("submitted", "received", "unconfirmed", "unobserved"),
    "confirmed": ("submitted", "received", "confirmed_success", "saved"),
}


def refresh_action(boundary, diagnostics, result):
    receipt = boundary.get("receipt_outcome")
    detail = mapping(boundary.get("diagnostic_receipt_detail"))
    fields = _RECEIPT_ACTIONS.get(receipt)
    if fields is None:
        response = detail.get("response_observed", diagnostics.get("response_observed", result.get("response_observed")))
        submitted = result.get("mutation_submitted") is True or result.get("action_dispatched") is True
        fields = ("submitted" if submitted else "unobserved",
                  "received" if response is True else "not_received" if response is False else "unobserved",
                  "unconfirmed", "unobserved")
    submission, response, business_result, local_result = fields
    if detail.get("remote_result_confirmed") is True:
        business_result = "confirmed_success"
    if detail.get("local_business_writeback_confirmed") is False:
        local_result = "save_failed"
    elif detail.get("local_business_writeback_confirmed") is True:
        local_result = "saved"
    request_id = identifier(boundary.get("request_id"))
    return {"operation": "token_refresh", "request_id": request_id, "submission": submission,
            "response": response, "business_result": business_result, "local_result": local_result,
            "evidence_ref": {"kind": "request", "request_id": request_id} if request_id else {"kind": "run_result"}}


def liveness_observation(result, *, status, refresh, diagnostics=None, boundary=None, stage=None, exception=None,
                         writeback_ok=False, probe=None, upstream_cause=None):
    diagnostics = mapping(diagnostics)
    boundary = mapping(boundary)
    root_operation = "token_refresh" if refresh else "live_check"
    explicit_not_submitted = result.get("mutation_submitted") is False and result.get("action_dispatched") is False
    if explicit_not_submitted and not boundary:
        boundary = {"receipt_outcome": "not_submitted"}
    actions = [refresh_action(boundary, diagnostics, result)] if refresh and boundary else []
    if status in {"success", "cancelled"}:
        final_stage = ("token" if refresh else "access_token") if status == "success" else stage
        if status == "cancelled":
            return {**stopped(final_stage, root_operation), "actions": actions}
        return {"primary": None, "actions": actions, "last_observed_stage": final_stage,
                "last_success": location(final_stage, root_operation) if writeback_ok else None}
    operation = diagnostics.get("cause_operation") or diagnostics.get("operation")
    operation = operation if isinstance(operation, str) and operation in DIAGNOSTIC_OPERATIONS else root_operation
    structured_codes = tuple(dict.fromkeys(filter(None, map(identifier, (
        upstream_cause or diagnostics.get("cause_code"), result.get("cause_code"), result.get("error_code"),
    )))))
    unknown_codes = [value for value in structured_codes if get_reason(value).reason_code not in REASONS]
    reported_codes = (*structured_codes, result.get("error"))
    upstream = next((value for value in reported_codes
                     if isinstance(value, str) and get_reason(value).reason_code in REASONS), None)
    code = upstream or _GAP
    if status == "deactivated":
        code = "account.deactivated"
    elif not refresh and probe is not None:
        code = classify_plan_failure(probe, local_check_observed=True)["code"]
    elif result.get("reconcile_required") and code == _GAP:
        code = "request_unknown"
    transport_kind = diagnostics.get("transport_kind")
    transport_code = _TRANSPORT_REASONS.get(transport_kind)
    curl = diagnostics.get("curl_error_code")
    if type(curl) is int and curl in _CURL_TRANSPORT and not transport_code:
        transport_code, transport_kind = _CURL_TRANSPORT[curl]
    if transport_code and (code == _GAP or code in _COARSE_AUTH_CODES):
        code = transport_code
    http_status = diagnostics.get("http_status", result.get("http_status"))
    if http_status == 429 and (code == _GAP or code in _COARSE_AUTH_CODES):
        operation_limited = f"{operation}_http_rate_limited"
        code = operation_limited if operation_limited in REASONS else "http_rate_limited"
    if diagnostics.get("mailbox_error_code") == "inbound_code_timeout" and code in {"email_otp_failed", _GAP}:
        code = "email_otp_no_mail"
    mailbox_code = diagnostics.get("mailbox_error_code")
    if mailbox_code == "email_resource_invalid" and (code == _GAP or code in _COARSE_AUTH_CODES):
        code = mailbox_code
    if mailbox_code in {"butler_transport_connection", "butler_transport_timeout", "butler_transport_failed"}:
        code = mailbox_code
    failure_stage = _AUTH_STAGES.get(operation) or stage
    fields = {"http_status": http_status, "transport_kind": transport_kind,
              "exception_type": diagnostics.get("exception_type"),
              "upstream_code": mailbox_code or mapping(diagnostics.get("auth_error")).get("code") or upstream}
    component = "email_butler" if mailbox_code else "roxy" if operation in {
        "roxy_callback", "roxy_driver", "roxy_email_otp", "roxy_login", "roxy_navigation", "roxy_open", "roxy_session",
    } else "openai_auth" if refresh else "openai"
    if mailbox_code == "email_resource_invalid":
        component = "generic_api"
    if get_reason(code).specificity == "missing" and unknown_codes:
        if code not in {_GAP, unknown_codes[0]}:
            unknown_codes.append(code)
        code = unknown_codes[0]
        fields["upstream_code"] = code
    unknown_issues = [
        issue(value, stage=None, operation=None, component=component, fields={"upstream_code": value})
        for value in unknown_codes if value != code
    ]
    return {"primary": issue(code, stage=failure_stage, operation=operation, component=component,
                             fields=fields, exception=exception),
            "issues": unknown_issues, "actions": actions, "last_observed_stage": failure_stage}
