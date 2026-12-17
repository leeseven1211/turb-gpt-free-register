"""从本轮已返回的页面和内存会话提取有限改密诊断，不发起请求。"""
from __future__ import annotations

import base64
import json
import time
from html.parser import HTMLParser
from itertools import islice
from urllib.parse import unquote, urljoin, urlsplit

from core.auth.protocol.auth_errors import _reraise_control

_HOSTS = {"auth.openai.com", "chatgpt.com"}
_PATHS = {
    "/", "/authorize", "/oauth/authorize", "/api/accounts/authorize",
    "/api/auth/callback/openai", "/auth/login", "/log-in", "/log-in/password",
    "/create-account", "/create-account/password", "/email-verification",
    "/reset-password", "/reset-password/new-password", "/workspace", "/about-you",
    "/mfa-challenge", "/api/accounts/password/send-otp", "/api/accounts/password/reset",
}
_PAGE_TYPES = {
    "email_otp_verification", "email_otp", "new_password", "password_reset",
    "reset_password", "reset_password_start", "login_password", "create_account_password", "about_you", "mfa_challenge",
}
_MODES = _PAGE_TYPES | {
    "signup", "login", "passwordless_signup", "passwordless_login", "email_otp_send",
    "login_challenge", "existing_account", "existing_user",
}


def _route(value, *, base="https://auth.openai.com/"):
    """路径只返回固定集合，动态标识、查询与不可信地址均不透出。"""
    if not isinstance(value, str) or not value:
        return {"host": None, "path": None}
    if any(ord(ch) <= 32 or ord(ch) == 127 for ch in value) or "\\" in value:
        return {"host": "other", "path": "other"}
    try:
        parsed = urlsplit(urljoin(base, value))
        trusted = (
            parsed.scheme == "https" and parsed.hostname in _HOSTS
            and parsed.port in (None, 443) and parsed.username is None and parsed.password is None
        )
    except ValueError:
        trusted = False
    if not trusted:
        return {"host": "other", "path": "other"}
    return {"host": parsed.hostname, "path": parsed.path if parsed.path in _PATHS else "other"}


def _status(value):
    return value if type(value) is int and 100 <= value <= 599 else None


class _PageFacts(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.form_present = self.post_form_present = False
        self.action_present = False
        self.actions = set()
        self.pages = set()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag.lower() == "form":
            self.form_present = True
            self.post_form_present |= str(values.get("method") or "").lower() == "post"
        action = values.get("action") if tag.lower() == "form" else values.get("formaction")
        if action is not None:
            self.action_present = True
            route = _route(action, base=self.base)
            if route["host"] == "auth.openai.com" and route["path"] in _PATHS:
                self.actions.add(route["path"])
        for key in ("data-page", "data-page-type"):
            if values.get(key) in _PAGE_TYPES:
                self.pages.add(values[key])


def _response(response):
    value = str(getattr(response, "url", "") or "")
    route = _route(value)
    chain = []
    history = list(islice(getattr(response, "history", None) or (), 13))
    for item in [*history[:12], response]:
        chain.append({**_route(getattr(item, "url", "")), "status": _status(getattr(item, "status_code", None))})
    facts = {
        **route, "status": _status(getattr(response, "status_code", None)),
        "redirect_chain": chain, "history_truncated": len(history) > 12,
        "form_present": False, "post_form_present": False, "action_present": False,
        "action_paths": [], "page_types": [], "html_inspected": False, "missing_username_marker_present": False,
    }
    # 不把不可信页面中的表单或正文解释为本次官方认证状态。
    if route["host"] != "auth.openai.com":
        return facts
    body = getattr(response, "text", "")
    if not isinstance(body, str):
        return facts
    parser = _PageFacts(value)
    parser.feed(body[:524288])
    facts.update(
        html_inspected=True, form_present=parser.form_present, post_form_present=parser.post_form_present,
        action_present=parser.action_present, action_paths=sorted(parser.actions), page_types=sorted(parser.pages),
        missing_username_marker_present="reset_password_missing_username" in body[:524288],
    )
    return facts


def _context(session):
    """解码仅作未验证的诊断观察，不能据此认可认证、身份或重置状态。"""
    facts = {
        "context_present": False, "context_state": "absent", "context_verified": False,
        "context_modes": [], "context_page_types": [], "login_material_present": False,
        "username_present": False, "email_present": False, "session_id_present": False, "is_missing_session": False,
    }
    jar = session.session.cookies
    modes, pages = set(), set()
    decoded_count = 0
    for item in islice(getattr(jar, "jar", jar), 200):
        domain = str(getattr(item, "domain", "") or "").lstrip(".").lower()
        if domain not in _HOSTS | {"openai.com"}:
            continue
        expiry = getattr(item, "expires", None)
        if expiry is not None:
            if not isinstance(expiry, (int, float)):
                convert = getattr(expiry, "timestamp", None)
                expiry = convert() if callable(convert) else None
            if expiry is not None and expiry <= time.time():
                continue
        name = str(getattr(item, "name", "") or "")
        if domain == "chatgpt.com" and name.startswith("__Secure-next-auth.session-token"):
            facts["login_material_present"] |= bool(getattr(item, "value", None))
        if domain not in {"auth.openai.com", "openai.com"} or name != "oai-client-auth-session":
            continue
        facts["context_present"] = True
        raw = str(getattr(item, "value", "") or "")
        if len(raw) > 65536:
            continue
        raw = unquote(raw).strip('"')
        for part in raw.split(".")[:2]:
            try:
                payload = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
            except (ValueError, UnicodeError):
                continue
            if not isinstance(payload, dict):
                continue
            # JWT 首段是头部，不把它误报为已解析的客户端认证上下文。
            if "alg" in payload and set(payload) <= {"alg", "typ", "kid", "cty"}:
                continue
            payload = payload.get("oai-client-auth-session", payload)
            if not isinstance(payload, dict):
                continue
            decoded_count += 1
            facts["username_present"] |= bool(payload.get("username"))
            facts["email_present"] |= bool(payload.get("email"))
            facts["session_id_present"] |= bool(payload.get("session_id"))
            facts["is_missing_session"] |= payload.get("is_missing_session") is True
            page = payload.get("page")
            page = page if isinstance(page, dict) else {}
            nested = page.get("payload")
            for source in (payload, page, nested if isinstance(nested, dict) else {}):
                for key in ("mode", "auth_session_mode", "email_verification_mode", "screen_hint"):
                    value = source.get(key)
                    if isinstance(value, str) and value in _MODES:
                        modes.add(value)
            if page.get("type") in _PAGE_TYPES:
                pages.add(page["type"])
            break
    facts.update(
        context_state=("decoded" if decoded_count == 1 else "multiple" if decoded_count > 1
                       else "undecodable" if facts["context_present"] else "absent"),
        context_modes=sorted(modes), context_page_types=sorted(pages),
    )
    return facts


def reset_navigation_evidence(session, authorize_response, reset_response, *, entry_landing="", reset_referer=""):
    """可选证据读取失败不影响认证请求；控制异常仍按原规则传播。"""
    result = {"selected_entry": _route(entry_landing), "reset_referer": _route(reset_referer)}
    for key, reader in (
        ("entry", lambda: _response(authorize_response)),
        ("reset", lambda: _response(reset_response)),
        ("local_context", lambda: _context(session)),
    ):
        try:
            result[key] = reader()
        except Exception as exc:
            _reraise_control(exc)
            result[key] = {"inspection_state": "unavailable"}
    return result
