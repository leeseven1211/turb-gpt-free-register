# -*- coding: utf-8 -*-
"""Stateless navigation and challenge-context helpers for Protocol refresh.

This module owns no account storage, task lifecycle, or network policy.
Explicit dependency records preserve the original kernel seams.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

_AUTH = "https://auth.openai.com"
_CHAT = "https://chatgpt.com"


@dataclass(frozen=True)
class ClientAuthContextDependencies:
    """Capabilities resolved by the domain at this invocation."""
    base64: Any
    json: Any
    time: Any
    unquote: Any
    _error: Any


def _client_auth_context(session, payload: dict, *, _deps: ClientAuthContextDependencies) -> dict:
    """Read the server's auth context from response or its signed cookie.

    Cookie data only selects a server challenge; final Session/AT identity is
    still verified independently. Never expose decoded contents in results.
    """
    base64 = _deps.base64
    json = _deps.json
    time = _deps.time
    unquote = _deps.unquote
    _error = _deps._error
    explicit = payload.get("oai-client-auth-session")
    if isinstance(explicit, dict) and explicit:
        return explicit
    jar = session.session.cookies
    candidates = []
    for cookie in getattr(jar, "jar", jar):
        if (getattr(cookie, "name", "") != "oai-client-auth-session"
                or str(getattr(cookie, "domain", "")).lower().lstrip(".") not in {"auth.openai.com", "openai.com"}
                or (getattr(cookie, "expires", None) and cookie.expires <= time.time())):
            continue
        raw = str(cookie.value or "")
        if len(raw) > 65536:
            continue
        raw = unquote(raw).strip('"')
        # Both signed payload.signature and JWT header.payload.signature occur.
        for segment in raw.split(".")[:2]:
            try:
                decoded = json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4)).decode("utf-8"))
            except (ValueError, UnicodeError):
                continue
            if not isinstance(decoded, dict):
                continue
            decoded = decoded.get("oai-client-auth-session", decoded)
            if not isinstance(decoded, dict):
                continue
            context = {key: decoded[key] for key in ("mfa_challenge_factors", "mfa_factors", "workspaces", "workspace_id") if key in decoded}
            if context:
                candidates.append(context)
    unique = {json.dumps(value, sort_keys=True): value for value in candidates}
    if len(unique) > 1:
        raise _error("auth_context_ambiguous", category="response")
    return next(iter(unique.values()), {})


@dataclass(frozen=True)
class TrustedUrlDependencies:
    """Capabilities resolved by the domain at this invocation."""
    urljoin: Any
    urlparse: Any
    _HOSTS: Any
    _error: Any


def _trusted_url(value: str, *, base=_AUTH, _deps: TrustedUrlDependencies) -> str:
    urljoin = _deps.urljoin
    urlparse = _deps.urlparse
    _HOSTS = _deps._HOSTS
    _error = _deps._error
    target = urljoin(base, str(value or ""))
    try:
        parsed = urlparse(target)
        if (parsed.scheme != "https" or parsed.hostname not in _HOSTS
                or parsed.port not in (None, 443) or parsed.username or parsed.password):
            raise ValueError
    except (TypeError, ValueError):
        raise _error("untrusted_auth_url", category="response") from None
    return target


@dataclass(frozen=True)
class ContinueDependencies:
    """Capabilities resolved by the domain at this invocation."""
    _trusted_url: Any


def _continue(payload: dict, *, _deps: ContinueDependencies) -> str:
    _trusted_url = _deps._trusted_url
    page = payload.get("page") or {}
    page = page if isinstance(page, dict) else {}
    nested = page.get("payload") or {}
    nested = nested if isinstance(nested, dict) else {}
    value = (payload.get("continue_url") or payload.get("external_url") or payload.get("url")
             or page.get("continue_url") or page.get("external_url") or page.get("url") or nested.get("url"))
    return _trusted_url(value) if value else ""


@dataclass(frozen=True)
class FollowDependencies:
    """Capabilities resolved by the domain at this invocation."""
    urlparse: Any
    _error: Any
    _trusted_url: Any
    _reraise_control: Any = None


def _follow(session, url: str, *, referer=_CHAT + '/', _deps: FollowDependencies) -> str:
    """Check every redirect before sending any cookies to the next origin."""
    urlparse = _deps.urlparse
    _error = _deps._error
    _trusted_url = _deps._trusted_url
    current = _trusted_url(url)
    for _ in range(12):
        parsed = urlparse(current)
        header_method = session.get_chatgpt_navigate_headers if parsed.hostname == "chatgpt.com" else session.get_auth_navigate_headers
        try:
            response = session.get(current, headers=header_method(referer=referer), allow_redirects=False)
        except Exception as failure:
            if callable(_deps._reraise_control):
                _deps._reraise_control(failure)
            try:
                observed_status = int(getattr(getattr(failure, "response", None), "status_code", 0) or 0) or None
            except (TypeError, ValueError):
                observed_status = None
            error = _error("auth_navigation_failed", category="network",
                           retryable=observed_status is None or observed_status in {403, 429} or observed_status >= 500)
            error.diagnostics = {"operation": "protocol_auth", "failure_kind": "transport_error",
                                 "exception_type": type(failure).__name__[:80], "http_status": observed_status,
                                 "response_observed": observed_status is not None,
                                 "target_host": parsed.hostname, "target_path": parsed.path}
            raise error from failure
        status = int(getattr(response, "status_code", 0) or 0)
        if status in {301, 302, 303, 307, 308}:
            location = str((getattr(response, "headers", {}) or {}).get("location") or "")
            if not location:
                raise _error("auth_redirect_invalid", category="response")
            referer, current = current, _trusted_url(location, base=current)
            continue
        if not 200 <= status < 300:
            error = _error("auth_navigation_failed", category="network", retryable=status in {403, 429} or status >= 500)
            error.diagnostics = {"operation": "protocol_auth", "http_status": status, "response_observed": True,
                                 "target_host": parsed.hostname, "target_path": parsed.path}
            raise error
        return current
    raise _error("auth_redirect_limit", category="response")


@dataclass(frozen=True)
class FactorDependencies:
    """Capabilities resolved by the domain at this invocation."""
    _error: Any
    _extract_factor_id: Any


def _factor(payload: dict, url: str, *, _deps: FactorDependencies) -> str:
    _error = _deps._error
    _extract_factor_id = _deps._extract_factor_id
    direct = _extract_factor_id(payload, url)
    if direct:
        return direct
    context = payload.get("oai-client-auth-session") or {}
    if isinstance(context, dict):
        factors = [item for key in ("mfa_challenge_factors", "mfa_factors")
                   for item in (context.get(key) or []) if isinstance(item, dict) and item.get("factor_type") == "totp" and item.get("id")]
        unique = {str(item["id"]) for item in factors}
        if len(unique) == 1:
            return unique.pop()
    raise _error("mfa_factor_missing", category="response")


