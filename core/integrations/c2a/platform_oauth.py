# -*- coding: utf-8 -*-
"""上传 C2A 前使用已认证会话取得 Platform OAuth 凭据。"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import math
import secrets
import socket
import ssl
import time
from collections.abc import Callable, Mapping
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any
from urllib.parse import parse_qs, urljoin, urlsplit, urlunsplit

from core.network.at_transport_recovery import current_scope


_CLIENT_ID = "app_2SKx67EdpoN0G6j64rFvigXD"
_AUTHORIZE_URL = "https://auth.openai.com/api/accounts/authorize"
_TOKEN_URL = "https://auth.openai.com/api/accounts/oauth/token"
_CALLBACK_URL = "https://platform.openai.com/auth/callback"
_AUTH0_CLIENT = "eyJuYW1lIjoiYXV0aDAtc3BhLWpzIiwidmVyc2lvbiI6IjEuMjEuMCJ9"
_MAX_REDIRECTS = 8
_PROFILE_CLAIM = "https://api.openai.com/profile"
_AUTH_CLAIM = "https://api.openai.com/auth"
_REDIRECT_STATUSES = frozenset({301, 302, 303, 307, 308})
_INTERACTION_ROUTES = {
    "/login": "login", "/log-in": "login", "/log-in/password": "login",
    "/email-verification": "login", "/mfa": "login", "/consent": "consent",
    "/select-account": "select_account", "/select-workspace": "select_workspace",
    "/sign-in-with-chatgpt/platform/consent": "consent",
}
# 诊断登记使用同一有限库存，新增失败分支时必须同步补齐对应分类。
ERROR_CODES = frozenset(f"c2a_platform_{reason}" for reason in (
    "identity_invalid", "session_invalid", "timeout", "connection_failed", "request_failed",
    "response_invalid", "unauthorized", "cloudflare_challenge", "forbidden", "rate_limited",
    "service_unavailable", "http_rejected", "redirect_rejected", "state_mismatch", "callback_invalid",
    "login_required", "consent_required", "account_selection_required", "interaction_required",
    "authorization_rejected", "credentials_invalid", "credentials_expired", "access_token_missing",
    "refresh_token_missing", "client_mismatch", "identity_mismatch", "nonce_mismatch", "redirect_limit",
))


class PlatformOAuthError(RuntimeError):
    """只携带固定阶段、原因码与中文说明，不透传上游正文。"""

    def __init__(self, code: str, message: str, stage: str = "c2a_platform_oauth") -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.stage = stage


@dataclass(frozen=True)
class PlatformCredentials:
    """经目标身份核对的凭据；默认表示不会输出 Token。"""

    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    id_token: str = field(default="", repr=False)
    expires_at: int = 0


def _error(reason: str, message: str) -> PlatformOAuthError:
    return PlatformOAuthError(f"c2a_platform_{reason}", message)


def _email(value: Any) -> str:
    normalized = value.strip().casefold() if isinstance(value, str) else ""
    if not normalized or "@" not in normalized or any(char.isspace() for char in normalized):
        return ""
    return normalized


def _header(response: Any, key: str) -> str:
    headers = getattr(response, "headers", {})
    # wreq 的响应头视图提供 items()，但没有继承 Mapping。
    items = getattr(headers, "items", None)
    if callable(items):
        for name, value in items():
            if isinstance(name, str) and name.casefold() == key.casefold() and isinstance(value, str):
                return value
    return ""


def _request(session: Any, method: str, url: str, checkpoint: Callable[[], None] | None, **kwargs: Any):
    # 取消与租约检查属于调用方控制流，不能包装成 OAuth 网络错误。
    if checkpoint is not None:
        checkpoint()
    try:
        return getattr(session, method)(url, allow_redirects=False, **kwargs)
    except Exception as exc:
        names = {item.__name__ for item in type(exc).__mro__}
        curl_code = getattr(exc, "code", None)
        if isinstance(exc, TimeoutError) or names & {"Timeout", "ReadTimeout", "ConnectTimeout"} or curl_code == 28:
            error = _error("timeout", "Platform OAuth 请求超时，请稍后重试")
        elif isinstance(exc, (ConnectionError, socket.gaierror, ssl.SSLError)) or names & {
            "ConnectionError", "ProxyError", "SSLError", "ProxyConnectionError",
        } or curl_code in {5, 6, 7, 16, 18, 35, 52, 55, 56, 60, 92, 95, 97}:
            error = _error("connection_failed", "Platform OAuth 连接失败，请检查当前线路")
        else:
            error = _error("request_failed", "Platform OAuth 请求未能完成")
        raise error from None


def _http_status(response: Any) -> int:
    status = getattr(response, "status_code", None)
    if type(status) is not int or not 100 <= status <= 599:
        raise _error("response_invalid", "Platform OAuth 响应状态无效")
    return status


def _check_http(response: Any, *, allow_redirect: bool = False) -> int:
    status = _http_status(response)
    if 200 <= status < 300 or (allow_redirect and status in _REDIRECT_STATUSES):
        return status
    if status == 401:
        raise _error("unauthorized", "Platform OAuth 会话未通过认证")
    if status == 403:
        text = getattr(response, "text", "")
        text = text[:65536].casefold() if isinstance(text, str) else ""
        if _header(response, "cf-mitigated").casefold() == "challenge" or any(
            marker in text for marker in ("/cdn-cgi/challenge-platform/", "<title>just a moment")
        ):
            raise _error("cloudflare_challenge", "Platform OAuth 遇到 Cloudflare 挑战")
        raise _error("forbidden", "Platform OAuth 请求被拒绝")
    if status == 429:
        raise _error("rate_limited", "Platform OAuth 请求受到限流")
    if status >= 500:
        raise _error("service_unavailable", "Platform OAuth 服务暂不可用")
    raise _error("http_rejected", "Platform OAuth 接口未接受请求")


def _trusted_redirect(current: str, location: str):
    try:
        if (not location or len(location) > 32768 or any(char.isspace() for char in location)
                or "\\" in location or "#" in location):
            raise ValueError
        target = urljoin(current, location)
        parsed = urlsplit(target)
        if (parsed.scheme != "https" or parsed.port not in (None, 443)
                or parsed.username or parsed.password or parsed.fragment):
            raise ValueError
        if parsed.hostname == "platform.openai.com" and parsed.path == "/auth/callback":
            return parsed, True
        if parsed.hostname != "auth.openai.com":
            raise ValueError
        query = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=50, errors="strict")
        if "code" in query:
            raise ValueError
        return parsed, False
    except (TypeError, ValueError, UnicodeError):
        raise _error("redirect_rejected", "Platform OAuth 跳转目标不受信任") from None


def _interaction(reason: str) -> PlatformOAuthError:
    if reason in {"login", "login_required", "log_in", "password", "email_otp", "email_verification", "mfa"}:
        return _error("login_required", "Platform OAuth 需要重新完成登录认证")
    if reason in {"consent", "consent_required", "oauth_consent"}:
        return _error("consent_required", "Platform OAuth 需要用户确认授权")
    if reason in {"select_account", "account_selection", "account_selection_required", "select_workspace", "workspace_selection"}:
        return _error("account_selection_required", "Platform OAuth 需要用户选择账号或工作空间")
    if reason == "interaction_required":
        return _error("interaction_required", "Platform OAuth 需要额外用户交互")
    return _error("authorization_rejected", "Platform OAuth 授权未获接受")


def _authorization_code(parsed: Any, state: str) -> str:
    try:
        query = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=50, errors="strict")
    except (ValueError, UnicodeError):
        raise _error("callback_invalid", "Platform OAuth 回调参数无效") from None
    states = query.get("state", [])
    if len(states) != 1 or not states[0] or not hmac.compare_digest(states[0].encode("utf-8"), state.encode("ascii")):
        raise _error("state_mismatch", "Platform OAuth 回调状态不匹配")
    errors, codes = query.get("error", []), query.get("code", [])
    if errors:
        if len(errors) != 1 or not errors[0] or codes:
            raise _error("callback_invalid", "Platform OAuth 回调参数无效")
        raise _interaction(errors[0])
    if len(codes) != 1 or not codes[0]:
        raise _error("callback_invalid", "Platform OAuth 回调缺少唯一授权码")
    return codes[0]


class _AuthFormParser(HTMLParser):
    """只识别页面中明确的官方认证表单，不执行表单或页面脚本。"""

    def __init__(self) -> None:
        super().__init__()
        self.reason = ""

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag != "form" or self.reason:
            return
        for key, action in attrs:
            if key == "action" and action:
                try:
                    parsed = urlsplit(urljoin(_AUTHORIZE_URL, action))
                    if (parsed.scheme == "https" and parsed.hostname == "auth.openai.com"
                            and parsed.port in (None, 443) and not parsed.username and not parsed.password):
                        self.reason = _INTERACTION_ROUTES.get(parsed.path.rstrip("/"), "")
                except ValueError:
                    pass


def _terminal_authorization(response: Any, path: str) -> None:
    reason = _INTERACTION_ROUTES.get(path.rstrip("/"))
    if reason:
        raise _interaction(reason)
    try:
        payload = response.json()
    except Exception:
        payload = None
    if isinstance(payload, dict):
        page = payload.get("page")
        reason = page.get("type") if isinstance(page, dict) else payload.get("type")
        if isinstance(reason, str):
            raise _interaction(reason)
        remote_error = payload.get("error")
        if isinstance(remote_error, str):
            raise _interaction(remote_error)
        if isinstance(remote_error, dict) and isinstance(remote_error.get("code"), str):
            raise _interaction(remote_error["code"])
    text = getattr(response, "text", "")
    if isinstance(text, str):
        parser = _AuthFormParser()
        parser.feed(text[:65536])
        if parser.reason:
            raise _interaction(parser.reason)
    raise _error("response_invalid", "Platform OAuth 未返回授权码或可识别的认证页面")


def _jwt_claims(token: str) -> dict[str, Any]:
    """仅解析服务端返回 JWT 的声明用于一致性检查，此处不校验签名。"""
    try:
        parts = token.split(".")
        if len(parts) != 3 or not all(parts) or len(token) > 131072:
            raise ValueError
        data = base64.b64decode(parts[1] + "=" * (-len(parts[1]) % 4), altchars=b"-_", validate=True)
        claims = json.loads(data)
        if not isinstance(claims, dict):
            raise ValueError
        expiry = claims.get("exp")
        if isinstance(expiry, bool) or not isinstance(expiry, (int, float)) or not math.isfinite(expiry):
            raise ValueError
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise _error("credentials_invalid", "Platform OAuth 凭据声明格式无效") from None
    if expiry <= time.time():
        raise _error("credentials_expired", "Platform OAuth 返回的凭据已过期")
    return claims


def _validate_email(claims: Mapping[str, Any], email: str) -> None:
    profile = claims.get(_PROFILE_CLAIM)
    candidates = []
    if "email" in claims:
        candidates.append(_email(claims["email"]))
    if isinstance(profile, dict) and "email" in profile:
        candidates.append(_email(profile["email"]))
    if not candidates or any(candidate != email for candidate in candidates):
        raise _error("identity_mismatch", "Platform OAuth 凭据与目标账号身份不匹配")


def _credentials(response: Any, email: str, nonce: str, target_user_id: str, target_workspace_id: str) -> PlatformCredentials:
    _check_http(response)
    try:
        payload = response.json()
    except Exception:
        raise _error("response_invalid", "Platform OAuth 换票响应格式无效") from None
    if not isinstance(payload, dict):
        raise _error("response_invalid", "Platform OAuth 换票响应格式无效")
    at, rt, it = (payload.get(key) for key in ("access_token", "refresh_token", "id_token"))
    if not isinstance(at, str) or not at.strip():
        raise _error("access_token_missing", "Platform OAuth 未返回有效 Access Token")
    if not isinstance(rt, str) or not rt.strip():
        raise _error("refresh_token_missing", "Platform OAuth 未返回有效 Refresh Token")
    if it is not None and not isinstance(it, str):
        raise _error("credentials_invalid", "Platform OAuth ID Token 格式无效")
    claims = _jwt_claims(at)
    if claims.get("client_id") != _CLIENT_ID:
        raise _error("client_mismatch", "Platform OAuth 凭据客户端不匹配")
    _validate_email(claims, email)
    auth = claims.get(_AUTH_CLAIM)
    auth = auth if isinstance(auth, dict) else {}
    user_id = auth.get("chatgpt_user_id") or auth.get("user_id")
    if target_user_id and user_id != target_user_id:
        raise _error("identity_mismatch", "Platform OAuth 凭据与目标用户或工作空间不匹配")
    # Platform AT 跨产品使用，不必绑定 ChatGPT 工作空间；明确携带时才核对。
    if (target_workspace_id and "chatgpt_account_id" in auth
            and auth["chatgpt_account_id"] != target_workspace_id):
        raise _error("identity_mismatch", "Platform OAuth 凭据与目标用户或工作空间不匹配")
    if it:
        id_claims = _jwt_claims(it)
        audiences = id_claims.get("aud")
        if audiences != _CLIENT_ID and audiences != [_CLIENT_ID]:
            raise _error("client_mismatch", "Platform OAuth ID Token 客户端不匹配")
        _validate_email(id_claims, email)
        if "nonce" in id_claims and id_claims["nonce"] != nonce:
            raise _error("nonce_mismatch", "Platform OAuth ID Token 随机标识不匹配")
    return PlatformCredentials(at, rt, it or "", int(claims["exp"]))


@contextmanager
def _suspend_protocol_debug_capture():
    """Platform OAuth 的单次凭据不进入外层原始抓包，退出后恢复原上下文。"""
    from core.registration import debug as registration_debug

    token = registration_debug._CURRENT_SESSION.set(None)
    try:
        yield
    finally:
        registration_debug._CURRENT_SESSION.reset(token)


@_suspend_protocol_debug_capture()
def obtain_platform_credentials(
    session: Any,
    email: str,
    *,
    checkpoint: Callable[[], None] | None = None,
    target_user_id: str = "",
    target_workspace_id: str = "",
) -> PlatformCredentials:
    """以同一活会话获取 Platform RT；不登录、不自动同意，也不重发换票。"""
    expected_email = _email(email)
    if not expected_email:
        raise _error("identity_invalid", "Platform OAuth 缺少有效的目标邮箱")
    device_id = getattr(session, "device_id", None)
    if not isinstance(device_id, str) or not device_id.strip():
        raise _error("session_invalid", "Platform OAuth 缺少现有会话设备标识")
    state, nonce, verifier = secrets.token_urlsafe(32), secrets.token_urlsafe(32), secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode("ascii")).digest()).decode("ascii").rstrip("=")
    params = {
        "client_id": _CLIENT_ID, "redirect_uri": _CALLBACK_URL,
        "scope": "openid profile email offline_access", "audience": "https://api.openai.com/v1",
        "response_type": "code", "response_mode": "query", "code_challenge": challenge,
        "code_challenge_method": "S256", "state": state, "nonce": nonce, "device_id": device_id,
        "login_hint": expected_email, "screen_hint": "login_or_signup", "issuer": "https://auth.openai.com",
        "auth0Client": _AUTH0_CLIENT,
    }
    scope = current_scope()
    # OAuth code 是单次凭据；保留会话画像、计量与观察，暂停继承 AT 自动重发。
    with scope.suspend() if scope is not None else nullcontext():
        url = _AUTHORIZE_URL
        request_params = params
        for hop in range(_MAX_REDIRECTS):
            kwargs = {"params": request_params} if request_params else {}
            navigate_headers = getattr(session, "get_auth_navigate_headers", None)
            if callable(navigate_headers):
                kwargs["headers"] = navigate_headers(referer="https://platform.openai.com/" if hop == 0 else url)
            response = _request(session, "get", url, checkpoint, **kwargs)
            status = _check_http(response, allow_redirect=True)
            if status not in _REDIRECT_STATUSES:
                _terminal_authorization(response, urlsplit(url).path)
            parsed, is_callback = _trusted_redirect(url, _header(response, "Location"))
            if is_callback:
                code = _authorization_code(parsed, state)
                break
            # 查询参数单独传入，避免会话熔断日志直接记录完整 OAuth 跳转 URL。
            url = urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))
            request_params = parse_qs(parsed.query, keep_blank_values=True, max_num_fields=50, errors="strict")
        else:
            raise _error("redirect_limit", "Platform OAuth 跳转次数超过限制")
        response = _request(
            session, "post", _TOKEN_URL, checkpoint,
            headers={"Content-Type": "application/json", "Accept": "application/json", "auth0-client": _AUTH0_CLIENT},
            json={"grant_type": "authorization_code", "client_id": _CLIENT_ID,
                  "code": code, "code_verifier": verifier, "redirect_uri": _CALLBACK_URL},
        )
        return _credentials(response, expected_email, nonce, target_user_id, target_workspace_id)
