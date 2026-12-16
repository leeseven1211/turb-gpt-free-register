# -*- coding: utf-8 -*-
"""Stateless identity, workspace, session, and cookie helpers for Protocol refresh.

This module owns no account storage, task lifecycle, or network policy.
Explicit dependency records preserve the original kernel seams.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

@dataclass(frozen=True)
class AccountIdentityDependencies:
    """Capabilities resolved by the domain at this invocation."""
    json: Any
    token_claims: Any


def _account_identity(target: dict, *, _deps: AccountIdentityDependencies) -> tuple[str, str]:
    json = _deps.json
    token_claims = _deps.token_claims
    saved = target.get("chatgpt_session") or {}
    if isinstance(saved, str):
        try:
            saved = json.loads(saved)
        except (ValueError, TypeError):
            saved = {}
    saved = saved if isinstance(saved, dict) else {}
    try:
        claims = token_claims(str(target.get("access_token") or ""))
    except Exception:
        claims = {}
    return (str(target.get("user_id") or (saved.get("user") or {}).get("id") or claims.get("user_id") or ""),
            str(target.get("chatgpt_account_id") or (saved.get("account") or {}).get("id") or claims.get("account_id") or ""))


@dataclass(frozen=True)
class VerifyIdentityDependencies:
    """Capabilities resolved by the domain at this invocation."""
    _account_identity: Any
    _error: Any
    token_claims: Any


def _verify_identity(info: dict, email: str, target: dict, *, _deps: VerifyIdentityDependencies) -> None:
    _account_identity = _deps._account_identity
    _error = _deps._error
    token_claims = _deps.token_claims
    user, account = info.get("user") or {}, info.get("account") or {}
    if not isinstance(user, dict) or not isinstance(account, dict) or not str(user.get("email") or "").strip():
        raise _error("identity_unconfirmed", category="response")
    if str(user["email"]).strip().lower() != email.lower():
        raise _error("identity_mismatch", category="account")
    user_id, account_id = _account_identity(target)
    if (user_id and str(user.get("id") or "") != user_id) or (account_id and str(account.get("id") or "") != account_id):
        raise _error("identity_mismatch", category="account")
    try:
        claims = token_claims(str(info.get("accessToken") or ""))
    except Exception:
        claims = {}
    if ((claims.get("email") and str(claims["email"]).strip().lower() != email.lower())
            or (claims.get("user_id") and str(claims["user_id"]) != str(user.get("id") or ""))
            or (claims.get("account_id") and str(claims["account_id"]) != str(account.get("id") or ""))):
        raise _error("identity_mismatch", category="account")


@dataclass(frozen=True)
class WorkspaceDependencies:
    """Capabilities resolved by the domain at this invocation."""
    _account_identity: Any
    _error: Any


def _workspace(payload: dict, target: dict, *, _deps: WorkspaceDependencies) -> str:
    _account_identity = _deps._account_identity
    _error = _deps._error
    page = payload.get("page") or {}
    context = payload.get("oai-client-auth-session") or {}
    candidates = context.get("workspaces") if isinstance(context, dict) else None
    if candidates is None and isinstance(page, dict):
        nested = page.get("payload") or {}
        candidates = nested.get("workspaces") if isinstance(nested, dict) else None
    candidates = [item for item in (candidates or []) if isinstance(item, dict) and item.get("id")]
    unique = {str(item["id"]): item for item in candidates}
    expected = _account_identity(target)[1]
    matched = [str(item["id"]) for item in candidates if expected and expected in {str(item["id"]), str(item.get("account_id") or "")}]
    if len(set(matched)) == 1:
        return matched[0]
    if len(unique) == 1:
        return next(iter(unique))
    raise _error("workspace_ambiguous" if unique else "workspace_missing", category="response")


@dataclass(frozen=True)
class ReadSessionDependencies:
    """Capabilities resolved by the domain at this invocation."""
    OperationCancelled: Any
    OperationLeaseLost: Any
    _CHAT: Any
    _SESSION_URL: Any
    _error: Any
    token_claims: Any
    _reraise_control: Any = None


def _read_session(session, *, cached: bool, _deps: ReadSessionDependencies) -> dict | None:
    OperationCancelled = _deps.OperationCancelled
    OperationLeaseLost = _deps.OperationLeaseLost
    _CHAT = _deps._CHAT
    _SESSION_URL = _deps._SESSION_URL
    _error = _deps._error
    token_claims = _deps.token_claims
    try:
        response = session.get(_SESSION_URL, headers=session.get_nextauth_headers(referer=_CHAT + "/"), allow_redirects=False)
    except (OperationCancelled, OperationLeaseLost):
        raise
    except Exception as error:
        if callable(_deps._reraise_control):
            _deps._reraise_control(error)
        raise _error("cached_session_network_failed" if cached else "session_fetch_failed", category="network", retryable=True) from None
    status = int(getattr(response, "status_code", 0) or 0)
    if cached and status == 401:
        return None
    if not 200 <= status < 300:
        error = _error("cached_session_http_failed" if cached else "session_fetch_failed", category="network", retryable=status in {403, 429} or status >= 500)
        error.diagnostics = {"operation": "session_reuse" if cached else "protocol_auth", "http_status": status, "response_observed": True}
        raise error
    try:
        info = response.json()
    except Exception as error:
        if callable(_deps._reraise_control):
            _deps._reraise_control(error)
        raise _error("cached_session_invalid_response" if cached else "session_invalid_response", category="response") from None
    if not isinstance(info, dict):
        raise _error("cached_session_invalid_response" if cached else "session_invalid_response", category="response")
    if not str(info.get("accessToken") or "").strip():
        if cached and not info:
            return None
        raise _error("access_token_missing", category="response")
    try:
        expired = token_claims(str(info["accessToken"])).get("token_expired") is True
    except (ValueError, TypeError, OverflowError):
        raise _error("session_invalid_response", category="response") from None
    if expired:
        raise _error("access_token_expired", category="auth")
    return info


@dataclass(frozen=True)
class CookiePayloadDependencies:
    """Capabilities resolved by the domain at this invocation."""
    time: Any
    _COOKIE_HOSTS: Any
    _STABLE_PROFILE_FIELDS: Any


def _cookie_payload(session, info: dict, *, _deps: CookiePayloadDependencies) -> dict:
    time = _deps.time
    _COOKIE_HOSTS = _deps._COOKIE_HOSTS
    _STABLE_PROFILE_FIELDS = _deps._STABLE_PROFILE_FIELDS
    cookies = []
    cookie_jar = session.session.cookies
    for item in getattr(cookie_jar, "jar", cookie_jar):
        domain = str(getattr(item, "domain", "") or "").lower().lstrip(".")
        expiry = getattr(item, "expires", None)
        if expiry is not None and not isinstance(expiry, (int, float)):
            # Native wreq cookie jars expose expiry as datetime; persist the
            # portable epoch value instead of leaking a non-JSON object.
            convert = getattr(expiry, "timestamp", None)
            expiry = int(convert()) if callable(convert) else None
        if domain not in _COOKIE_HOSTS or (expiry is not None and expiry <= time.time()):
            continue
        snapshot = {"name": str(item.name), "value": str(item.value), "domain": str(item.domain),
                    "path": str(item.path or "/"), "secure": bool(item.secure), "expires": expiry}
        domain_specified = getattr(item, "domain_specified", None)
        if type(domain_specified) is bool:
            # 只有明确的原始作用域才能导出；旧容器不能按前导点猜测 host-only。
            snapshot["host_only"] = not domain_specified
        cookies.append(snapshot)
    # Store only device fields, never route credentials, navigation URLs or trace IDs.
    profile = {key: value for key, value in (getattr(session, "browser_profile", {}) or {}).items()
               if key in _STABLE_PROFILE_FIELDS and key not in {"script_src_samples", "window_feature_flags", "navigator_proto_samples", "document_key_samples", "window_key_samples"}}
    return {"cookies": cookies, "device_id": str(session.device_id), "browser_profile": profile,
            "user_id": str((info.get("user") or {}).get("id") or ""),
            "chatgpt_account_id": str((info.get("account") or {}).get("id") or "")}


@dataclass(frozen=True)
class RestoreCookiesDependencies:
    """Capabilities resolved by the domain at this invocation."""
    Cookie: Any
    time: Any
    _COOKIE_HOSTS: Any


def _restore_cookies(session, payload: dict, *, _deps: RestoreCookiesDependencies) -> None:
    Cookie = _deps.Cookie
    time = _deps.time
    _COOKIE_HOSTS = _deps._COOKIE_HOSTS
    cookies = payload.get("cookies")
    if not isinstance(cookies, list) or not cookies or len(cookies) > 200:
        raise ValueError("invalid_cached_cookies")
    for item in cookies:
        if not isinstance(item, dict) or str(item.get("domain") or "").lower().lstrip(".") not in _COOKIE_HOSTS:
            raise ValueError("invalid_cached_cookie_domain")
        name, value = item.get("name"), item.get("value")
        if not isinstance(name, str) or not isinstance(value, str) or not name:
            raise ValueError("invalid_cached_cookie")
        host_only = item.get("host_only", False)
        if type(host_only) is not bool:
            raise ValueError("invalid_cached_cookie")
        expiry = item.get("expires")
        if expiry is not None:
            expiry = int(expiry)
            if expiry <= time.time():
                continue
        domain = item["domain"]
        if host_only:
            # 新快照显式区分 host-only；域仍受上方同一白名单约束。
            domain = domain.lower().lstrip(".")
        elif "host_only" in item:
            # 新 Domain Cookie 使用独立容器键，避免覆盖同名同路径的 host-only。
            domain = "." + domain.lower().lstrip(".")
        # curl_cffi Cookies.set lacks expires; the underlying standard CookieJar
        # retains it and works with both real curl and offline test containers.
        jar = session.session.cookies
        getattr(jar, "jar", jar).set_cookie(Cookie(
            version=0, name=name, value=value, port=None, port_specified=False,
            domain=domain, domain_specified=not host_only,
            domain_initial_dot=not host_only and domain.startswith("."),
            path=str(item.get("path") or "/"), path_specified=True,
            secure=bool(item.get("secure", True)), expires=expiry, discard=expiry is None,
            comment=None, comment_url=None, rest={}, rfc2109=False,
        ))


