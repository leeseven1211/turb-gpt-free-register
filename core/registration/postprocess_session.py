"""无前置默认外壳的注册上下文，以及按真实内核快照一步构造的后处理会话。"""
from __future__ import annotations

from copy import deepcopy
from http.cookiejar import CookieJar
import logging
from typing import Any

from core.accounts.device_profile_service import build_protocol_identity
from core.registration._session_cookie_sync import (
    _OAI_DOMAINS,
    apply_oai_did_cookies,
    clone_cookie,
    close_quietly,
)
from core.registration.device_profile_capture import (
    _copy_transport_cookies,
    project_snapshot_to_device_profile,
)

logger = logging.getLogger(__name__)


class RegistrationRunContext:
    """注册阶段轻量上下文：只持有线路与计量/快照引用，不预建浏览器外壳或生成假指纹。"""

    def __init__(self, proxy: str, *, protocol_traffic: Any = None) -> None:
        self.proxy = str(proxy or "")
        self.session: Any = None
        self.device_id: str | None = None
        self.browser_profile: dict | None = None
        self._registration_capture_account_id: int | None = None
        self._registration_device_snapshot: dict | None = None
        self._salvaged_registration: bool = False
        if protocol_traffic is not None:
            self.protocol_traffic = protocol_traffic
        else:
            self.protocol_traffic = None
            try:
                from core.network.protocol_traffic import ProtocolTrafficCapture

                self.protocol_traffic = ProtocolTrafficCapture.for_current_context()
            except Exception:
                logger.debug("[流量] 初始化协议计量失败；业务继续")

    def close(self) -> None:
        transport = self.session
        self.session = None
        if transport is None:
            return
        close = getattr(transport, "close", None)
        if callable(close):
            try:
                close()
            except Exception:
                pass


def extract_clean_registration_extra_device(
    snapshot: dict | None,
    flow_result: dict | None,
    fallback_session: Any,
    *,
    driver_name: str,
) -> tuple[str | None, dict | None]:
    """优先从内核纯净快照提取落库设备字段；Rust 绝不写回 macOS 假占位画像。"""
    projected = project_snapshot_to_device_profile(snapshot)
    if isinstance(projected, dict):
        did = str(projected.get("device_id") or "").strip() or None
        bp = projected.get("browser_profile")
        if did and isinstance(bp, dict) and bp:
            return did, deepcopy(bp)
    raw_did = (
        (flow_result.get("device_id") if isinstance(flow_result, dict) else None)
        or getattr(fallback_session, "device_id", None)
    )
    device_id = str(raw_did or "").strip() or None
    if driver_name == "sentinel_rs":
        return device_id, None
    fallback_profile = getattr(fallback_session, "browser_profile", None)
    if isinstance(fallback_profile, dict) and fallback_profile:
        return device_id, deepcopy(fallback_profile)
    return device_id, None


def _apply_cookie_header(session: Any, cookie_header: Any, *, preserve_device_id: bool) -> int:
    if not isinstance(cookie_header, str) or not cookie_header.strip():
        return 0
    cookies_obj = getattr(getattr(session, "session", None), "cookies", None)
    if cookies_obj is None:
        return 0
    count = 0
    for part in cookie_header.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        name, value = part.split("=", 1)
        name, value = name.strip(), value.strip()
        if not name:
            continue
        if name.lower() == "oai-did":
            if preserve_device_id:
                continue
            if value:
                session.device_id = value
        for domain in _OAI_DOMAINS:
            try:
                cookies_obj.set(name, value, domain=domain, path="/")
                count += 1
            except Exception:
                logger.debug("后处理 Cookie 写入失败: %s", name)
    return count


def _oai_did_cookies(transport: Any) -> list[Any]:
    jar = getattr(getattr(transport, "cookies", None), "jar", None)
    if not isinstance(jar, CookieJar):
        return []
    return [
        clone_cookie(item) for item in list(jar)
        if getattr(item, "name", None) == "oai-did"
        and str(getattr(item, "domain", "") or "").lower().lstrip(".") in _OAI_DOMAINS
    ]


def _clear_oai_did_cookies(transport: Any) -> None:
    jar = getattr(getattr(transport, "cookies", None), "jar", None)
    if not isinstance(jar, CookieJar):
        return
    for item in list(jar):
        if getattr(item, "name", None) == "oai-did" and str(getattr(item, "domain", "") or "").lower().lstrip(".") in _OAI_DOMAINS:
            jar.clear(item.domain, item.path, item.name)


def _migrate_transport_cookies(existing_transport: Any, target_transport: Any, device_id: str) -> None:
    if (
        existing_transport is None
        or target_transport is None
        or target_transport is existing_transport
        or getattr(getattr(existing_transport, "cookies", None), "jar", None) is None
    ):
        return
    _clear_oai_did_cookies(target_transport)
    _copy_transport_cookies(existing_transport, target_transport)
    apply_oai_did_cookies(getattr(target_transport, "cookies", None), device_id)


