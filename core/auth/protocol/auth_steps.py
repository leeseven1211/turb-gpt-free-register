"""密码、MFA 与邮箱挑战的无版本共用方法；不拥有账号任务。"""
from __future__ import annotations

import json
import logging
import time
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
import pyotp

from core.auth.protocol.auth_errors import (
    ProtocolAuthError, ProtocolV2AuthError, _mark_auth_submission, _request_diagnostics,
    _request_error, _response_status, _response_text, _reraise_control,
)
from core.auth.protocol.auth_projection import (
    _now, _extract_continue_url, _page_type, _extract_factor_id, _is_mfa, _is_email_otp,
)
from core.auth.protocol.auth_callback import (
    _AT_CALLBACK_CONTEXT, _record_completed, _callback_facts, _follow_and_fetch,
)
from core.auth.protocol.login_steps import _network_preflight_with_retry, _validate_with_retry
from core.accounts.liveness.protocol.otp_diagnostics import otp_failure_diagnostics
from core.auth.protocol.openai_auth import (
    AccountUnusableError, build_sentinel_header, detect_account_unusable_response_body,
    detect_account_unusable_text, follow_authorize, request_sentinel_token,
)
from core.accounts.export import fetch_session, follow_oauth_callback
from core.network.response_diagnostics import auth_error_from_body, safe_response_headers

logger = logging.getLogger("core.protocol_auth")
_PASSWORD_PATH = "https://auth.openai.com/log-in/password"
_MFA_PATH = "https://auth.openai.com/mfa-challenge"
_EMAIL_PATH = "https://auth.openai.com/email-verification"


def _post_json(session, url: str, *, headers: dict, payload: dict, operation: str) -> dict:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_requests import _post_json as execute, PostJsonDependencies
    dependencies = PostJsonDependencies(
        json=json,
        ProtocolV2AuthError=ProtocolV2AuthError,
        _mark_auth_submission=_mark_auth_submission,
        _request_diagnostics=_request_diagnostics,
        _request_error=_request_error,
        _response_status=_response_status,
    )
    return execute(session, url, headers=headers, payload=payload, operation=operation, _deps=dependencies)


def _password_verify(session, password: str) -> dict:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_requests import _password_verify as execute, PasswordVerifyDependencies
    dependencies = PasswordVerifyDependencies(
        ProtocolV2AuthError=ProtocolV2AuthError,
        _PASSWORD_PATH=_PASSWORD_PATH,
        _post_json=_post_json,
        _request_diagnostics=_request_diagnostics,
        _response_status=_response_status,
        build_sentinel_header=build_sentinel_header,
        request_sentinel_token=request_sentinel_token,
    )
    return execute(session, password, _deps=dependencies)


def _mfa_issue_challenge(session, factor_id: str) -> dict:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_mfa import _mfa_issue_challenge as execute, MfaIssueChallengeDependencies
    dependencies = MfaIssueChallengeDependencies(
        _MFA_PATH=_MFA_PATH,
        _post_json=_post_json,
    )
    return execute(session, factor_id, _deps=dependencies)


def _mfa_verify(session, factor_id: str, code: str) -> dict:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_mfa import _mfa_verify as execute, MfaVerifyDependencies
    dependencies = MfaVerifyDependencies(
        ProtocolV2AuthError=ProtocolV2AuthError,
        _MFA_PATH=_MFA_PATH,
        _post_json=_post_json,
    )
    return execute(session, factor_id, code, _deps=dependencies)


def _totp_code(secret: str) -> str:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_mfa import _totp_code as execute, TotpCodeDependencies
    dependencies = TotpCodeDependencies(
        time=time,
        ProtocolV2AuthError=ProtocolV2AuthError,
        pyotp=pyotp,
    )
    return execute(secret, _deps=dependencies)


def _complete_mfa(session, result: dict, continue_url: str, secret: str) -> tuple[dict, str]:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_mfa import _complete_mfa as execute, CompleteMfaDependencies
    dependencies = CompleteMfaDependencies(
        ProtocolV2AuthError=ProtocolV2AuthError,
        _MFA_PATH=_MFA_PATH,
        _extract_continue_url=_extract_continue_url,
        _extract_factor_id=_extract_factor_id,
        _follow_and_fetch=_follow_and_fetch,
        _mfa_issue_challenge=_mfa_issue_challenge,
        _mfa_verify=_mfa_verify,
        _record_completed=_record_completed,
        _totp_code=_totp_code,
    )
    return execute(session, result, continue_url, secret, _deps=dependencies)


def _complete_email_otp(session, email: str, after_ts: float, *, auth_method: str) -> tuple[dict, str]:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_email import _complete_email_otp as execute, CompleteEmailOtpDependencies
    dependencies = CompleteEmailOtpDependencies(
        AccountUnusableError=AccountUnusableError,
        ProtocolV2AuthError=ProtocolV2AuthError,
        _EMAIL_PATH=_EMAIL_PATH,
        _extract_continue_url=_extract_continue_url,
        _follow_and_fetch=_follow_and_fetch,
        _is_mfa=_is_mfa,
        _record_completed=_record_completed,
        _validate_with_retry=_validate_with_retry,
        logger=logger,
        otp_failure_diagnostics=otp_failure_diagnostics,
    )
    return execute(session, email, after_ts, auth_method=auth_method, _deps=dependencies)


def _start_email_session(
    email: str, proxy: str | None, *, identity=None, context_recorder=None, session_adapter=None,
):
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.auth_email import _start_email_session as execute, StartEmailSessionDependencies
    dependencies = StartEmailSessionDependencies(
        time=time,
        ProtocolV2AuthError=ProtocolV2AuthError,
        _network_preflight_with_retry=_network_preflight_with_retry,
        detect_account_unusable_text=detect_account_unusable_text,
        follow_authorize=follow_authorize,
    )
    return execute(email, proxy, identity=identity, context_recorder=context_recorder, session_adapter=session_adapter, _deps=dependencies)


def _open_offered_password_login(
    session,
    final_url: str,
    *,
    allow_standard_route: bool = True,
    require_standard_route: bool = True,
) -> str:
    """绑定共用步骤的明确能力，不拥有完整认证流程。"""
    from core.kernels.protocol.local.steps.password_navigation import _open_offered_password_login as execute, OpenOfferedPasswordLoginDependencies
    dependencies = OpenOfferedPasswordLoginDependencies(
        HTMLParser=HTMLParser,
        urljoin=urljoin,
        urlparse=urlparse,
        ProtocolV2AuthError=ProtocolV2AuthError,
        _EMAIL_PATH=_EMAIL_PATH,
        _PASSWORD_PATH=_PASSWORD_PATH,
        _request_diagnostics=_request_diagnostics,
        _response_status=_response_status,
        logger=logger,
    )
    return execute(
        session,
        final_url,
        allow_standard_route=allow_standard_route,
        require_standard_route=require_standard_route,
        _deps=dependencies,
    )
