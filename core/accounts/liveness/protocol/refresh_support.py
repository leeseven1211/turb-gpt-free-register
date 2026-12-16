# -*- coding: utf-8 -*-
"""统一协议刷新的会话核验、结果保存与显式认证能力。"""
from __future__ import annotations

import base64
import json
import logging
import time
from datetime import datetime, timezone
from http.cookiejar import Cookie
from urllib.parse import unquote, urljoin, urlparse

from core.accounts.credentials import account_email_is_invalid, get_account_login_credentials
from core.accounts.plans.client import token_claims
from core.auth.protocol.login_steps import _network_preflight_with_retry, _validate_with_retry
from core.accounts.liveness.protocol.otp_diagnostics import otp_failure_diagnostics
from core.auth.protocol.auth_steps import (
    ProtocolV2AuthError, _mfa_issue_challenge, _mfa_verify, _password_verify,
    _post_json, _totp_code,
)
from core.auth.challenge import auth_result_for_operation
from core.auth.email_guard import serialize_email_auth
from core.auth.protocol.openai_auth import AccountUnusableError, AuthorizeRouteRejectedError, send_email_otp
from core.auth.protocol.session import BrowserSession
from core.email.provider import wait_for_otp
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.storage import accounts as db
from core.storage.accounts import device_profiles, protocol_sessions
from core.storage.accounts.auth import STABLE_PROFILE_FIELDS as _STABLE_PROFILE_FIELDS

logger = logging.getLogger("core.protocol_liveness")
from core.auth.protocol.session_state_steps import (
    ProtocolRefreshAuthError, ProtocolV3AuthError,
    _AUTH, _CHAT, _SESSION_URL, _HOSTS, _COOKIE_HOSTS,
    _account_identity, _client_auth_context, _continue, _cookie_payload,
    _error, _factor, _follow, _read_session, _restore_cookies, _trusted_url,
    _verify_identity, _workspace,
)
from core.auth.protocol.auth_errors import _reraise_control


def _cache_invalidate(account_id, email):
    if account_id:
        try:
            protocol_sessions.invalidate_session(account_id, email)
        except Exception as error:
            _reraise_control(error)
            logger.warning("[Protocol] 私有会话清理不可用")


def _success(session, info, *, email, target, account_id, checked_at, methods,
             on_authenticated, persist_session=True, password_auth_status=None, fallback_used=False):
    _verify_identity(info, email, target)
    reused = methods == ["session_cookie"]
    result = {"ok": True, "status": "live", "checked_at": checked_at, "access_token": info["accessToken"],
              "session": info, "proxy_used": getattr(session, "proxy", None) or None,
              "validation_method": "authenticated_session", "auth_method": "_".join(methods),
              "live_check_driver": "protocol", "session_reused": reused,
              "password_auth_status": password_auth_status or ("verified" if "password" in methods else "skipped"),
              "email_otp_status": "success" if "email_otp" in methods else "skipped",
              "mfa_status": "success" if "mfa" in methods else "skipped",
              "fallback_used": bool(fallback_used), "remote_request_started": not reused,
              "session_cache_status": "not_applicable"}
    if account_id and persist_session:
        try:
            cached_payload = _cookie_payload(session, info)
            saved = protocol_sessions.save_session(account_id, email, cached_payload)
            result["session_cache_status"] = "saved" if saved is not False else "unavailable"
            device_profiles.remember_session(account_id, email, cached_payload, origin="refresh_at")
        except Exception as error:
            _reraise_control(error)
            result["session_cache_status"] = "unavailable"
            logger.warning("[Protocol] AT 已取得，私有会话缓存未保存")
    result["auth"] = auth_result_for_operation(result, auth_method=result["auth_method"]).as_dict()
    if not persist_session:
        result["_protocol_session"] = _cookie_payload(session, info)
    return on_authenticated(result, session) if callable(on_authenticated) else result


def _authenticate(session, initial_url, *, email, target, password, secret, progress,
                 require_password=False, allow_password_email_fallback=False,
                 current_scope=None, _totp_code_fn=None, _wait_for_otp_fn=None,
                 _send_email_otp_fn=None, _validate_with_retry_fn=None,
                 _complete_callback=None, _account_email_is_invalid_fn=None,
                 email_fallback=False):
    """统一认证状态机的领域适配器；所有能力按本次调用显式注入。"""
    from core.kernels.protocol.local.refresh_at.authentication import (
        AuthenticateDependencies, _authenticate as execute,
    )
    if current_scope is None:
        from core.network.at_transport_recovery import current_scope
    dependencies = AuthenticateDependencies(
        time=time,
        urlparse=urlparse,
        OperationCancelled=OperationCancelled,
        OperationLeaseLost=OperationLeaseLost,
        ProtocolV2AuthError=ProtocolV2AuthError,
        _AUTH=_AUTH,
        _client_auth_context=_client_auth_context,
        _continue=_continue,
        _error=_error,
        _factor=_factor,
        _follow=_follow,
        _mfa_issue_challenge=_mfa_issue_challenge,
        _mfa_verify=_mfa_verify,
        _password_verify=_password_verify,
        _post_json=_post_json,
        _read_session=_read_session,
        _reraise_control=_reraise_control,
        _totp_code=_totp_code_fn or _totp_code,
        _validate_with_retry=_validate_with_retry_fn or _validate_with_retry,
        _workspace=_workspace,
        account_email_is_invalid=_account_email_is_invalid_fn or account_email_is_invalid,
        otp_failure_diagnostics=otp_failure_diagnostics,
        send_email_otp=_send_email_otp_fn or send_email_otp,
        wait_for_otp=_wait_for_otp_fn or wait_for_otp,
        current_scope=current_scope,
        _complete_callback=_complete_callback,
    )
    return execute(
        session, initial_url, email=email, target=target, password=password,
        secret=secret, progress=progress, require_password=require_password,
        allow_password_email_fallback=allow_password_email_fallback,
        email_fallback=email_fallback, _deps=dependencies,
    )


def _fallback_error(failure):
    code = getattr(failure, "code", "")
    if code in {"password_missing", "passwordless_fallback_unavailable"}:
        return _error("passwordless_fallback_unavailable", category="auth")
    error = _error("password_rejected_email_fallback_failed", category="email")
    error.diagnostics = {"operation": "password_email_fallback", "failure_kind": "fallback_failed",
                         "exception_type": type(failure).__name__[:80]}
    if isinstance(failure, ProtocolV2AuthError):
        error.diagnostics["cause_code"] = failure.code
        inner = failure.diagnostics if isinstance(failure.diagnostics, dict) else {}
        for source, target in (("operation", "cause_operation"), ("failure_kind", "cause_failure_kind")):
            if source in inner:
                error.diagnostics[target] = inner[source]
        for key in ("http_status", "response_observed", "exception_type", "curl_error_code",
                    "mailbox_error_code", "transport_exception_type", "redirect_hop",
                    "retry_attempt", "target_host", "target_path", "auth_error"):
            if key in inner:
                error.diagnostics[key] = inner[key]
    return error
