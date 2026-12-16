"""按页面提供的路由导航到密码页，不提交认证凭据。"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class OpenOfferedPasswordLoginDependencies:
    """Capabilities resolved by the domain at this invocation."""
    HTMLParser: Any
    urljoin: Any
    urlparse: Any
    ProtocolV2AuthError: Any
    _EMAIL_PATH: Any
    _PASSWORD_PATH: Any
    _request_diagnostics: Any
    _response_status: Any
    logger: Any

def _open_offered_password_login(
    session,
    final_url: str,
    *,
    allow_standard_route: bool = True,
    require_standard_route: bool = True,
    _deps: OpenOfferedPasswordLoginDependencies,
) -> str:
    """检查密码入口；可按账号状态决定标准路由未提供时是否继续邮箱验证。"""
    HTMLParser = _deps.HTMLParser
    urljoin = _deps.urljoin
    urlparse = _deps.urlparse
    ProtocolV2AuthError = _deps.ProtocolV2AuthError
    _EMAIL_PATH = _deps._EMAIL_PATH
    _PASSWORD_PATH = _deps._PASSWORD_PATH
    _request_diagnostics = _deps._request_diagnostics
    _response_status = _deps._response_status
    logger = _deps.logger
    def trusted_path(url: str, path: str) -> bool:
        parsed = urlparse(url)
        return (
            parsed.scheme == "https" and parsed.netloc.lower() == "auth.openai.com"
            and parsed.path.rstrip("/") == path
        )

    def unavailable() -> ProtocolV2AuthError:
        error = ProtocolV2AuthError(
            "password_login_unavailable", category="auth", roxy_fallback_allowed=True,
        )
        error.mutation_submitted = False
        error.action_dispatched = False
        return error

    def navigate(url: str, referer: str):
        try:
            response = session.get(
                url, headers=session.get_auth_navigate_headers(referer=referer),
                allow_redirects=True,
            )
            try:
                response.raise_for_status()
            except Exception as exc:
                if getattr(exc, "response", None) is None:
                    exc.response = response
                raise
            return response
        except Exception as exc:
            error = unavailable()
            error.category = "network"
            error.diagnostics = _request_diagnostics(
                exc, operation="password_login",
                response_observed=_response_status(getattr(exc, "response", None)) is not None,
            )
            raise error from exc

    if not trusted_path(final_url, "/email-verification"):
        raise unavailable()
    logger.info("[查活][Protocol v2] 检查邮箱验证页上的密码登录入口")
    response = navigate(final_url, _EMAIL_PATH)
    current_url = str(getattr(response, "url", "") or final_url)
    if trusted_path(current_url, "/log-in/password"):
        return current_url
    if not trusted_path(current_url, "/email-verification"):
        raise unavailable()

    class PasswordLinkParser(HTMLParser):
        target = ""

        def handle_starttag(self, tag, attrs):
            if tag.lower() != "a" or self.target:
                return
            href = dict(attrs).get("href") or ""
            target = urljoin(current_url, href)
            if trusted_path(target, "/log-in/password"):
                self.target = target

    parser = PasswordLinkParser()
    parser.feed(str(getattr(response, "text", "") or ""))
    if not parser.target and not allow_standard_route:
        logger.info("[查活][Protocol v2] 页面未提供密码登录入口，继续邮箱验证码")
        return current_url
    if parser.target:
        logger.info("[查活][Protocol v2] 发现密码登录入口，优先验证保存的密码")
    # 标准密码页是既有登录路由；只做导航，并以服务端真实落点决定能否提交密码。
    try:
        response = navigate(parser.target or _PASSWORD_PATH, current_url)
    except ProtocolV2AuthError as exc:
        status = (getattr(exc, "diagnostics", {}) or {}).get("http_status")
        if not require_standard_route and int(status or 0) == 404:
            logger.info("[查活][Protocol v2] 标准密码路由返回 404，继续邮箱验证码")
            return current_url
        raise
    password_url = str(getattr(response, "url", "") or "")
    if not trusted_path(password_url, "/log-in/password"):
        if not require_standard_route and trusted_path(password_url, "/email-verification"):
            logger.info("[查活][Protocol v2] 服务端未提供密码登录页，继续邮箱验证码")
            return password_url
        raise unavailable()
    logger.info("[查活][Protocol v2] 服务端已允许进入密码登录页")
    return password_url
