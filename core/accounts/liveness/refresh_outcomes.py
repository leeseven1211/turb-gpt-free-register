"""从已有回执判断刷新 AT 的结果和远端提交证据。"""
from __future__ import annotations

from core.accounts.liveness.result_projection import _safe_refresh_cause_code


def _refresh_result_is_unknown(result: dict | None) -> bool:
    """A refresh response without remote confirmation must remain reconcilable."""
    value = result if isinstance(result, dict) else {}
    auth = value.get("auth") if isinstance(value.get("auth"), dict) else {}
    result_codes = [
        str(value.get(key) or "").strip().lower()
        for key in ("error_code", "status", "error")
    ]
    auth_codes = [
        str(auth.get(key) or "").strip().lower()
        for key in ("code", "status")
    ]
    markers = (
        "request_unknown", "password_result_unknown", "protocol_v2_unknown_error", "protocol_v3_unknown_error",
        "protocol_auth_unknown_error", "protocol_rust_unknown_error", "oauth_callback_failed",
    )
    return bool(
        value.get("request_unknown") or value.get("manual_reconcile") or value.get("reconcile_required") or
        any(any(marker in code for marker in markers) for code in result_codes)
        or (
            not _refresh_result_before_remote_boundary(value)
            and (
                auth.get("next_action") == "manual_reconcile"
                or any(any(marker in code for marker in markers) for code in auth_codes)
            )
        )
    )


def _unknown_refresh_response_observed(result: dict) -> bool:
    """页面错误不能冒充已经观测到认证 HTTP 响应。"""
    if result.get("error_code") in {
        "password_change_required", "password_page_error", "auth_operation_timeout", "auth_context_missing",
        "roxy_proxy_tunnel_failed",
        "roxy_password_prepare_timeout",
    }:
        return result.get("response_observed") is True
    return True


def _refresh_exception_is_unknown(exc: BaseException) -> bool:
    text = str(exc or "").strip().lower()
    return any(marker in text for marker in (
        "request_unknown", "password_result_unknown", "oauth_callback_failed",
        "protocol_auth_unknown_error", "protocol_v2_unknown_error", "protocol_v3_unknown_error", "protocol_rust_unknown_error",
    ))


def _refresh_result_before_remote_boundary(result: dict | None) -> bool:
    """判断刷新结果是否明确发生在远端认证边界之前。"""
    value = result if isinstance(result, dict) else {}
    if _refresh_result_not_submitted(value):
        return True
    if value.get("remote_request_started") is True:
        return False
    if value.get("remote_request_started") is False:
        return True
    codes = {
        str(value.get(key) or "").strip().lower()
        for key in ("error_code", "error", "status")
    }
    return bool(codes & {"auth_route_rejected", "network_preflight_failed"})


def _refresh_result_not_submitted(result: dict | None) -> bool:
    """只有适配器同时确认认证未提交和动作未派发，才能关闭旧请求边界。"""
    value = result if isinstance(result, dict) else {}
    return value.get("mutation_submitted") is False and value.get("action_dispatched") is False


def _refresh_result_is_no_mail(result: dict | None) -> bool:
    """只有明确的邮箱取码超时可按 AT 开关进入浏览器兜底。"""
    value = result if isinstance(result, dict) else {}
    diagnostics = value.get("auth_diagnostics")
    diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
    codes = {str(value.get(key) or "") for key in ("error", "error_code")}
    return bool(
        codes & {"email_otp_failed", "email_otp_no_mail"}
        and not _refresh_result_is_rejected(value)
        and (diagnostics.get("cause_operation") or diagnostics.get("operation")) == "email_otp"
        and (diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind")) == "no_mail"
        and diagnostics.get("mailbox_error_code") == "inbound_code_timeout"
    )


def _refresh_result_is_temporary_mailbox_failure(result: dict | None) -> bool:
    """收件请求的明确临时故障可尝试浏览器登录，不计为 OpenAI 线路故障。"""
    from core.accounts.liveness.protocol.otp_diagnostics import BUTLER_TRANSPORT_ERROR_CODES

    value = result if isinstance(result, dict) else {}
    diagnostics = value.get("auth_diagnostics")
    diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
    codes = {str(value.get(key) or "") for key in ("error", "error_code")}
    return bool(
        codes & {"email_otp_failed", "email_otp_no_mail"}
        and not _refresh_result_is_rejected(value)
        and (diagnostics.get("cause_operation") or diagnostics.get("operation")) == "email_otp"
        and diagnostics.get("mailbox_error_code") in BUTLER_TRANSPORT_ERROR_CODES
        and (diagnostics.get("cause_failure_kind") or diagnostics.get("failure_kind")) == "transport_error"
    )


def _is_proxy_transport_failure(result: dict | None) -> bool:
    """仅把明确的预检网络失败标记为代理故障。"""
    value = result if isinstance(result, dict) else {}
    codes = {str(value.get(key) or "").strip().lower() for key in ("error", "error_code")}
    return "network_preflight_failed" in codes


def _refresh_result_is_rejected(result: dict | None) -> bool:
    """Return true only for an explicit, safe remote rejection.

    A generic failed response can mean that the remote login was accepted but
    the response was lost.  Treating that as a normal failure would permit a
    second remote login, so only protocol/account rejection markers are
    allowed to close the remote-write checkpoint.
    """
    value = result if isinstance(result, dict) else {}
    if str(value.get("status") or "").strip().lower() == "deactivated":
        return True
    auth = value.get("auth") if isinstance(value.get("auth"), dict) else {}
    final_codes = {
        str(value.get(key) or "").strip().lower()
        for key in ("error_code", "error", "status")
    } | {
        str(auth.get(key) or "").strip().lower()
        for key in ("code", "status")
    }
    # 密码拒绝后进入邮箱兜底，后续失败并不能证明整条刷新已被远端拒绝。
    # 认证器会同时保留 password_auth_status=rejected，不能让这个步骤状态覆盖最终结果。
    if "password_rejected_email_fallback_failed" in final_codes:
        return False
    codes = [
        str(value.get(key) or "").strip().lower()
        for key in ("error_code", "error", "status", "password_auth_status")
    ] + [
        str(auth.get(key) or "").strip().lower()
        for key in ("code", "status", "password_auth_status")
    ]
    markers = (
        "account_deactivated",
        "password_rejected",
        "passwordless_fallback_unavailable",
        "email_verification_required",
    )
    return any(code in markers for code in codes if code)


def _mark_refresh_reconcile_required(result: dict | None, error: str | None = None) -> dict:
    value = dict(result) if isinstance(result, dict) else {}
    value.pop("request_unknown", None)
    value.update({
        "ok": False,
        "status": "failed",
        "reconcile_required": True,
        "manual_reconcile": True,
        "next_action": "manual_reconcile",
    })
    cause = _safe_refresh_cause_code(value)
    if str(value.get("error_code") or "").strip() == "request_unknown":
        value["error_code"] = cause or "remote_response_missing"
    if str(value.get("error") or "").strip() == "request_unknown":
        value["error"] = cause or "remote_response_missing"
    if error:
        value.setdefault("error", str(error)[:500])
    else:
        value.setdefault("error", "remote_response_missing")
    if _safe_refresh_cause_code(value) is None:
        value.setdefault("error_code", "remote_response_missing")
    return value
