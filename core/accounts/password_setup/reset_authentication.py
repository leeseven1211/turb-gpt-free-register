"""改密前登录状态刷新、同期登录预检和候选密码认证。"""
from __future__ import annotations

import json
from contextlib import nullcontext
from types import ModuleType
from urllib.parse import urlparse

from contracts.operation_drivers import REFRESH_AT_LEGACY_ALIASES


def refresh_before_reset(
    entry: ModuleType,
    email: str,
    *,
    proxy,
    proxy_supplier,
    account: dict | None = None,
    password_override: str | None = None,
    refresh_driver: str | None = None,
    authenticated_context: dict | None = None,
) -> dict | None:
    """AT 过期/缺失时先刷新一次；成功返回 None，失败返回错误字典。

    沿用明确配置的刷新驱动与可用设备资料，不将普通刷新当成严格重放证明。
    """
    from core.accounts.liveness import service as live_service
    from core.accounts.credentials import (
        get_account_totp_secret_candidate, override_account_login_credentials,
    )

    try:
        driver = refresh_driver or live_service._resolve_refresh_driver(None)
        driver = REFRESH_AT_LEGACY_ALIASES.get(driver, driver)
        runner = live_service._refresh_execution_runner(driver)
        credentials = (
            override_account_login_credentials(
                email, password_override, get_account_totp_secret_candidate(account),
            )
            if password_override and isinstance(account, dict)
            else nullcontext()
        )
        def capture(result, active_session):
            if isinstance(authenticated_context, dict) and isinstance(result, dict) and result.get("ok"):
                if active_session is not None:
                    from core.auth.protocol.session_state_steps import _cookie_payload

                    authenticated_context.update(_cookie_payload(active_session, result.get("session") or {}))
                elif isinstance(result.get("_protocol_session"), dict):
                    authenticated_context.update(result["_protocol_session"])
            return result

        with credentials:
            options = {} if driver == "browser_roxy" else {"proxy_supplier": proxy_supplier}
            if isinstance(authenticated_context, dict):
                options["on_authenticated"] = capture
                if driver in {"rust", "protocol"}:
                    options["persist_session"] = False
            result = runner(email, proxy=proxy, on_remote_request_started=None, **options)
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
        raise
    except Exception as exc:  # noqa: BLE001
        return entry._error(
            "password_change_session_required", "network",
            message=f"改密前刷新 AT 失败：{type(exc).__name__}",
            retryable=True, stage="pre_login", mutation_submitted=False,
        )
    if not isinstance(result, dict) or not result.get("ok"):
        code = str((result or {}).get("error") or "password_change_session_required")
        if code in {"password_change_required", "password_reset_required"}:
            entry.logger.info("[改密] 服务端要求先重置密码，继续接码重置")
            return None
        return entry._error(code, str((result or {}).get("error_category") or "network"),
                      message=str((result or {}).get("error") or "改密前刷新 AT 未成功"),
                      retryable=bool((result or {}).get("retryable")),
                      stage="pre_login", mutation_submitted=False)
    return None


def run_password_verification(
    entry: ModuleType,
    email: str,
    password: str,
    *,
    account: dict,
    proxy,
    proxy_supplier,
    identity: dict | None = None,
    refresh_driver: str | None = None,
    checkpoint=None,
) -> dict:
    """用本轮候选密码重新认证，并返回带密码证据的结果。"""
    from core.accounts.liveness import service as live_service
    from core.accounts.credentials import (
        get_account_totp_secret_candidate, override_account_login_credentials,
    )
    from core.auth.protocol.session_state_steps import _cookie_payload
    if callable(checkpoint):
        checkpoint()
    driver = refresh_driver or live_service._resolve_refresh_driver(None)
    # 这是本轮候选验证的新认证请求；历史 Python 名称只在这里归一为统一入口。
    driver = REFRESH_AT_LEGACY_ALIASES.get(driver, driver)
    runner = live_service._refresh_execution_runner(driver)

    def authenticated(result, active_session):
        if callable(checkpoint):
            checkpoint()
        if isinstance(result, dict) and result.get("ok") and active_session is not None:
            try:
                result["_protocol_session"] = _cookie_payload(active_session, result.get("session") or {})
            except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
                raise
            except Exception as exc:
                from core.auth.protocol.auth_errors import _reraise_control

                _reraise_control(exc)
                result["_session_capture_error"] = type(exc).__name__
        return result

    options = {"on_authenticated": authenticated}
    if identity and driver in {"protocol", "rust"}:
        options["identity"] = identity
    if driver in {"protocol", "rust"}:
        options["persist_session"] = False
        options["reuse_session"] = False
    if driver == "protocol":
        options["allow_password_email_fallback"] = False
        options["require_password"] = True
    if driver != "browser_roxy":
        options["proxy_supplier"] = proxy_supplier
    with override_account_login_credentials(
        email, password, get_account_totp_secret_candidate(account),
    ):
        return runner(email, proxy=proxy, **options)


