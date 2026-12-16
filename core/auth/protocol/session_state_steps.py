"""无版本协议导航、Cookie 与身份核验的明确能力绑定。

所有业务调用方复用同一函数；这里不创建完整认证流程，不保存会话，
也不拥有账号仓储或传输生命周期。
"""
from __future__ import annotations

import base64
import json
import time
from http.cookiejar import Cookie
from urllib.parse import unquote, urljoin, urlparse

from core.accounts.plans.client import token_claims
from core.auth.protocol.auth_errors import ProtocolAuthError, _reraise_control
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.storage.accounts.auth import STABLE_PROFILE_FIELDS

_AUTH = "https://auth.openai.com"
_CHAT = "https://chatgpt.com"
_SESSION_URL = _CHAT + "/api/auth/session"
_HOSTS = {"auth.openai.com", "chatgpt.com"}
_COOKIE_HOSTS = _HOSTS | {"sentinel.openai.com"}


class ProtocolRefreshAuthError(ProtocolAuthError):
    """统一协议认证的安全错误类型。"""


ProtocolV3AuthError = ProtocolRefreshAuthError


def _error(code, *, category="auth", retryable=False):
    return ProtocolRefreshAuthError(code, category=category, retryable=retryable, roxy_fallback_allowed=False)


def _client_auth_context(session, payload: dict) -> dict:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.navigation import _client_auth_context as execute, ClientAuthContextDependencies
    dependencies = ClientAuthContextDependencies(
        base64=base64,
        json=json,
        time=time,
        unquote=unquote,
        _error=_error,
    )
    return execute(session, payload, _deps=dependencies)


def _trusted_url(value: str, *, base=_AUTH) -> str:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.navigation import _trusted_url as execute, TrustedUrlDependencies
    dependencies = TrustedUrlDependencies(
        urljoin=urljoin,
        urlparse=urlparse,
        _HOSTS=_HOSTS,
        _error=_error,
    )
    return execute(value, base=base, _deps=dependencies)


def _continue(payload: dict) -> str:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.navigation import _continue as execute, ContinueDependencies
    dependencies = ContinueDependencies(
        _trusted_url=_trusted_url,
    )
    return execute(payload, _deps=dependencies)


def _follow(session, url: str, *, referer=_CHAT + "/") -> str:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.navigation import _follow as execute, FollowDependencies
    dependencies = FollowDependencies(
        urlparse=urlparse,
        _error=_error,
        _trusted_url=_trusted_url,
        _reraise_control=_reraise_control,
    )
    return execute(session, url, referer=referer, _deps=dependencies)


def _factor(payload: dict, url: str) -> str:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.navigation import _factor as execute, FactorDependencies
    from core.auth.protocol.auth_steps import _extract_factor_id
    dependencies = FactorDependencies(
        _error=_error,
        _extract_factor_id=_extract_factor_id,
    )
    return execute(payload, url, _deps=dependencies)


def _account_identity(target: dict) -> tuple[str, str]:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.session_state import _account_identity as execute, AccountIdentityDependencies
    dependencies = AccountIdentityDependencies(
        json=json,
        token_claims=token_claims,
    )
    return execute(target, _deps=dependencies)


def _verify_identity(info: dict, email: str, target: dict) -> None:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.session_state import _verify_identity as execute, VerifyIdentityDependencies
    dependencies = VerifyIdentityDependencies(
        _account_identity=_account_identity,
        _error=_error,
        token_claims=token_claims,
    )
    return execute(info, email, target, _deps=dependencies)


def _workspace(payload: dict, target: dict) -> str:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.session_state import _workspace as execute, WorkspaceDependencies
    dependencies = WorkspaceDependencies(
        _account_identity=_account_identity,
        _error=_error,
    )
    return execute(payload, target, _deps=dependencies)


def _read_session(session, *, cached: bool) -> dict | None:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.session_state import _read_session as execute, ReadSessionDependencies
    dependencies = ReadSessionDependencies(
        OperationCancelled=OperationCancelled,
        OperationLeaseLost=OperationLeaseLost,
        _CHAT=_CHAT,
        _SESSION_URL=_SESSION_URL,
        _error=_error,
        token_claims=token_claims,
        _reraise_control=_reraise_control,
    )
    return execute(session, cached=cached, _deps=dependencies)


def _cookie_payload(session, info: dict) -> dict:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.session_state import _cookie_payload as execute, CookiePayloadDependencies
    dependencies = CookiePayloadDependencies(
        time=time,
        _COOKIE_HOSTS=_COOKIE_HOSTS,
        _STABLE_PROFILE_FIELDS=STABLE_PROFILE_FIELDS,
    )
    return execute(session, info, _deps=dependencies)


def _restore_cookies(session, payload: dict) -> None:
    """为共享纯步骤绑定当前调用所需的有限能力。"""
    from core.kernels.protocol.local.refresh_at.session_state import _restore_cookies as execute, RestoreCookiesDependencies
    dependencies = RestoreCookiesDependencies(
        Cookie=Cookie,
        time=time,
        _COOKIE_HOSTS=_COOKIE_HOSTS,
    )
    return execute(session, payload, _deps=dependencies)


capture_session = _cookie_payload
restore_cookies = _restore_cookies
verify_identity = _verify_identity

__all__ = [
    "ProtocolRefreshAuthError", "ProtocolV3AuthError", "capture_session", "restore_cookies", "verify_identity",
    "_account_identity", "_client_auth_context", "_continue", "_cookie_payload", "_error",
    "_factor", "_follow", "_read_session", "_restore_cookies", "_trusted_url", "_verify_identity", "_workspace",
]
