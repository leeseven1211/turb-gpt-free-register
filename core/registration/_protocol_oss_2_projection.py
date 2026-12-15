"""protocol_oss_2 设备快照严格投影（不捏造缺失硬件事实）。"""
from __future__ import annotations

import math
import re
from typing import Any


def _positive_finite(value: Any) -> bool:
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def _parse_screen_dims(raw: dict[str, Any]) -> tuple[int, int] | None:
    sw = raw.get("screen_width")
    sh = raw.get("screen_height")
    if _positive_finite(sw) and _positive_finite(sh):
        return int(sw), int(sh)
    if sw is not None or sh is not None:
        return None
    screen_str = str(raw.get("screen") or "").strip().lower()
    if "x" in screen_str:
        left, right = screen_str.split("x", 1)
        if left.isdigit() and right.isdigit() and int(left) > 0 and int(right) > 0:
            return int(left), int(right)
    return None


def _quoted_hint(value: Any, default: str) -> str:
    text = str(value if value is not None else "").strip()
    if not text:
        return default
    if len(text) >= 2 and text.startswith('"') and text.endswith('"'):
        return text
    escaped = text.replace('"', '\\"')
    return f'"{escaped}"'


def _infer_browser_type(raw: dict[str, Any], impersonate: str, ua: str) -> str:
    btype = str(raw.get("browser_type") or "").strip().lower()
    if btype:
        return btype
    family = str(raw.get("browser_family") or "").strip().lower()
    if family == "firefox" or impersonate.startswith("firefox") or "Firefox/" in ua:
        return "firefox"
    if family == "safari" or "safari" in impersonate or ("Safari/" in ua and "Chrome/" not in ua):
        return "ios_safari" if ("iPhone" in ua or "ios" in impersonate) else "mac_safari"
    return "chrome"


def _project_protocol_oss_2_snapshot(snapshot: dict) -> dict | None:
    """F2：从纯净 device_snapshot['raw_payload'] 投影设备档案；缺失必填硬件事实时返回 None。"""
    device_id = str(snapshot.get("device_id") or "").strip()
    raw = snapshot.get("raw_payload")
    if not device_id or not isinstance(raw, dict) or not raw:
        return None

    ua = str(raw.get("user_agent") or "").strip()
    raw_imp = str(raw.get("impersonate") or snapshot.get("emulation") or "").strip()
    impersonate = raw_imp.removeprefix("Profile.").removeprefix("Emulation.").lower()
    dims = _parse_screen_dims(raw)
    dpr = raw.get("device_pixel_ratio")
    raw_cores = raw.get("hardware_concurrency")
    if not ua or not impersonate or dims is None or not _positive_finite(dpr) or not _positive_finite(raw_cores):
        return None

    sw, sh = dims
    cores = int(raw_cores)
    btype = _infer_browser_type(raw, impersonate, ua)
    is_safari = btype in {"mac_safari", "ios_safari"}
    is_firefox = btype == "firefox"
    family = "safari" if is_safari else "firefox" if is_firefox else "chrome"

    raw_mem = raw.get("device_memory")
    if family == "chrome":
        if not _positive_finite(raw_mem):
            return None
        mem: int | float = raw_mem
    elif raw_mem is None:
        # Safari/Firefox 原生不暴露 navigator.deviceMemory，仅补与统一校验契约兼容的静态兼容值。
        mem = 8
    elif _positive_finite(raw_mem):
        mem = raw_mem
    else:
        return None

    raw_heap = raw.get("js_heap_size_limit")
    if raw_heap is None:
        # protocol_oss_2 上游静态指纹不生成 jsHeapSizeLimit，沿用同口径 V8 4GB 兼容常量。
        heap = 4294967296
    elif _positive_finite(raw_heap):
        heap = int(raw_heap)
    else:
        return None

    viewport = raw.get("viewport") if isinstance(raw.get("viewport"), dict) else {}
    vw = int(viewport.get("width") or raw.get("viewport_width") or sw)
    vh = int(viewport.get("height") or raw.get("viewport_height") or max(0, sh - 87))
    lang = str(raw.get("lang") or raw.get("navigator_language") or raw.get("locale") or "en-US").strip()
    lang_full = str(raw.get("lang_full") or raw.get("accept_language") or f"{lang},en;q=0.9").strip()
    langs = list(raw.get("languages") or [])
    if not langs:
        langs = [part.split(";", 1)[0].strip() for part in lang_full.split(",") if part.split(";", 1)[0].strip()] or [lang]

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
