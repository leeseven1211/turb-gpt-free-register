# -*- coding: utf-8 -*-
"""统一 Python 协议刷新入口。"""
from __future__ import annotations

import sys
from datetime import timezone

from .refresh_support import (
    AccountUnusableError, AuthorizeRouteRejectedError, BrowserSession,
    OperationCancelled, OperationLeaseLost, ProtocolV2AuthError, ProtocolRefreshAuthError,
    _AUTH, _cache_invalidate, _cookie_payload, _error, _fallback_error,
    _network_preflight_with_retry, _read_session, _restore_cookies,
    _reraise_control, _success, _verify_identity, account_email_is_invalid,
    auth_result_for_operation, db, datetime, device_profiles,
    get_account_login_credentials, logger, protocol_sessions, send_email_otp,
    time, urlparse, wait_for_otp, _totp_code, _validate_with_retry,
    _client_auth_context, _continue, _factor, _follow, _workspace,
    _account_identity, otp_failure_diagnostics, serialize_email_auth,
)
from . import refresh_support as _support
from .refresh_lifecycle import close_session

def _authenticate(session, initial_url, **kwargs):
    return _support._authenticate(
        session, initial_url, _totp_code_fn=_totp_code,
        _wait_for_otp_fn=wait_for_otp, _send_email_otp_fn=send_email_otp,
        _validate_with_retry_fn=_validate_with_retry,
        _account_email_is_invalid_fn=account_email_is_invalid, **kwargs,
    )



def _network_observer(callback, error):
    if callable(callback):
        callback(error)


def _email_fallback_enabled(value):
    if value is not None:
        return bool(value)
    from config import account as account_config
    return bool(getattr(account_config, "ACCOUNT_AUTH_PASSWORD_EMAIL_FALLBACK", False))


def _adapt(session, adapter):
    return adapter(session) if callable(adapter) else session


