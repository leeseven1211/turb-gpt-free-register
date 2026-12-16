"""邮箱换绑 Recent Login；新 Cookie jar 继续交付原业务链。"""
from __future__ import annotations

import time
from urllib.parse import urlparse
from core.auth.email_guard import serialize_email_auth
from core.auth.protocol.session import BrowserSession


def _complete_recent_login_on_session(
    session: BrowserSession,
    email: str,
    final_url: str,
    otp_after_ts: float,
    *,
    email_source: str | None,
) -> tuple[dict, str]:
    """Finish a fresh protocol login after the authorize navigation."""
    from core.accounts.credentials import get_account_login_credentials
    from core.auth.protocol.auth_steps import (
        _complete_mfa, _extract_continue_url, _follow_and_fetch, _is_email_otp,
        _is_mfa, _open_offered_password_login, _password_verify,
    )

    from core.auth.protocol import login_steps

    password, totp_secret = get_account_login_credentials(str(email or "").strip())
    parsed = urlparse(str(final_url or ""))
    if (
        password
        and (parsed.hostname or "").lower() == "auth.openai.com"
        and parsed.path.rstrip("/").lower() == "/email-verification"
    ):
        # 换绑重认证复用密码入口，并保留完成登录的同一会话继续提交换绑。
        final_url = _open_offered_password_login(
            session,
            str(final_url),
            allow_standard_route=True,
            require_standard_route=False,
        )
        parsed = urlparse(final_url)
    final_host = (parsed.hostname or "").lower()
    final_path = parsed.path.rstrip("/").lower() or "/"

    if final_host == "auth.openai.com" and final_path == "/email-verification":
        validate_result = login_steps._validate_with_retry(
            session,
            email,
            otp_after_ts,
            email_source=email_source,
        )
        continue_url = _extract_continue_url(validate_result)
        if _is_mfa(validate_result, continue_url):
            if not totp_secret:
                raise RuntimeError("Recent Login 需要 TOTP，但账号未保存 TOTP 密钥")
            session_info, _ = _complete_mfa(
                session,
                validate_result,
                continue_url,
                totp_secret,
            )
            return session_info, "email_otp_mfa"
        return (
            _follow_and_fetch(
                session,
                continue_url,
                referer="https://auth.openai.com/email-verification",
            ),
            "email_otp",
        )

    if final_host == "auth.openai.com" and final_path.startswith("/mfa-challenge"):
        if not totp_secret:
            raise RuntimeError("Recent Login 需要 TOTP，但账号未保存 TOTP 密钥")
        session_info, _ = _complete_mfa(
            session,
            {"continue_url": str(final_url)},
            str(final_url),
            totp_secret,
        )
        return session_info, "mfa_totp"

    if final_host != "auth.openai.com" or final_path != "/log-in/password":
        raise RuntimeError(
            f"Recent Login 落点不受支持：host={final_host or 'unknown'} path={final_path}"
        )
    if not password:
        raise RuntimeError("Recent Login 进入密码页，但账号未保存 OpenAI 登录密码")

    password_result = _password_verify(session, password)
    continue_url = _extract_continue_url(password_result)
    if _is_mfa(password_result, continue_url):
        if not totp_secret:
            raise RuntimeError("Recent Login 需要 TOTP，但账号未保存 TOTP 密钥")
        return _complete_mfa(
            session,
            password_result,
            continue_url,
            totp_secret,
        )
    if _is_email_otp(password_result, continue_url):
        validate_result = login_steps._validate_with_retry(
            session,
            email,
            otp_after_ts,
            email_source=email_source,
        )
        email_continue_url = _extract_continue_url(validate_result)
        if _is_mfa(validate_result, email_continue_url):
            if not totp_secret:
                raise RuntimeError("Recent Login 需要 TOTP，但账号未保存 TOTP 密钥")
            session_info, _ = _complete_mfa(
                session,
                validate_result,
                email_continue_url,
                totp_secret,
            )
            return session_info, "password_email_otp_mfa"
        return (
            _follow_and_fetch(
                session,
                email_continue_url,
                referer="https://auth.openai.com/email-verification",
            ),
            "password_email_otp",
        )
    if continue_url:
        return (
            _follow_and_fetch(
                session,
                continue_url,
                referer="https://auth.openai.com/log-in/password",
            ),
            "password",
        )
    raise RuntimeError("Recent Login 密码验证响应缺少后续认证地址")


@serialize_email_auth
def perform_recent_login(
    session: BrowserSession,
    email: str,
    *,
    email_source: str | None = None,
    access_token: str | None = None,
) -> dict:
    """Build a fresh cookie session and complete a protocol-only login.

    A new access token is not sufficient for the change-email endpoint: the
    follow-up request must use the same fresh Cookie Jar that completed the
    login.  This mirrors the public implementation while retaining this
    project's stable account identity and durable task boundaries.
    """
    del access_token  # Kept in the signature for compatibility with callers.
    from core.auth.protocol import login_steps

    selected_proxy = getattr(session, "proxy", None)
    # Recent Login 属于当前邮箱换绑认证链。预检失败时只允许在同一已领取
    # 线路上由预检函数重建会话重试；不能在认证链中途改成直连或另一条线路。
    fresh_session, authorize_url = login_steps._network_preflight_with_retry(
        str(email or "").strip(),
        selected_proxy,
        identity=login_steps._session_identity_payload(session),
    )
    otp_after_ts = time.time()
    final_url = login_steps.follow_authorize(fresh_session, authorize_url)
    dead_code = login_steps.detect_account_unusable_text(final_url)
    if dead_code:
        raise login_steps.AccountUnusableError(f"账号已废弃（{dead_code}）", error_code=dead_code)
    session_info, auth_method = login_steps._complete_recent_login_on_session(
        fresh_session,
        str(email or "").strip(),
        str(final_url or ""),
        otp_after_ts,
        email_source=email_source,
    )
    fresh_token = str((session_info or {}).get("accessToken") or "").strip()
    if not fresh_token:
        raise RuntimeError("Recent Login 未获取到新的 access_token")
    login_steps._warm_authenticated_session(fresh_session, fresh_token)
    try:
        session.session.close()
    except Exception:
        pass
    return {
        "access_token": fresh_token,
        "reauthenticated": True,
        "auth_method": auth_method,
        "protocol_session": fresh_session,
    }
