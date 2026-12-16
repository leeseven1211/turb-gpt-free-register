"""统一认证状态机中的独立挑战步骤。"""
from __future__ import annotations


def _before_auth_navigation_failure(error):
    """认证提交前的导航失败不能冒充已提交或未知密码回执。"""
    diagnostics = getattr(error, "diagnostics", {}) or {}
    if diagnostics.get("target_host") and (diagnostics["target_host"] != "auth.openai.com"
            or diagnostics.get("target_path") not in {"/log-in/password", "/email-verification"}):
        return
    error.mutation_submitted = error.action_dispatched = False
    status = diagnostics.get("http_status")
    if error.category == "network" and (status is None or int(status) >= 500):
        error.roxy_fallback_allowed = True


def _email_otp(session, email, *, _deps):
    """保留 AT 恢复作用域内的取码与结构化提交边界。"""
    requested_at = _deps.time.time()
    scope = _deps.current_scope() if callable(_deps.current_scope) else None
    if scope is not None:
        def validate_current_code(code):
            return _deps._post_json(
                session, _deps._AUTH + "/api/accounts/email-otp/validate",
                headers=session.get_auth_headers(referer=_deps._AUTH + "/email-verification"),
                payload={"code": code}, operation="email_otp_validate",
            )

        try:
            return _deps._validate_with_retry(
                session, email, requested_at, at_validator=validate_current_code,
            )
        except (_deps.OperationCancelled, _deps.OperationLeaseLost, _deps.ProtocolV2AuthError):
            raise
        except Exception as exc:
            _deps._reraise_control(exc)
            error = _deps._error("email_otp_failed", category="email")
            error.diagnostics = _deps.otp_failure_diagnostics(exc)
            raise error from exc
    _deps.send_email_otp(session)
    try:
        code = _deps.wait_for_otp(email, after_ts=requested_at)
    except (_deps.OperationCancelled, _deps.OperationLeaseLost, _deps.ProtocolV2AuthError):
        raise
    except Exception as exc:
        _deps._reraise_control(exc)
        error = _deps._error("email_otp_failed", category="email")
        error.diagnostics = _deps.otp_failure_diagnostics(exc)
        raise error from None
    return _deps._post_json(
        session, _deps._AUTH + "/api/accounts/email-otp/validate",
        headers=session.get_auth_headers(referer=_deps._AUTH + "/email-verification"),
        payload={"code": code}, operation="email_otp_validate",
    )


def _mfa(session, payload, url, secret, *, _deps):
    if not secret:
        raise _deps._error("mfa_secret_missing", category="configuration")
    # 页面 URL 携带本次 challenge 的上下文，提交前先同步到当前会话。
    observe_url = getattr(session, "observe_url", None)
    if callable(observe_url):
        observe_url(url, source="mfa")
    factor = _deps._factor(payload, url)
    _deps._mfa_issue_challenge(session, factor)
    return _deps._mfa_verify(session, factor, _deps._totp_code(secret))


def _offered_password(session, url, email, *, required, _deps):
    """只探测一次已有密码入口，绝不在这里重放密码提交。"""
    try:
        offered = _deps._follow(session, _deps._AUTH + "/log-in/password", referer=url)
    except (_deps.OperationCancelled, _deps.OperationLeaseLost):
        raise
    except _deps.ProtocolV2AuthError as exc:
        _deps._reraise_control(exc)
        _before_auth_navigation_failure(exc)
        diagnostics = getattr(exc, "diagnostics", {}) or {}
        status = diagnostics.get("http_status")
        if exc.code != "auth_navigation_failed" or int(status or 0) != 404:
            raise
        if _deps.account_email_is_invalid(email):
            raise _deps._error("password_login_unavailable", category="auth") from exc
        offered = ""
    except Exception as exc:
        _deps._reraise_control(exc)
        raise
    if _deps.urlparse(offered).path.rstrip("/") == "/log-in/password":
        return offered
    if _deps.account_email_is_invalid(email):
        raise _deps._error("password_login_unavailable", category="auth")
    if required:
        raise _deps._error("password_verification_required", category="auth")
    return ""


def _stage(payload, url, *, _deps):
    page = payload.get("page") or {}
    kind = str(page.get("type") or "").lower() if isinstance(page, dict) else ""
    path = _deps.urlparse(url).path.rstrip("/").lower() if url else ""
    if kind in {"about_you", "about-you", "create_account", "create-account"} or path in {
        "/about-you", "/create-account/password", "/create-account",
    }:
        raise _deps._error("account_profile_required", category="account")
    if "mfa" in kind or path.startswith("/mfa-challenge"):
        return "mfa"
    if kind == "workspace" or path == "/workspace":
        return "workspace"
    if path == "/log-in/password" or kind in {"password", "login_password", "password_verify"}:
        return "password"
    if path == "/email-verification" or kind in {"email_otp", "email_verification"}:
        return "email_otp"
    if url:
        return "callback"
    raise _deps._error("auth_page_unknown", category="response")
