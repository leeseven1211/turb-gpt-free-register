"""注册会话对齐时的 Cookie 属性及作用域（含 host-only）保留、oai-did 补齐与旧传输回滚辅助。"""
from __future__ import annotations

import copy
from http.cookiejar import Cookie
from typing import Any

_OAI_DOMAINS = ("chatgpt.com", "auth.openai.com", "sentinel.openai.com")
_MISSING = object()


def _cookie_domain_arg(cookie: Any) -> str:
    raw = str(getattr(cookie, "domain", "") or "").strip()
    if raw and getattr(cookie, "domain_initial_dot", False) and not raw.startswith("."):
        return f".{raw}"
    return raw


def _cookie_expires_arg(cookie: Any) -> int | float | None:
    raw_expires = getattr(cookie, "expires", None)
    if isinstance(raw_expires, (int, float)) and not isinstance(raw_expires, bool):
        return raw_expires
    return None


def clone_cookie(cookie: Any, *, value_override: Any = _MISSING) -> Cookie:
    """完整复制 Cookie，忠实保留 domain_specified=False（host-only）、secure、expires 与 path。"""
    val = getattr(cookie, "value", None) if value_override is _MISSING else value_override
    normalized_value = "" if val is None else str(val)
    if isinstance(cookie, Cookie):
        cloned = copy.copy(cookie)
        cloned._rest = dict(getattr(cookie, "_rest", {}) or {})
        cloned.value = normalized_value
        return cloned
    raw_domain = str(getattr(cookie, "domain", "") or "").strip().lower()
    domain_specified = bool(getattr(cookie, "domain_specified", bool(raw_domain)))
    domain_initial_dot = bool(
        getattr(cookie, "domain_initial_dot", domain_specified and raw_domain.startswith(".")),
    )
    path = str(getattr(cookie, "path", "/") or "/")
    path_specified = bool(getattr(cookie, "path_specified", True))
    raw_expires = _cookie_expires_arg(cookie)
    expiry_int = int(raw_expires) if raw_expires is not None else None
    discard = getattr(cookie, "discard", expiry_int is None)
    rest = getattr(cookie, "_rest", None)
    if not isinstance(rest, dict):
        rest = getattr(cookie, "rest", None)
    return Cookie(
        version=int(getattr(cookie, "version", 0) or 0),
        name=str(getattr(cookie, "name", "")),
        value=normalized_value,
        port=getattr(cookie, "port", None),
        port_specified=bool(getattr(cookie, "port_specified", False)),
        domain=raw_domain or "chatgpt.com",
        domain_specified=domain_specified,
        domain_initial_dot=domain_initial_dot,
        path=path,
        path_specified=path_specified,
        secure=bool(getattr(cookie, "secure", False)),
        expires=expiry_int,
        discard=bool(discard) if isinstance(discard, bool) else (expiry_int is None),
        comment=getattr(cookie, "comment", None),
        comment_url=getattr(cookie, "comment_url", None),
        rest=dict(rest) if isinstance(rest, dict) else {},
        rfc2109=bool(getattr(cookie, "rfc2109", False)),
    )


def apply_oai_did_cookies(cookies_obj: Any, device_id: str) -> None:
    """补齐 oai-did；已有同域条目继承原有作用域与 secure/expires，同值不降级覆写。"""
    if cookies_obj is None:
        return
    jar = getattr(cookies_obj, "jar", None)
    jar_setter = getattr(jar, "set_cookie", None)
    cookies_setter = getattr(cookies_obj, "set", None)
    if not callable(cookies_setter) and not callable(jar_setter):
        return
    existing_by_host: dict[str, list[Any]] = {host: [] for host in _OAI_DOMAINS}
    if jar is not None:
        for item in list(jar):
            if getattr(item, "name", None) != "oai-did":
                continue
            host = str(getattr(item, "domain", "") or "").lower().lstrip(".")
            if host in existing_by_host:
                existing_by_host[host].append(item)

    for domain in _OAI_DOMAINS:
        matches = existing_by_host.get(domain) or []
        if matches:
            for item in matches:
                if getattr(item, "value", None) == device_id:
                    continue
                if callable(jar_setter):
                    jar_setter(clone_cookie(item, value_override=device_id))
                elif callable(cookies_setter):
                    cookies_setter(
                        "oai-did",
                        device_id,
                        domain=_cookie_domain_arg(item) or domain,
                        path=getattr(item, "path", "/") or "/",
                        secure=bool(getattr(item, "secure", False)),
                        expires=_cookie_expires_arg(item),
                    )
            continue
        if callable(cookies_setter):
            cookies_setter("oai-did", device_id, domain=domain, path="/")


def snapshot_session_and_transport(
    session: Any, old_transport: Any, *, replace_transport: bool,
) -> tuple[dict[str, Any], dict[str, Any] | None, list[Any] | None]:
    saved_attrs = {
        name: getattr(session, name, _MISSING)
        for name in (
            "device_id",
            "browser_profile",
            "chrome_identity",
            "session",
            "_synced_registration_snapshot_marker",
        )
    }
    saved_headers = None
    saved_oai_cookies = None
    if not replace_transport and old_transport is not None:
        headers_obj = getattr(old_transport, "headers", None)
        if isinstance(headers_obj, dict):
            saved_headers = dict(headers_obj)
        jar = getattr(getattr(old_transport, "cookies", None), "jar", None)
        if jar is not None:
            saved_oai_cookies = [
                clone_cookie(item)
                for item in list(jar)
                if getattr(item, "name", None) == "oai-did"
                and str(getattr(item, "domain", "") or "").lower().lstrip(".") in _OAI_DOMAINS
            ]
    return saved_attrs, saved_headers, saved_oai_cookies


def restore_session_and_transport(
    session: Any,
    saved_attrs: dict[str, Any],
    *,
    replace_transport: bool,
    new_transport: Any,
    old_transport: Any,
    saved_headers: dict[str, Any] | None,
    saved_oai_cookies: list[Any] | None,
) -> None:
    for name, value in saved_attrs.items():
        if value is _MISSING:
            if hasattr(session, name):
                delattr(session, name)
        else:
            setattr(session, name, value)
    if replace_transport:
        close_quietly(new_transport)
        return
    if old_transport is None:
        return
    if saved_headers is not None:
        headers_obj = getattr(old_transport, "headers", None)
        if isinstance(headers_obj, dict):
            headers_obj.clear()
            headers_obj.update(saved_headers)
    if saved_oai_cookies is not None:
        jar = getattr(getattr(old_transport, "cookies", None), "jar", None)
        if jar is not None:
            for item in list(jar):
                if (
                    getattr(item, "name", None) == "oai-did"
                    and str(getattr(item, "domain", "") or "").lower().lstrip(".") in _OAI_DOMAINS
                ):
                    jar.clear(item.domain, item.path, item.name)
            for orig in saved_oai_cookies:
                jar.set_cookie(clone_cookie(orig))


def close_quietly(transport: Any) -> None:
    if transport is None:
        return
    try:
        transport.close()
    except Exception:
        pass
