"""三大注册内核的设备档案投影、证据分级落库与后处理会话对齐（不动 runner.py）。"""
from __future__ import annotations

import logging
import re
from copy import deepcopy
from typing import Any

logger = logging.getLogger(__name__)

_NON_CHROME_PREFIXES = ("safari", "ios_safari", "firefox")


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


def _parse_screen_dims(raw: dict[str, Any]) -> tuple[int, int]:
    sw = raw.get("screen_width")
    sh = raw.get("screen_height")
    if isinstance(sw, (int, float)) and isinstance(sh, (int, float)) and sw > 0 and sh > 0:
        return int(sw), int(sh)
    screen_str = str(raw.get("screen") or "").strip().lower()
    if "x" in screen_str:
        left, right = screen_str.split("x", 1)
        if left.isdigit() and right.isdigit():
            return int(left), int(right)
    return 1920, 1080


def _quoted_hint(value: Any, default: str) -> str:
    text = str(value if value is not None else "").strip()
    if not text:
        return default
    if len(text) >= 2 and text.startswith('"') and text.endswith('"'):
        return text
    escaped = text.replace('"', '\\"')
    return f'"{escaped}"'


def _project_protocol_oss_2_snapshot(snapshot: dict) -> dict | None:
    """F2：从纯净 flow_result device_snapshot['raw_payload'] 投影设备档案，不混入 macOS 会话字段。"""
    device_id = str(snapshot.get("device_id") or "").strip()
    raw = snapshot.get("raw_payload")
    if not device_id or not isinstance(raw, dict) or not raw:
        return None

    btype = str(raw.get("browser_type") or "chrome").strip().lower()
    raw_imp = str(raw.get("impersonate") or snapshot.get("emulation") or "chrome152").strip()
    impersonate = raw_imp.removeprefix("Profile.").removeprefix("Emulation.").lower() or "chrome152"
    sw, sh = _parse_screen_dims(raw)
    viewport = raw.get("viewport") if isinstance(raw.get("viewport"), dict) else {}
    vw = int(viewport.get("width") or raw.get("viewport_width") or sw)
    vh = int(viewport.get("height") or raw.get("viewport_height") or max(0, sh - 87))
    ua = str(raw.get("user_agent") or "").strip()
    lang = str(raw.get("lang") or raw.get("navigator_language") or raw.get("locale") or "en-US").strip()
    lang_full = str(raw.get("lang_full") or raw.get("accept_language") or f"{lang},en;q=0.9").strip()
    langs = list(raw.get("languages") or [])
    if not langs:
        langs = [part.split(";", 1)[0].strip() for part in lang_full.split(",") if part.split(";", 1)[0].strip()] or [lang]
    dpr = raw.get("device_pixel_ratio") or (2.0 if "safari" in btype else 1.0)
    cores = int(raw.get("hardware_concurrency") or 8)
    mem = raw.get("device_memory") if isinstance(raw.get("device_memory"), (int, float)) and raw.get("device_memory", 0) > 0 else 8
    heap = int(raw.get("js_heap_size_limit") or 4294967296)

    is_safari = btype in {"mac_safari", "ios_safari"}
    is_firefox = btype == "firefox"
    family = "safari" if is_safari else "firefox" if is_firefox else "chrome"
    device_os = "iOS" if btype == "ios_safari" else "macOS" if btype == "mac_safari" else "Windows"
    default_platform = "iPhone" if btype == "ios_safari" else ("Win32" if device_os == "Windows" else "MacIntel")
    default_vendor = "Apple Computer, Inc." if family == "safari" else ("Google Inc." if family == "chrome" else "")
    nav_platform = raw.get("navigator_platform") or raw.get("platform") or default_platform
    raw_vendor = raw.get("navigator_vendor")
    if raw_vendor is None:
        raw_vendor = raw.get("vendor")
    nav_vendor = default_vendor if raw_vendor is None else raw_vendor
    profile: dict[str, Any] = {
        "device_os": device_os,
        "browser_os": device_os,
        "browser_family": family,
        "browser_type": btype,
        "impersonate": impersonate,
        "user_agent": ua,
        "navigator_platform": str(nav_platform),
        "navigator_vendor": str(nav_vendor),
        "user_agent_data_platform": device_os,
        "screen_width": sw,
        "screen_height": sh,
        "screen_avail_width": sw,
        "screen_avail_height": max(0, sh - (0 if btype == "ios_safari" else 40 if device_os == "Windows" else 25)),
        "outer_width": sw,
        "outer_height": max(0, sh - (0 if btype == "ios_safari" else 40 if device_os == "Windows" else 25)),
        "viewport_width": vw,
        "viewport_height": vh,
        "color_depth": 24,
        "device_pixel_ratio": float(dpr),
        "hardware_concurrency": cores,
        "device_memory": mem,
        "js_heap_size_limit": heap,
        "max_touch_points": int(raw.get("max_touch_points") or (5 if btype == "ios_safari" else 0)),
        "navigator_language": lang,
        "navigator_languages": langs,
        "accept_language": lang_full,
        "timezone_iana": str(raw.get("timezone") or raw.get("timezone_iana") or "").strip() or None,
        "send_client_hints": (family == "chrome"),
    }
    if family == "safari":
        profile["window_feature_flags"] = {"requestIdleCallback": 0}
    elif family == "chrome":
        profile["window_feature_flags"] = {"requestIdleCallback": 1}
        match = re.search(r"Chrome/(\d+)\.[\d.]+", ua)
        major = str(raw.get("chrome_major") or (match.group(1) if match else "") or impersonate.removeprefix("chrome") or "152")
        profile["chrome_major"] = major
        profile["chrome_full_version"] = f"{major}.0.0.0"
        if raw.get("sec_ch_ua"):
            profile["sec_ch_ua"] = str(raw["sec_ch_ua"])
        if raw.get("sec_ch_ua_platform"):
            profile["sec_ch_ua_platform"] = str(raw["sec_ch_ua_platform"])
        if raw.get("sec_ch_ua_mobile"):
            profile["sec_ch_ua_mobile"] = str(raw["sec_ch_ua_mobile"])
        if raw.get("ua_full_version_list") or raw.get("sec_ch_ua_full_version_list"):
            profile["sec_ch_ua_full_version_list"] = str(raw.get("ua_full_version_list") or raw.get("sec_ch_ua_full_version_list"))
        profile["sec_ch_ua_arch"] = _quoted_hint(raw.get("ua_arch") or raw.get("sec_ch_ua_arch"), '"x86"')
        profile["sec_ch_ua_bitness"] = _quoted_hint(raw.get("ua_bitness") or raw.get("sec_ch_ua_bitness"), '"64"')
        profile["sec_ch_ua_model"] = _quoted_hint(raw.get("ua_model") or raw.get("sec_ch_ua_model"), '""')
        profile["sec_ch_ua_platform_version"] = _quoted_hint(
            raw.get("ua_platform_version") or raw.get("sec_ch_ua_platform_version"), '"15.0.0"',
        )
    return {
        "device_id": device_id,
        "browser_profile": profile,
        "impersonate": impersonate,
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
    jar = getattr(getattr(old_transport, "cookies", None), "jar", None)
    if jar is None:
        return
    for cookie in list(jar):
        try:
            new_transport.cookies.set(
                cookie.name,
                cookie.value,
                domain=getattr(cookie, "domain", "") or "",
                path=getattr(cookie, "path", "/") or "/",
            )
        except Exception:
            continue


def sync_postprocess_session(session: Any, snapshot: dict | None) -> bool:
    """F1/F2：在 _session_info 前与后处理前将 Python BrowserSession 同步为同一注册设备画像。"""
    if session is None or not isinstance(snapshot, dict):
        return False
    marker = (str(snapshot.get("device_id") or "").strip(), str(snapshot.get("profile_driver") or ""))
    if getattr(session, "_synced_registration_snapshot_marker", None) == marker and marker[0]:
        return True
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

        session.device_id = identity["device_id"]
        session.browser_profile = deepcopy(identity["browser_profile"])
        session.chrome_identity = new_chrome

        if old_transport is not None and target_imp and getattr(old_transport, "impersonate", None) != target_imp:
            from core.network.wreq_transport import Session as WreqSession
            from config.browser import REQUEST_TIMEOUT

            new_transport = WreqSession(impersonate=target_imp)
            if getattr(session, "proxy", None):
                new_transport.proxies = {"http": session.proxy, "https": session.proxy}
            new_transport.timeout = getattr(old_transport, "timeout", None) or REQUEST_TIMEOUT
            _copy_transport_cookies(old_transport, new_transport)
            session.session = new_transport
            try:
                old_transport.close()
            except Exception:
                pass

        cookies = getattr(getattr(session, "session", None), "cookies", None)
        if cookies is not None and hasattr(cookies, "set"):
            for domain in ("chatgpt.com", "auth.openai.com", "sentinel.openai.com"):
                try:
                    cookies.set("oai-did", session.device_id, domain=domain, path="/")
                except Exception:
                    pass

        sync_headers = getattr(session, "sync_default_headers", None)
        if callable(sync_headers):
            sync_headers()
        session._synced_registration_snapshot_marker = marker
        return True
    except Exception as exc:
        logger.warning("同步注册后处理会话失败，保留原会话（type=%s）", type(exc).__name__)
        return False