def _finalize_postprocess_session(
    post_session: Any,
    *,
    browser_cls: Any,
    cookie_header: Any,
    preserve_device_id: bool,
    fallback_device_id: str | None,
    protocol_traffic: Any,
) -> None:
    if cookie_header:
        _apply_cookie_header(post_session, cookie_header, preserve_device_id=preserve_device_id)
    if fallback_device_id:
        cleaned_did = str(fallback_device_id).strip()
        if cleaned_did and (isinstance(post_session, browser_cls) or not getattr(post_session, "device_id", None)):
            post_session.device_id = cleaned_did
            apply_oai_did_cookies(getattr(getattr(post_session, "session", None), "cookies", None), cleaned_did)
    if protocol_traffic is not None:
        post_session.protocol_traffic = protocol_traffic


def _build_postprocess_session_impl(
    *, proxy: str, device_snapshot: dict | None = None, existing_transport: Any = None,
    cookie_header: Any = "", protocol_traffic: Any = None, fallback_device_id: str | None = None,
    use_snapshot: bool = True,
) -> Any:
    from core.auth.protocol.session import BrowserSession

    projected = project_snapshot_to_device_profile(device_snapshot) if use_snapshot else None
    identity = build_protocol_identity(projected) if projected is not None else None
    target_imp = str((identity or {}).get("chrome_identity", {}).get("impersonate") or "").strip()
    can_reuse = use_snapshot and existing_transport is not None and (
        not target_imp or getattr(existing_transport, "impersonate", None) == target_imp
    )
    saved_reused_oai = _oai_did_cookies(existing_transport) if can_reuse else []

    kwargs: dict[str, Any] = {"proxy": proxy, "detect_exit_geo": False}
    if identity is not None:
        kwargs["identity"] = identity
    if can_reuse:
        kwargs["transport_factory"] = lambda impersonate=None: existing_transport

    post_session = BrowserSession(**kwargs)
    try:
        if can_reuse and saved_reused_oai:
            _clear_oai_did_cookies(existing_transport)
            for orig in saved_reused_oai:
                existing_transport.cookies.jar.set_cookie(clone_cookie(orig))
            apply_oai_did_cookies(getattr(existing_transport, "cookies", None), post_session.device_id)
        elif existing_transport is not None and not can_reuse:
            _migrate_transport_cookies(
                existing_transport,
                getattr(post_session, "session", None),
                str(getattr(post_session, "device_id", "") or ""),
            )
        _finalize_postprocess_session(
            post_session, browser_cls=BrowserSession, cookie_header=cookie_header,
            preserve_device_id=(identity is not None),
            fallback_device_id=(fallback_device_id if identity is None else None),
            protocol_traffic=protocol_traffic,
        )
        if identity is not None:
            post_session._synced_registration_snapshot_marker = (
                identity["device_id"], str((device_snapshot or {}).get("profile_driver") or ""),
            )
        if existing_transport is not None and not can_reuse and getattr(post_session, "session", None) is not existing_transport:
            close_quietly(existing_transport)
    except Exception:
        if not can_reuse:
            close_quietly(post_session)
        raise
    return post_session


def build_postprocess_session(
    *, proxy: str, device_snapshot: dict | None = None, existing_transport: Any = None,
    cookie_header: Any = "", protocol_traffic: Any = None, fallback_device_id: str | None = None,
    fallback_to_base: bool = False,
) -> Any:
    """按内核快照一步构建后处理 BrowserSession；跳过预建 macOS 默认外壳。"""
    try:
        return _build_postprocess_session_impl(
            proxy=proxy, device_snapshot=device_snapshot, existing_transport=existing_transport,
            cookie_header=cookie_header, protocol_traffic=protocol_traffic,
            fallback_device_id=fallback_device_id, use_snapshot=True,
        )
    except Exception as exc:
        if not fallback_to_base:
            raise
        logger.warning("后处理会话按快照构造失败，退回基础会话：%s", type(exc).__name__)
        return _build_postprocess_session_impl(
            proxy=proxy, existing_transport=existing_transport, cookie_header=cookie_header,
            protocol_traffic=protocol_traffic, fallback_device_id=fallback_device_id, use_snapshot=False,
        )


def prepare_postprocess_session(
    reg_ctx: Any, *, proxy: str, snapshot: dict | None, flow_result: dict | None = None,
    injected_session: Any = None, cookie_header: Any = "", sync_injected: bool = True,
    fallback_to_base: bool = False,
) -> Any:
    """复用内核已构造会话或测试注入会话，否则按快照构造后处理 BrowserSession 并交接传输。"""
    if isinstance(flow_result, dict) and flow_result.get("postprocess_session") is not None:
        return flow_result["postprocess_session"]
    if injected_session is not None:
        if sync_injected and isinstance(snapshot, dict):
            from core.registration.device_profile_capture import sync_postprocess_session

            sync_postprocess_session(injected_session, snapshot)
        return injected_session
    handed = flow_result.get("transport") if isinstance(flow_result, dict) else None
    if handed is None:
        handed = getattr(reg_ctx, "session", None)
    post = build_postprocess_session(
        proxy=getattr(reg_ctx, "proxy", None) or proxy, device_snapshot=snapshot,
        existing_transport=handed, cookie_header=cookie_header,
        protocol_traffic=getattr(reg_ctx, "protocol_traffic", None),
        fallback_device_id=(flow_result.get("device_id") if isinstance(flow_result, dict) else None) or getattr(reg_ctx, "device_id", None),
        fallback_to_base=fallback_to_base,
    )
    reg_ctx.session = None
    return post