@serialize_email_auth
def refresh_access_token(
    email: str, *, proxy=None, proxy_supplier=None, identity=None,
    context_recorder=None, on_remote_request_started=None,
    on_authenticated=None, on_network_failure=None, account_id: int | None = None,
    persist_session: bool = True, reuse_session: bool = True,
    allow_password_email_fallback: bool | None = None, session_adapter=None,
    require_password: bool = False, callback_recovery: bool = False,
    callback_checkpoint=None,
) -> dict:
    """执行缓存核验或一次有界认证；所有缓存与保存时机由调用参数决定。"""
    if require_password and reuse_session:
        return {"ok": False, "status": "failed", "error": "password_verification_requires_fresh_session",
                "error_category": "configuration", "live_check_driver": "protocol",
                "roxy_fallback_allowed": False}
    email = str(email or "").strip()
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    session = None
    result = None
    primary_error = None
    caller_error = sys.exception()
    remote_started = False
    progress = {"methods": [], "attempted": ""}
    def complete_callback(active, url):
        from core.accounts.liveness.protocol.callback import CallbackRecoveryError, complete_callback as execute
        try:
            return execute(active, url, referer=_AUTH + "/", email=email, checkpoint=callback_checkpoint)
        except CallbackRecoveryError as failure:
            error = _error(failure.code, category=failure.category, retryable=failure.retryable)
            error.diagnostics = dict(failure.diagnostics)
            raise error from failure
    callback = complete_callback if callback_recovery else None
    try:
        target = (db.get_account(int(account_id)) if account_id else db.get_account_by_email(email)) or {}
        if not email or (account_id and not target) or (target and str(target.get("email") or "").strip().lower() != email.lower()):
            raise _error("account_reference_mismatch", category="configuration")
        actual_id = int(account_id or target.get("id") or 0) or None
        cached = None
        if actual_id and reuse_session:
            try:
                cached = protocol_sessions.load_session(actual_id, email)
            except Exception as error:
                _reraise_control(error)
                logger.warning("[Protocol] 私有会话读取不可用，使用正常认证")
        if cached:
            try:
                selected_proxy = proxy_supplier(1) if proxy_supplier else proxy
            except (OperationCancelled, OperationLeaseLost):
                raise
            except Exception as error:
                _reraise_control(error)
                raise _error("cached_session_network_failed", category="network", retryable=True) from None
            try:
                identity_payload = {"device_id": cached["device_id"], "browser_profile": cached["browser_profile"]}
                if cached.get("impersonate"):
                    identity_payload["impersonate"] = cached["impersonate"]
                session = BrowserSession(proxy=selected_proxy, detect_exit_geo=False, identity=identity_payload)
                _restore_cookies(session, cached)
            except (OperationCancelled, OperationLeaseLost):
                raise
            except (KeyError, TypeError, ValueError) as error:
                _reraise_control(error)
                if session is not None:
                    invalid_session, session = session, None
                    invalid_session.session.close()
                _cache_invalidate(actual_id, email)
            except Exception as error:
                _reraise_control(error)
                raise _error("cached_session_network_failed", category="network", retryable=True) from None
            if session is not None:
                session = _adapt(session, session_adapter)
                info = _read_session(session, cached=True)
                if info:
                    try:
                        _verify_identity(info, email, target)
                        _verify_identity(info, email, cached)
                    except ProtocolV2AuthError as error:
                        _reraise_control(error)
                        info = None
                if info:
                    result = _success(session, info, email=email, target=target, account_id=actual_id,
                                      checked_at=checked_at, methods=["session_cookie"],
                                      on_authenticated=on_authenticated, persist_session=persist_session)
                    return result
                expired_session, session = session, None
                expired_session.session.close()
                _cache_invalidate(actual_id, email)
        password, secret = get_account_login_credentials(email)
        if not password and (require_password or account_email_is_invalid(email)):
            error = _error("password_missing", category="configuration")
            error.mutation_submitted = error.action_dispatched = False
            raise error
        from core.network.at_transport_recovery import current_scope
        session, authorize = _network_preflight_with_retry(
            email, proxy, proxy_supplier=proxy_supplier, identity=identity,
            context_recorder=context_recorder,
            on_preflight_failure=on_network_failure,
        )
        session = _adapt(session, session_adapter)
        if callable(on_remote_request_started):
            on_remote_request_started()
        remote_started = True
        info, methods = _authenticate(
            session, authorize, email=email, target=target, password=password, secret=secret,
            progress=progress, require_password=require_password,
            allow_password_email_fallback=bool(allow_password_email_fallback),
            current_scope=current_scope, _complete_callback=callback,
        )
        result = _success(session, info, email=email, target=target, account_id=actual_id,
                          checked_at=checked_at, methods=methods,
                          on_authenticated=on_authenticated, persist_session=persist_session)
        return result
    except (OperationCancelled, OperationLeaseLost) as error:
        primary_error = error
        raise
    except ProtocolV2AuthError as exc:
        _reraise_control(exc)
        if exc.code == "password_rejected" and not require_password and not account_email_is_invalid(email) and _email_fallback_enabled(allow_password_email_fallback):
            try:
                selected_proxy = getattr(session, "proxy", proxy)
                if session is not None:
                    rejected_session, session = session, None
                    close_session(rejected_session, recorder=context_recorder,
                                  result={"error": "password_rejected"}, logger=logger)
                session, authorize = _network_preflight_with_retry(
                    email, selected_proxy, max_attempts=1, identity=identity,
                    context_recorder=context_recorder, on_preflight_failure=on_network_failure,
                )
                session = _adapt(session, session_adapter)
                info, methods = _authenticate(
                    session, authorize, email=email, target=target, password="", secret=secret,
                    progress=progress, current_scope=current_scope, _complete_callback=callback, email_fallback=True,
                )
                result = _success(session, info, email=email, target=target, account_id=actual_id,
                                  checked_at=checked_at, methods=methods,
                                  on_authenticated=on_authenticated, persist_session=persist_session,
                                  password_auth_status="rejected", fallback_used=True)
                return result
            except (OperationCancelled, OperationLeaseLost) as error:
                primary_error = error
                raise
            except AccountUnusableError as unusable:
                primary_error = unusable
                result = {"ok": False, "status": "deactivated", "error": "account_deactivated",
                          "error_category": "account", "roxy_fallback_allowed": False}
                return result
            except AuthorizeRouteRejectedError as route_error:
                primary_error = route_error
                result = {"ok": False, "status": "failed", "error": "auth_route_rejected",
                          "error_category": "network", "http_status": int(route_error.status_code or 0) or None,
                          "roxy_fallback_allowed": True, "retryable": True}
                _network_observer(on_network_failure, route_error)
                return result
            except Exception as fallback_exc:
                _reraise_control(fallback_exc)
                exc = _fallback_error(fallback_exc)
        primary_error = exc
        result = {"ok": False, "status": "deactivated" if exc.code == "account_deactivated" else "failed",
                  "error": exc.code, "error_category": exc.category,
                  "roxy_fallback_allowed": exc.roxy_fallback_allowed, "retryable": exc.retryable}
        if exc.mutation_submitted is not None:
            result["mutation_submitted"] = exc.mutation_submitted
        if exc.action_dispatched is not None:
            result.update(action_dispatched=exc.action_dispatched, remote_response_received=exc.response_observed)
        if exc.reconcile_required:
            result.update(reconcile_required=True, manual_reconcile=True, next_action="manual_reconcile")
        if exc.code in {"password_rejected", "password_rejected_email_fallback_failed", "passwordless_fallback_unavailable"}:
            result["password_auth_status"] = "rejected"
        if exc.diagnostics:
            result["auth_diagnostics"] = dict(exc.diagnostics)
            result["http_status"] = exc.diagnostics.get("http_status")
        _network_observer(on_network_failure, exc)
    except AccountUnusableError as exc:
        primary_error = exc
        result = {"ok": False, "status": "deactivated", "error": "account_deactivated",
                  "error_category": "account", "roxy_fallback_allowed": False}
    except AuthorizeRouteRejectedError as exc:
        primary_error = exc
        result = {"ok": False, "status": "failed", "error": "auth_route_rejected",
                  "error_category": "network", "http_status": int(exc.status_code or 0) or None,
                  "roxy_fallback_allowed": True, "retryable": True}
        _network_observer(on_network_failure, exc)
    except Exception as exc:
        primary_error = exc
        _reraise_control(exc)
        result = {"ok": False, "status": "failed",
                  "error": "protocol_auth_unknown_error" if remote_started else "network_preflight_failed",
                  "error_category": "runtime" if remote_started else "network",
                  "roxy_fallback_allowed": False}
        _network_observer(on_network_failure, exc)
    finally:
        if result is not None:
            if not result.get("ok"):
                completed, attempted = progress["methods"], progress["attempted"]
                chain = list(completed)
                if attempted in {"password", "email_otp", "mfa"} and attempted not in chain:
                    chain.append(attempted)
                if chain:
                    result.setdefault("auth_method", "_".join(chain))
                result.setdefault("password_auth_status", "verified" if "password" in completed else "" if attempted == "password" else "skipped")
                result.setdefault("email_otp_status", "success" if "email_otp" in completed else "failed" if attempted == "email_otp" else "skipped")
                result.setdefault("mfa_status", "success" if "mfa" in completed else "failed" if attempted == "mfa" else "skipped")
            if callback_recovery:
                result["challenge_chain"] = ["totp" if item == "mfa" else item for item in progress["methods"]]
            result.setdefault("checked_at", checked_at)
            result.setdefault("live_check_driver", "protocol")
            result.setdefault("auth_method", "protocol")
            result.setdefault("remote_request_started", remote_started)
            result.setdefault("auth", auth_result_for_operation(result, auth_method=result["auth_method"]).as_dict())
        if session is not None:
            active_error = sys.exception()
            cleanup_primary = primary_error if active_error is caller_error else active_error or primary_error
            close_session(session, recorder=context_recorder, result=result,
                          primary_error=cleanup_primary, logger=logger)
    return result


__all__ = ["refresh_access_token", "ProtocolRefreshAuthError"]
