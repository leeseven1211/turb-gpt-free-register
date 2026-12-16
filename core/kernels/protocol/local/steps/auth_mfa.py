"""TOTP 挑战、验证及认证完成步骤；不拥有任务与存储。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class MfaIssueChallengeDependencies:
    """Capabilities resolved by the domain at this invocation."""
    _MFA_PATH: Any
    _post_json: Any

def _mfa_issue_challenge(session, factor_id: str, *, _deps: MfaIssueChallengeDependencies) -> dict:
    _MFA_PATH = _deps._MFA_PATH
    _post_json = _deps._post_json
    headers = session.get_auth_headers(referer=_MFA_PATH)
    headers.pop("openai-sentinel-token", None)
    headers.pop("openai-sentinel-so-token", None)
    return _post_json(
        session,
        "https://auth.openai.com/api/accounts/mfa/issue_challenge",
        headers=headers,
        payload={"id": factor_id, "type": "totp", "force_fresh_challenge": False},
        operation="mfa_issue_challenge",
    )

@dataclass(frozen=True)
class MfaVerifyDependencies:
    """Capabilities resolved by the domain at this invocation."""
    ProtocolV2AuthError: Any
    _MFA_PATH: Any
    _post_json: Any

def _mfa_verify(session, factor_id: str, code: str, *, _deps: MfaVerifyDependencies) -> dict:
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    _MFA_PATH = _deps._MFA_PATH
    _post_json = _deps._post_json
    if not code:
        raise ProtocolV2AuthError("mfa_code_missing", category="configuration", roxy_fallback_allowed=False)
    headers = session.get_auth_headers(referer=_MFA_PATH)
    headers.pop("openai-sentinel-token", None)
    headers.pop("openai-sentinel-so-token", None)
    return _post_json(
        session,
        "https://auth.openai.com/api/accounts/mfa/verify",
        headers=headers,
        payload={"id": factor_id, "type": "totp", "code": code},
        operation="mfa_verify",
    )

@dataclass(frozen=True)
class TotpCodeDependencies:
    """Capabilities resolved by the domain at this invocation."""
    time: Any
    ProtocolV2AuthError: Any
    pyotp: Any

def _totp_code(secret: str, *, _deps: TotpCodeDependencies) -> str:
    time = _deps.time
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    pyotp = _deps.pyotp
    if not secret:
        raise ProtocolV2AuthError(
            "mfa_secret_missing",
            category="configuration",
            roxy_fallback_allowed=False,
        )
    # Do not submit in the last six seconds of a 30-second TOTP window.
    remaining = 30.0 - (time.time() % 30.0)
    if remaining < 6.0:
        time.sleep(remaining + 0.5)
    try:
        return pyotp.TOTP(secret).now()
    except Exception as exc:
        raise ProtocolV2AuthError(
            "mfa_secret_invalid",
            category="configuration",
            roxy_fallback_allowed=False,
        ) from exc

@dataclass(frozen=True)
class CompleteMfaDependencies:
    """Capabilities resolved by the domain at this invocation."""
    ProtocolV2AuthError: Any
    _MFA_PATH: Any
    _extract_continue_url: Any
    _extract_factor_id: Any
    _follow_and_fetch: Any
    _mfa_issue_challenge: Any
    _mfa_verify: Any
    _record_completed: Any
    _totp_code: Any

def _complete_mfa(session, result: dict, continue_url: str, secret: str, *, _deps: CompleteMfaDependencies) -> tuple[dict, str]:
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    _MFA_PATH = _deps._MFA_PATH
    _extract_continue_url = _deps._extract_continue_url
    _extract_factor_id = _deps._extract_factor_id
    _follow_and_fetch = _deps._follow_and_fetch
    _mfa_issue_challenge = _deps._mfa_issue_challenge
    _mfa_verify = _deps._mfa_verify
    _record_completed = _deps._record_completed
    _totp_code = _deps._totp_code
    factor_id = _extract_factor_id(result, continue_url)
    if not factor_id:
        raise ProtocolV2AuthError("mfa_factor_missing", category="response", roxy_fallback_allowed=False)
    _mfa_issue_challenge(session, factor_id)
    mfa_result = _mfa_verify(session, factor_id, _totp_code(secret))
    _record_completed(session, "totp")
    mfa_continue_url = _extract_continue_url(mfa_result) or continue_url
    session_info = _follow_and_fetch(
        session,
        mfa_continue_url,
        referer=f"{_MFA_PATH}/{factor_id}",
    )
    return session_info, "password_mfa_totp"
