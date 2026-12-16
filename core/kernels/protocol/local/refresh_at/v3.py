# -*- coding: utf-8 -*-
"""Compatibility exports for the unified Protocol refresh kernel.

The domain-facing v3 adapter historically imported these names from this
module.  Stateless helpers now live in ``navigation`` and ``session_state``;
authentication execution lives in ``authentication``.  Re-exporting the same
objects keeps those compatibility seams stable while the flow owner evolves.
"""
from __future__ import annotations

from .authentication import AuthenticateDependencies, _authenticate
from .navigation import (
    _AUTH,
    _CHAT,
    _client_auth_context,
    _continue,
    _factor,
    _follow,
    _trusted_url,
    ClientAuthContextDependencies,
    ContinueDependencies,
    FactorDependencies,
    FollowDependencies,
    TrustedUrlDependencies,
)
from .session_state import (
    _account_identity,
    _cookie_payload,
    _read_session,
    _restore_cookies,
    _verify_identity,
    _workspace,
    AccountIdentityDependencies,
    CookiePayloadDependencies,
    ReadSessionDependencies,
    RestoreCookiesDependencies,
    VerifyIdentityDependencies,
    WorkspaceDependencies,
)

__all__ = [
    "AuthenticateDependencies",
    "AccountIdentityDependencies",
    "ClientAuthContextDependencies",
    "ContinueDependencies",
    "CookiePayloadDependencies",
    "FactorDependencies",
    "FollowDependencies",
    "ReadSessionDependencies",
    "RestoreCookiesDependencies",
    "TrustedUrlDependencies",
    "VerifyIdentityDependencies",
    "WorkspaceDependencies",
    "_AUTH",
    "_CHAT",
    "_account_identity",
    "_authenticate",
    "_client_auth_context",
    "_continue",
    "_cookie_payload",
    "_factor",
    "_follow",
    "_read_session",
    "_restore_cookies",
    "_trusted_url",
    "_verify_identity",
    "_workspace",
]
