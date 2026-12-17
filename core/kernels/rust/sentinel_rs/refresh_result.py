"""Rust AT 刷新结果与 Python 稳定画像投影。"""
from __future__ import annotations


def _rust_refresh_result(*, email, checked_at, payload, remote_started):
    """把原生结果投影成与 protocol v3 同形的刷新结果。"""
    from core.auth.challenge import auth_result_for_operation

    ok = bool(payload.get("ok"))
    session = payload.get("session") if isinstance(payload.get("session"), dict) else {}
    methods = [str(item) for item in (payload.get("methods") or []) if str(item).strip()]
    if ok:
        result = {
            "ok": True,
            "status": "live",
            "checked_at": checked_at,
            "access_token": str(payload.get("access_token") or ""),
            "session": session,
            "proxy_used": payload.get("proxy_used"),
            "validation_method": "authenticated_session",
            "auth_method": "_".join(methods) or "rust",
            "live_check_driver": "rust",
            "session_reused": bool(payload.get("session_reused")),
            "password_auth_status": "verified" if "password" in methods else "skipped",
            "email_otp_status": "success" if "email_otp" in methods else "skipped",
            "mfa_status": "success" if "mfa" in methods else "skipped",
            "fallback_used": False,
            "remote_request_started": bool(remote_started or not payload.get("session_reused")),
            "session_cache_status": "not_applicable",
        }
    else:
        code = str(payload.get("error_code") or payload.get("error") or "protocol_rust_unknown_error")
        result = {
            "ok": False,
            "status": "deactivated" if str(payload.get("status") or "") == "deactivated" else "failed",
            "checked_at": checked_at,
            "error": code,
            "error_code": code,
            "error_category": str(payload.get("error_category") or "runtime"),
            "retryable": bool(payload.get("retryable")),
            "roxy_fallback_allowed": bool(payload.get("roxy_fallback_allowed")),
            "http_status": payload.get("http_status"),
            "auth_method": "rust",
            "live_check_driver": "rust",
            "remote_request_started": bool(remote_started or payload.get("remote_request_started")),
            "session_reused": False,
            "password_auth_status": "skipped",
            "email_otp_status": "skipped",
            "mfa_status": "skipped",
            "fallback_used": False,
        }
        diagnostics = payload.get("auth_diagnostics")
        diagnostics = dict(diagnostics) if isinstance(diagnostics, dict) else {}
        diagnostics.setdefault("operation", "rust_refresh")
        detail = str(payload.get("detail") or "").strip()
        if detail:
            diagnostics["detail"] = detail[:500]
        if diagnostics:
            result["auth_diagnostics"] = diagnostics
    result["auth"] = auth_result_for_operation(result, auth_method=result["auth_method"]).as_dict()
    return result


def _rust_profile(payload: dict, cached: dict) -> dict:
    """把原生指纹投影成 Python 稳定画像字段；旧二进制没有画像时沿用缓存。"""
    from core.storage.accounts.auth import _STABLE_PROFILE_FIELDS

    raw = payload.get("browser_profile")
    if isinstance(raw, dict) and raw:
        return {key: value for key, value in raw.items() if key in _STABLE_PROFILE_FIELDS}
    return dict(cached.get("browser_profile") or {})
