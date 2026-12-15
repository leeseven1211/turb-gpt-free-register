"""三大注册内核的设备档案投影、证据分级落库与后处理会话对齐（不动 runner.py）。"""
from __future__ import annotations

import logging
from copy import deepcopy
from typing import Any

from core.registration._protocol_oss_2_projection import _project_protocol_oss_2_snapshot
from core.registration._session_cookie_sync import (
    _cookie_domain_arg,
    _cookie_expires_arg,
    apply_oai_did_cookies,
    clone_cookie,
    close_quietly,
    restore_session_and_transport,
    snapshot_session_and_transport,
)

logger = logging.getLogger(__name__)


def classify_registration_origin(
    snapshot: dict | None,
    *,
    driver_name: str = "",
    salvaged: bool = False,
) -> str:
    """严格按快照事实区分 birth（确认新建）与 operational，禁止按前缀推断。"""
    snap = snapshot if isinstance(snapshot, dict) else {}
    capture_kind = str(snap.get("capture_kind") or "").strip()
    operation = str(snap.get("operation") or "").strip()
    profile_driver = str(snap.get("profile_driver") or driver_name or "").strip().lower()

    if capture_kind == "registration" and operation == "registration":
        if profile_driver == "sentinel_rs":
            return "registration_native"
        if profile_driver == "protocol_oss_2":
            return "registration_protocol"
        if profile_driver in {"browser_roxy", "roxy"}:
            return "registration_roxy"
        if "native" in str(driver_name).lower() or "sentinel_rs" in str(driver_name).lower():
            return "registration_native"
        if "roxy" in str(driver_name).lower():
            return "registration_roxy"
        return "registration_protocol"

    if operation == "registration_resume":
        return "registration_resume"
    if salvaged and operation != "registration":
        return "registration_native_salvaged"
    return "registration_login"


def _project_sentinel_rs_snapshot(snapshot: dict) -> dict | None:
    from core.kernels.rust.sentinel_rs.device_bridge import native_registration_profile, native_runtime_snapshot

    snap = native_runtime_snapshot(snapshot)
    if snap is None:
        return None
    candidate = (
        snap if snap.get("capture_kind") == "registration" and snap.get("operation") == "registration"
        else {**snap, "capture_kind": "registration", "operation": "registration"}
    )
    projected = native_registration_profile(candidate)
    if projected is None:
        return None
    return {
        "device_id": snap["device_id"].strip(),
        "browser_profile": projected,
        "impersonate": projected["impersonate"],
    }


def project_snapshot_to_device_profile(snapshot: dict | None) -> dict | None:
    """将注册或打捞得到的内核快照投影为纯净设备档案字典。"""
    if not isinstance(snapshot, dict):
        return None
    driver = str(snapshot.get("profile_driver") or "").strip().lower()
    if driver == "sentinel_rs":
        return _project_sentinel_rs_snapshot(snapshot)
    if driver == "protocol_oss_2":
        return _project_protocol_oss_2_snapshot(snapshot)
    return None


def persist_registration_device_profile(
    account_id: int,
    email: str,
    snapshot: dict | None,
    *,
    driver_name: str = "",
    salvaged: bool = False,
) -> bool:
    """按快照真实证据写入长期档案（overwrite=False），绝不破坏既有主档或抛出异常影响注册。"""
    try:
        projected = project_snapshot_to_device_profile(snapshot)
        if projected is None:
            return False
        origin = classify_registration_origin(snapshot, driver_name=driver_name, salvaged=salvaged)
        from core.storage.accounts import device_profiles

        return bool(device_profiles.save_profile(
            int(account_id), str(email or ""), projected, origin=origin, overwrite=False,
        ))
    except Exception as exc:
        logger.warning("注册设备档案写入失败（type=%s）", type(exc).__name__)
        return False


