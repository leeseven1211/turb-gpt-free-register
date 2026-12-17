"""登录预检、OTP 与 Recent Login 的无版本共用入口。"""
from __future__ import annotations

import logging
import time
from datetime import datetime
from pathlib import Path
from typing import Callable

from config import openai_protocol as _protocol_cfg
from core.auth.protocol.session import BrowserSession
from core.auth.protocol.auth_errors import _reraise_control
from core.auth.protocol.chatgpt_auth import get_csrf_token, get_providers, probe_auth_session, signin_openai
from core.auth.protocol.openai_auth import (
    network_preflight, send_email_otp, validate_email_otp, EmailOtpInvalidError,
    AccountUnusableError, detect_account_unusable_text, follow_authorize,
)
from core.accounts.liveness.protocol.otp_delivery import ensure_initial_otp_sent as _ensure_at_otp_sent, resend_otp as _resend_at_otp
from core.accounts.liveness.protocol.otp_diagnostics import mark_otp_failure
from core.email.email_butler.client import EmailButlerClientError
from core.email.provider import wait_for_otp
from core.auth.humanize import delay as human_delay
from core.runtime.paths import task_log_root

logger = logging.getLogger("core.protocol_login")
_LOG_DIR = task_log_root()
_RETRYABLE_NETWORK_HINTS = (
    "403", "429", "502", "503", "504", "proxy", "socks", "timeout", "timed out",
    "connection", "closed", "reset",
)


def _is_retryable_network_error(exc: BaseException) -> bool:
    from core.network.at_transport_recovery import current_scope, exhausted, network_failure

    if current_scope() is not None:
        return not exhausted(exc) and network_failure(error=exc) is not None
    if isinstance(exc, AccountUnusableError):
        return False
    text = str(exc or "").lower()
    return any(h in text for h in _RETRYABLE_NETWORK_HINTS)


def _warm_protocol_login_context(session: BrowserSession) -> None:
    """绑定预检和 OTP 的明确能力，不选择刷新版本。"""
    from core.kernels.protocol.local.steps.login_bootstrap import _warm_protocol_login_context as execute, WarmProtocolLoginContextDependencies
    dependencies = WarmProtocolLoginContextDependencies(
        _clear_optional_bootstrap_circuit=_clear_optional_bootstrap_circuit,
        _protocol_cfg=_protocol_cfg,
        get_providers=get_providers,
        human_delay=human_delay,
        network_preflight=network_preflight,
        probe_auth_session=probe_auth_session,
    )
    return execute(session, _deps=dependencies)


def _clear_optional_bootstrap_circuit(session: BrowserSession) -> None:
    """绑定预检和 OTP 的明确能力，不选择刷新版本。"""
    from core.kernels.protocol.local.steps.login_bootstrap import _clear_optional_bootstrap_circuit as execute, ClearOptionalBootstrapCircuitDependencies
    dependencies = ClearOptionalBootstrapCircuitDependencies(
    )
    return execute(session, _deps=dependencies)


def _warm_authenticated_session(session: BrowserSession, access_token: str) -> None:
    """绑定预检和 OTP 的明确能力，不选择刷新版本。"""
    from core.kernels.protocol.local.steps.login_bootstrap import _warm_authenticated_session as execute, WarmAuthenticatedSessionDependencies
    dependencies = WarmAuthenticatedSessionDependencies(
        _clear_optional_bootstrap_circuit=_clear_optional_bootstrap_circuit,
        logger=logger,
        _reraise_control=_reraise_control,
    )
    return execute(session, access_token, _deps=dependencies)


def _session_identity_payload(session: BrowserSession) -> dict | None:
    """绑定预检和 OTP 的明确能力，不选择刷新版本。"""
    from core.kernels.protocol.local.steps.login_bootstrap import _session_identity_payload as execute, SessionIdentityPayloadDependencies
    dependencies = SessionIdentityPayloadDependencies(
    )
    return execute(session, _deps=dependencies)


def _network_preflight_with_retry(
    email: str,
    proxy: str | None,
    max_attempts: int = 4,
    *,
    proxy_supplier: Callable[[int], str | None] | None = None,
    identity=None,
    context_recorder=None,
    on_preflight_failure: Callable[[BaseException], None] | None = None,
    session_initializer: Callable[[BrowserSession], None] | None = None,
) -> tuple[BrowserSession, str]:
    """绑定预检和 OTP 的明确能力，不选择刷新版本。"""
    from core.kernels.protocol.local.steps.login_bootstrap import _network_preflight_with_retry as execute, NetworkPreflightWithRetryDependencies
    dependencies = NetworkPreflightWithRetryDependencies(
        time=time,
        BrowserSession=BrowserSession,
        _is_retryable_network_error=_is_retryable_network_error,
        _warm_protocol_login_context=_warm_protocol_login_context,
        get_csrf_token=get_csrf_token,
        human_delay=human_delay,
        logger=logger,
        probe_auth_session=probe_auth_session,
        signin_openai=signin_openai,
        _reraise_control=_reraise_control,
    )
    return execute(
        email, proxy, max_attempts, proxy_supplier=proxy_supplier, identity=identity,
        context_recorder=context_recorder, on_preflight_failure=on_preflight_failure,
        session_initializer=session_initializer, _deps=dependencies,
    )


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def log_path(email: str) -> Path:
    safe = str(email or "").replace("/", "_").replace("\\", "_").replace(":", "_")
    return _LOG_DIR / f"live-check-{safe}.log"


def _validate_with_retry(
    session: BrowserSession,
    email: str,
    otp_after_ts: float,
    max_otp_attempts: int = 3,
    email_source: str | None = None,
    *,
    at_validator: Callable[[str], dict] | None = None,
) -> dict:
    """绑定预检和 OTP 的明确能力，不选择刷新版本。"""
    from core.kernels.protocol.local.steps.login_otp import _validate_with_retry as execute, ValidateWithRetryDependencies
    dependencies = ValidateWithRetryDependencies(
        time=time,
        EmailButlerClientError=EmailButlerClientError,
        EmailOtpInvalidError=EmailOtpInvalidError,
        _ensure_at_otp_sent=_ensure_at_otp_sent,
        _is_retryable_network_error=_is_retryable_network_error,
        _resend_at_otp=_resend_at_otp,
        logger=logger,
        mark_otp_failure=mark_otp_failure,
        send_email_otp=send_email_otp,
        validate_email_otp=validate_email_otp,
        wait_for_otp=wait_for_otp,
    )
    return execute(session, email, otp_after_ts, max_otp_attempts, email_source, at_validator=at_validator, _deps=dependencies)


def _complete_recent_login_on_session(session, email, final_url, otp_after_ts, *, email_source):
    """延迟加载以保持预检、认证原语与 Recent Login 的单向依赖。"""
    from core.auth.protocol.recent_login import _complete_recent_login_on_session as execute

    return execute(session, email, final_url, otp_after_ts, email_source=email_source)


def perform_recent_login(session, email, *, email_source=None, access_token=None):
    """执行换绑需要的新 Cookie 登录，交回仍由调用方持有的会话。"""
    from core.auth.protocol.recent_login import perform_recent_login as execute

    return execute(session, email, email_source=email_source, access_token=access_token)