def prime_login_required_reset(
    entry: ModuleType,
    session, *, email: str, password: str, landing: str,
) -> None:
    """Prime the login-required reset state on the same auth session.

    OpenAI answers a saved-password login with HTTP 401
    ``password_reset_required``.  The subsequent /reset-password
    send-otp call is only accepted when it runs on that same session;
    starting a fresh forgot-password session returns ``invalid_auth_step``.
    """
    if not str(password or "").strip():
        raise entry.ProtocolPasswordResetError(
            "password_missing", "登录后重置密码需要已保存的账号密码",
            stage="login_password", category="configuration",
            cause_code="password_missing",
        )
    path = urlparse(str(landing or "")).path.rstrip("/")
    if path != "/log-in/password":
        response = session.get(
            entry._AUTH + "/log-in/password",
            headers=session.get_auth_navigate_headers(referer=str(landing or entry._AUTH + "/")),
            allow_redirects=True,
        )
        status = int(getattr(response, "status_code", 0) or 0)
        if status != 200 or urlparse(str(getattr(response, "url", "") or "")).path.rstrip("/") != "/log-in/password":
            raise entry.ProtocolPasswordResetError(
                "password_reset_login_page_unconfirmed",
                "未能进入登录密码页，登录后重置流程尚未开始",
                stage="login_password", cause_code="login_page_unconfirmed",
                detail={"http_status": status},
            )
    try:
        sentinel = entry.request_sentinel_token(session, "password_verify")
        sentinel_header, so_header = entry.build_sentinel_header(session, sentinel, "password_verify")
    except Exception as exc:
        raise entry.ProtocolPasswordResetError(
            "password_reset_login_sentinel_failed",
            "登录后重置流程的 sentinel 获取失败，未提交密码",
            stage="login_password", category="network",
            cause_code="password_sentinel_failed", retryable=True,
        ) from exc
    headers = session.get_auth_headers(referer=entry._AUTH + "/log-in/password")
    headers["openai-sentinel-token"] = sentinel_header
    if so_header:
        headers["openai-sentinel-so-token"] = so_header
    try:
        response = session.post(
            entry._AUTH + "/api/accounts/password/verify",
            headers=headers,
            data=json.dumps({"password": password}, separators=(",", ":")),
            allow_redirects=False,
        )
    except Exception as exc:
        raise entry.ProtocolPasswordResetError(
            "password_reset_login_request_unknown",
            "登录后重置流程的密码校验请求未完成，结果未知",
            stage="login_password", category="network",
            cause_code="password_verify_request_unknown", retryable=True,
            request_unknown=True,
        ) from exc
    status = int(getattr(response, "status_code", 0) or 0)
    try:
        payload = response.json() if getattr(response, "text", "") else {}
    except Exception:
        payload = {}
    error = payload.get("error") if isinstance(payload, dict) else None
    code = (
        str((error or {}).get("code") or "")
        if isinstance(error, dict)
        else str((payload or {}).get("code") or "")
        if isinstance(payload, dict) else ""
    )
    if status == 401 and code in {"password_reset_required", "password_change_required"}:
        return
    if 200 <= status < 300:
        raise entry.ProtocolPasswordResetError(
            "password_reset_not_required",
            "登录密码已直接通过，当前账号不需要登录后重置密码",
            stage="login_password", cause_code="password_reset_not_required",
        )
    raise entry.ProtocolPasswordResetError(
        "password_reset_login_rejected",
        "登录后重置流程的前置密码校验被远端拒绝",
        stage="login_password", cause_code=code or f"http_{status}",
        detail={"http_status": status, **({"remote_error_code": code} if code else {})},
    )
