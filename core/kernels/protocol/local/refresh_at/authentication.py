"""使用显式能力完成有界的统一协议认证。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .authentication_steps import _before_auth_navigation_failure, _email_otp, _mfa, _offered_password, _stage


@dataclass(frozen=True)
class AuthenticateDependencies:
    """由领域入口为本次认证提供的能力。"""
    time: Any
    urlparse: Any
    OperationCancelled: Any
    OperationLeaseLost: Any
    ProtocolV2AuthError: Any
    _AUTH: Any
    _client_auth_context: Any
    _continue: Any
    _error: Any
    _factor: Any
    _follow: Any
    _mfa_issue_challenge: Any
    _mfa_verify: Any
    _password_verify: Any
    _post_json: Any
    _read_session: Any
    _reraise_control: Any
    _totp_code: Any
    _validate_with_retry: Any
    _workspace: Any
    account_email_is_invalid: Any
    otp_failure_diagnostics: Any
    send_email_otp: Any
    wait_for_otp: Any
    current_scope: Any = None
    _complete_callback: Any = None


def _authenticate(
    session, initial_url, *, email, target, password, secret, progress,
    require_password=False, allow_password_email_fallback=False, email_fallback=False,
    _deps: AuthenticateDependencies,
):
    """只完成一个会话；明确密码拒绝后的新会话由领域入口负责。"""
    if require_password and not password:
        raise _deps._error("password_missing", category="configuration")
    try:
        url = _deps._follow(session, initial_url)
    except _deps.ProtocolV2AuthError as error:
        _deps._reraise_control(error)
        _before_auth_navigation_failure(error)
        raise
    payload = {"continue_url": url}
    methods, seen = progress["methods"], set()
    password_probe_attempted = False
    password_verified = False
    for _ in range(8):
        context = _deps._client_auth_context(session, payload)
        if context:
            payload = {**payload, "oai-client-auth-session": context}
        url = _deps._continue(payload)
        stage = _stage(payload, url, _deps=_deps)
        if email_fallback and not seen and stage != "email_otp":
            raise _deps._error("passwordless_fallback_unavailable" if stage == "password" else "auth_page_unknown", category="auth")
        if stage == "email_otp" and password and "password" not in seen and not password_probe_attempted:
            password_probe_attempted = True
            offered = _offered_password(session, url, email, required=require_password, _deps=_deps)
            if offered:
                payload = {"continue_url": offered}
                continue
        if stage == "email_otp" and _deps.account_email_is_invalid(email):
            if "password" in seen:
                raise _deps._error("email_verification_required", category="email")
            if not password:
                raise _deps._error("password_missing", category="configuration")
            raise _deps._error("password_login_unavailable", category="auth")
        if stage in seen:
            raise _deps._error("auth_challenge_loop", category="response")
        seen.add(stage)
        progress["attempted"] = stage
        if stage == "password":
            if not password:
                raise _deps._error("password_missing", category="configuration")
            payload = _deps._password_verify(session, password)
            password_verified = True
            methods.append("password")
        elif stage == "email_otp":
            if require_password and not password_verified:
                raise _deps._error("password_verification_required", category="auth")
            payload = _email_otp(session, email, _deps=_deps)
            methods.append("email_otp")
        elif stage == "mfa":
            payload = _mfa(session, payload, url, secret, _deps=_deps)
            methods.append("mfa")
        elif stage == "workspace":
            payload = _deps._post_json(
                session, _deps._AUTH + "/api/accounts/workspace/select",
                headers=session.get_auth_headers(referer=url or _deps._AUTH + "/workspace"),
                payload={"workspace_id": _deps._workspace(payload, target)}, operation="workspace_select",
            )
        else:
            if require_password and not password_verified:
                raise _deps._error("password_verification_required", category="auth")
            if callable(_deps._complete_callback):
                return _deps._complete_callback(session, url), methods or ["existing_session"]
            final = _deps._follow(session, url)
            final_path = _deps.urlparse(final).path.rstrip("/").lower()
            if final_path in {"/about-you", "/log-in/password", "/email-verification", "/workspace"} or final_path.startswith("/mfa-challenge"):
                payload = {"continue_url": final}
                seen.discard("callback")
                continue
            if _deps.urlparse(final).hostname != "chatgpt.com":
                raise _deps._error("auth_page_unknown", category="response")
            if require_password and not password_verified:
                raise _deps._error("password_verification_required", category="auth")
            return _deps._read_session(session, cached=False), methods or ["existing_session"]
    raise _deps._error("auth_challenge_loop", category="response")
