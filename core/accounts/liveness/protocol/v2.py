"""Protocol v2 的兼容门面；完整 v2 刷新状态机已统一到 protocol 主线。"""
from __future__ import annotations

from core.auth.protocol.auth_errors import (
    ProtocolAuthError, ProtocolV2AuthError, _mark_auth_submission,
    _request_diagnostics, _request_error, _response_status, _response_text,
    _reraise_control,
)
from core.auth.protocol.auth_projection import (
    _now, _extract_continue_url, _page_type, _extract_factor_id, _is_mfa, _is_email_otp,
)
from core.auth.protocol.auth_callback import (
    _AT_CALLBACK_CONTEXT, _callback_facts, _follow_and_fetch, _record_completed,
)
from core.auth.protocol.auth_steps import (
    _complete_email_otp, _complete_mfa, _mfa_issue_challenge, _mfa_verify,
    _open_offered_password_login, _password_verify, _post_json, _start_email_session,
    _totp_code,
)
from core.auth.protocol.login_steps import _network_preflight_with_retry, _validate_with_retry


def refresh_access_token(email: str, **kwargs) -> dict:
    """旧 v2 入口的薄转发；不会再执行第二套认证状态机。"""
    from core.accounts.liveness.protocol.refresh import refresh_access_token as execute
    return execute(email, **kwargs)


__all__ = [
    "ProtocolAuthError", "ProtocolV2AuthError", "_AT_CALLBACK_CONTEXT",
    "_callback_facts", "_complete_email_otp", "_complete_mfa", "_extract_continue_url",
    "_extract_factor_id", "_follow_and_fetch", "_is_email_otp", "_is_mfa",
    "_mark_auth_submission", "_mfa_issue_challenge", "_mfa_verify",
    "_network_preflight_with_retry", "_now", "_open_offered_password_login",
    "_password_verify", "_post_json", "_reraise_control", "_request_diagnostics",
    "_request_error", "_response_status", "_response_text", "_start_email_session",
    "_totp_code", "_validate_with_retry", "_record_completed", "refresh_access_token",
]
