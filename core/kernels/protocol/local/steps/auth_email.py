"""邮箱认证完成与受控会话准备步骤；沿用显式依赖。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class CompleteEmailOtpDependencies:
    """Capabilities resolved by the domain at this invocation."""
    AccountUnusableError: Any
    ProtocolV2AuthError: Any
    _EMAIL_PATH: Any
    _extract_continue_url: Any
    _follow_and_fetch: Any
    _is_mfa: Any
    _record_completed: Any
    _validate_with_retry: Any
    logger: Any
    otp_failure_diagnostics: Any

def _complete_email_otp(session, email: str, after_ts: float, *, auth_method: str, _deps: CompleteEmailOtpDependencies) -> tuple[dict, str]:
    AccountUnusableError = _deps.AccountUnusableError
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    _EMAIL_PATH = _deps._EMAIL_PATH
    _extract_continue_url = _deps._extract_continue_url
    _follow_and_fetch = _deps._follow_and_fetch
    _is_mfa = _deps._is_mfa
    _record_completed = _deps._record_completed
    _validate_with_retry = _deps._validate_with_retry
    logger = _deps.logger
    otp_failure_diagnostics = _deps.otp_failure_diagnostics
    try:
        result = _validate_with_retry(session, email, after_ts)
        _record_completed(session, "email_otp")
        continue_url = _extract_continue_url(result)
        if _is_mfa(result, continue_url):
            # The email OTP response may itself hand off to MFA.  The caller
            # provides the secret through the outer state machine in that case.
            return result, auth_method
        return _follow_and_fetch(session, continue_url, referer=_EMAIL_PATH), auth_method
    except ProtocolV2AuthError:
        raise
    except AccountUnusableError:
        raise
    except Exception as exc:
        error = ProtocolV2AuthError(
            "email_otp_failed",
            category="email",
            roxy_fallback_allowed=False,
        )
        error.diagnostics = otp_failure_diagnostics(exc)
        logger.warning(
            "[查活][Protocol v2] 邮箱验证码阶段失败：operation=%s failure_kind=%s mailbox_error_code=%s exception_type=%s",
            error.diagnostics["operation"], error.diagnostics["failure_kind"],
            error.diagnostics.get("mailbox_error_code", "-"), error.diagnostics["exception_type"],
        )
        raise error from exc

@dataclass(frozen=True)
class StartEmailSessionDependencies:
    """Capabilities resolved by the domain at this invocation."""
    time: Any
    ProtocolV2AuthError: Any
    _network_preflight_with_retry: Any
    detect_account_unusable_text: Any
    follow_authorize: Any

def _start_email_session(email: str, proxy: str | None, *, identity=None, context_recorder=None, session_adapter=None, _deps: StartEmailSessionDependencies):
    """Start one fresh auth session for a controlled email fallback."""
    time = _deps.time
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    _network_preflight_with_retry = _deps._network_preflight_with_retry
    detect_account_unusable_text = _deps.detect_account_unusable_text
    follow_authorize = _deps.follow_authorize
    session = None
    try:
        session, authorize_url = _network_preflight_with_retry(
            email,
            proxy,
            max_attempts=1,
            identity=identity,
            context_recorder=context_recorder,
        )
        if callable(session_adapter):
            session = session_adapter(session)
        after_ts = time.time()
        final_url = follow_authorize(session, authorize_url)
        dead_code = detect_account_unusable_text(final_url)
        if dead_code:
            raise ProtocolV2AuthError("account_deactivated", category="account", roxy_fallback_allowed=False)
        final_url_text = str(final_url or "").lower()
        if "email-verification" in final_url_text:
            # The authorize flow has already established the email challenge.  Do
            # not issue a second send request here; the OTP waiter starts from the
            # timestamp captured before the redirect.
            return session, after_ts
        if "/log-in/password" in final_url_text:
            # A password page is not an email challenge.  The browser UI may offer
            # an explicit "use a one-time code" action, but the protocol adapter
            # has no safe, version-stable action for that UI state.  In particular,
            # /api/accounts/email-otp/send from this page can redirect to /error.
            raise ProtocolV2AuthError(
                "passwordless_fallback_unavailable",
                category="auth",
                roxy_fallback_allowed=False,
            )
        raise ProtocolV2AuthError(
            "auth_page_unknown",
            category="response",
            roxy_fallback_allowed=False,
        )
    except BaseException:
        if context_recorder is not None and session is not None:
            context_recorder.finish_session(session, status="failed", result_code="email_session_start_failed")
        try:
            if session is not None:
                session.session.close()
        except Exception:
            pass
        raise