def _copy_transport_cookies(old_transport: Any, new_transport: Any) -> None:
    """迁移 Cookie 时完整保留作用域（含 host-only）、安全属性（secure）与有效期（expires）。"""
    jar = getattr(getattr(old_transport, "cookies", None), "jar", None)
    if jar is None:
        return
    target_cookies = getattr(new_transport, "cookies", None)
    if target_cookies is None:
        raise RuntimeError("target_transport_missing_cookies")
    target_jar = getattr(target_cookies, "jar", None)
    jar_setter = getattr(target_jar, "set_cookie", None)
    cookies_setter = getattr(target_cookies, "set_cookie", None)
    set_fallback = getattr(target_cookies, "set", None)
    if not callable(jar_setter) and not callable(cookies_setter) and not callable(set_fallback):
        raise RuntimeError("target_transport_missing_cookies")
    for cookie in list(jar):
        name = getattr(cookie, "name", None)
        if not isinstance(name, str) or not name:
            continue
        cloned = clone_cookie(cookie)
        if callable(jar_setter):
            jar_setter(cloned)
        elif callable(cookies_setter):
            cookies_setter(cloned)
        else:
            set_fallback(
                cloned.name,
                cloned.value,
                domain=_cookie_domain_arg(cloned),
                path=cloned.path or "/",
                secure=bool(cloned.secure),
                expires=_cookie_expires_arg(cloned),
            )


def sync_postprocess_session(session: Any, snapshot: dict | None) -> bool:
    """F1/F2：两阶段准备后原子提交后处理会话；任意步骤失败时完整保留原会话与传输对象。"""
    if session is None or not isinstance(snapshot, dict):
        return False
    marker = (str(snapshot.get("device_id") or "").strip(), str(snapshot.get("profile_driver") or ""))
    if getattr(session, "_synced_registration_snapshot_marker", None) == marker and marker[0]:
        return True

    new_transport = None
    try:
        projected = project_snapshot_to_device_profile(snapshot)
        if projected is None:
            return False
        from core.accounts.device_profile_service import build_protocol_identity

        geo = getattr(session, "exit_geo", None)
        identity = build_protocol_identity(projected, geo=geo if isinstance(geo, dict) else {})
        if identity is None:
            return False

        old_transport = getattr(session, "session", None)
        new_chrome = dict(identity["chrome_identity"])
        target_imp = str(new_chrome.get("impersonate") or "").strip()
        new_device_id = identity["device_id"]
        new_browser_profile = deepcopy(identity["browser_profile"])
        replace_transport = bool(
            old_transport is not None
            and target_imp
            and getattr(old_transport, "impersonate", None) != target_imp
        )
        if replace_transport:
            from config.browser import REQUEST_TIMEOUT
            from core.network.wreq_transport import Session as WreqSession

            new_transport = WreqSession(impersonate=target_imp)
            if getattr(session, "proxy", None):
                new_transport.proxies = {"http": session.proxy, "https": session.proxy}
            new_transport.timeout = getattr(old_transport, "timeout", None) or REQUEST_TIMEOUT
            _copy_transport_cookies(old_transport, new_transport)
            apply_oai_did_cookies(getattr(new_transport, "cookies", None), new_device_id)
    except Exception as exc:
        close_quietly(new_transport)
        logger.warning("同步注册后处理会话失败，保留原会话（type=%s）", type(exc).__name__)
        return False

    saved_attrs, saved_headers, saved_oai_cookies = snapshot_session_and_transport(
        session, old_transport, replace_transport=replace_transport,
    )
    try:
        session.device_id = new_device_id
        session.browser_profile = new_browser_profile
        session.chrome_identity = new_chrome
        if replace_transport:
            session.session = new_transport
        else:
            apply_oai_did_cookies(getattr(old_transport, "cookies", None), new_device_id)
        sync_headers = getattr(session, "sync_default_headers", None)
        if callable(sync_headers):
            sync_headers()
        session._synced_registration_snapshot_marker = marker
    except Exception as exc:
        restore_session_and_transport(
            session, saved_attrs,
            replace_transport=replace_transport, new_transport=new_transport,
            old_transport=old_transport, saved_headers=saved_headers, saved_oai_cookies=saved_oai_cookies,
        )
        logger.warning("同步注册后处理会话失败，保留原会话（type=%s）", type(exc).__name__)
        return False

    if replace_transport:
        close_quietly(old_transport)
    return True
