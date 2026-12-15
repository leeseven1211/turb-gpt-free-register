"""Roxy 注册完成检查点后的只读设备指纹采集与长期建档（方案 B）。"""
from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

_ROXY_READONLY_SCRIPT = """
return (function() {
  const nav = navigator || {};
  const scr = screen || {};
  let tz = "";
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
  let heap = 0;
  try { heap = (performance && performance.memory && performance.memory.jsHeapSizeLimit) || 0; } catch (e) {}
  let glVendor = "", glRenderer = "";
  try {
    const c = document.createElement("canvas");
    const gl = c.getContext("webgl") || c.getContext("experimental-webgl");
    if (gl) {
      const ext = gl.getExtension("WEBGL_debug_renderer_info");
      glVendor = (ext ? gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) : gl.getParameter(gl.VENDOR)) || "";
      glRenderer = (ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER)) || "";
    }
  } catch (e) {}
  let uad = {};
  try {
    if (nav.userAgentData) {
      uad = {
        platform: nav.userAgentData.platform || "",
        mobile: !!nav.userAgentData.mobile,
        brands: Array.isArray(nav.userAgentData.brands) ? nav.userAgentData.brands : []
      };
    }
  } catch (e) {}
  return {
    user_agent: nav.userAgent || "",
    navigator_platform: nav.platform || "",
    navigator_vendor: nav.vendor || "",
    navigator_language: nav.language || "",
    navigator_languages: Array.isArray(nav.languages) ? nav.languages.slice(0, 8) : [],
    hardware_concurrency: Number(nav.hardwareConcurrency) || 0,
    device_memory: Number(nav.deviceMemory) || 0,
    max_touch_points: Number(nav.maxTouchPoints) || 0,
    screen_width: Number(scr.width) || 0,
    screen_height: Number(scr.height) || 0,
    screen_avail_width: Number(scr.availWidth) || 0,
    screen_avail_height: Number(scr.availHeight) || 0,
    color_depth: Number(scr.colorDepth) || 24,
    outer_width: Number(window.outerWidth) || 0,
    outer_height: Number(window.outerHeight) || 0,
    viewport_width: Number(window.innerWidth) || 0,
    viewport_height: Number(window.innerHeight) || 0,
    device_pixel_ratio: Number(window.devicePixelRatio) || 1,
    timezone_iana: tz,
    js_heap_size_limit: Number(heap) || 0,
    webgl_vendor: String(glVendor || ""),
    webgl_renderer: String(glRenderer || ""),
    uad: uad
  };
})();
"""


def _read_oai_did(driver: Any, opened: Any) -> str:
    try:
        for cookie in list(driver.get_cookies() or []):
            if str(cookie.get("name") or "") == "oai-did" and str(cookie.get("value") or "").strip():
                return str(cookie["value"]).strip()
    except Exception:
        pass
    raw_data = (getattr(opened, "raw", None) or {}).get("data") or {}
    fallback = str(raw_data.get("oaiDid") or raw_data.get("deviceId") or "").strip()
    return fallback or f"roxy:{str(getattr(opened, 'profile_id', '') or '').strip()}"


def _format_brands(items: Any) -> str:
    if not isinstance(items, list):
        return ""
    parts = []
    for item in items:
        if isinstance(item, dict) and item.get("brand") and item.get("version") is not None:
            parts.append(f'"{item["brand"]}";v="{item["version"]}"')
    return ", ".join(parts)


def capture_roxy_device_profile(driver: Any, opened: Any) -> dict | None:
    """在已验证的页面会话上执行单次只读采集，不发起导航或额外网络请求，失败返回 None。"""
    if driver is None:
        return None
    try:
        device_id = _read_oai_did(driver, opened)
        if not device_id or device_id == "roxy:":
            return None
        facts = driver.execute_script(_ROXY_READONLY_SCRIPT) or {}
        if not isinstance(facts, dict) or not facts:
            return None
        ua = str(facts.get("user_agent") or "").strip()
        if not ua:
            return None
        raw_data = ((getattr(opened, "raw", None) or {}).get("data") or {})
        match = re.search(r"Chrome/(\d+)\.([\d.]+)", ua)
        major = match.group(1) if match else ""
        full_ver = f"{major}.{match.group(2)}" if match else ""
        plat = str(facts.get("navigator_platform") or "")
        uad = facts.get("uad") if isinstance(facts.get("uad"), dict) else {}
        uad_platform = str(uad.get("platform") or raw_data.get("os") or ("Windows" if "Windows" in ua or plat == "Win32" else "macOS"))
        device_os = "Windows" if "win" in uad_platform.lower() or "Windows" in ua or plat == "Win32" else "macOS"
        langs = [str(item) for item in (facts.get("navigator_languages") or []) if str(item or "").strip()]
        primary_lang = str(facts.get("navigator_language") or (langs[0] if langs else "") or "en-US").strip()
        impersonate = f"chrome{major}" if major else "chrome152"

        profile: dict[str, Any] = {
            "device_os": device_os,
            "browser_os": device_os,
            "browser_family": "chrome",
            "impersonate": impersonate,
            "user_agent": ua,
            "navigator_platform": plat or ("Win32" if device_os == "Windows" else "MacIntel"),
            "navigator_vendor": str(facts.get("navigator_vendor") or "Google Inc."),
            "user_agent_data_platform": uad_platform,
            "screen_width": int(facts.get("screen_width") or 1920),
            "screen_height": int(facts.get("screen_height") or 1080),
            "screen_avail_width": int(facts.get("screen_avail_width") or facts.get("screen_width") or 1920),
            "screen_avail_height": int(facts.get("screen_avail_height") or facts.get("screen_height") or 1040),
            "color_depth": int(facts.get("color_depth") or 24),
            "outer_width": int(facts.get("outer_width") or facts.get("screen_avail_width") or 1920),
            "outer_height": int(facts.get("outer_height") or facts.get("screen_avail_height") or 1040),
            "viewport_width": int(facts.get("viewport_width") or facts.get("outer_width") or 1920),
            "viewport_height": int(facts.get("viewport_height") or 900),
            "device_pixel_ratio": float(facts.get("device_pixel_ratio") or 1.0),
            "hardware_concurrency": int(facts.get("hardware_concurrency") or 8),
            "device_memory": float(facts.get("device_memory") or 8),
            "js_heap_size_limit": int(facts.get("js_heap_size_limit") or 4294967296),
            "max_touch_points": int(facts.get("max_touch_points") or 0),
            "navigator_language": primary_lang,
            "navigator_languages": langs or [primary_lang],
            "accept_language": f"{primary_lang},en-US;q=0.9,en;q=0.8" if primary_lang != "en-US" else "en-US,en;q=0.9",
            "send_client_hints": True,
        }
        if major:
            profile["chrome_major"] = major
            profile["chrome_full_version"] = full_ver or f"{major}.0.0.0"
        if facts.get("timezone_iana"):
            profile["timezone_iana"] = str(facts["timezone_iana"])
        if facts.get("webgl_vendor"):
            profile["webgl_vendor"] = str(facts["webgl_vendor"])
        if facts.get("webgl_renderer"):
            profile["webgl_renderer"] = str(facts["webgl_renderer"])
        if brands := _format_brands(uad.get("brands")):
            profile["sec_ch_ua"] = brands
        if full_list := _format_brands(uad.get("fullVersionList")):
            profile["sec_ch_ua_full_version_list"] = full_list
        if uad_platform:
            profile["sec_ch_ua_platform"] = f'"{uad_platform}"'
        if uad.get("platformVersion"):
            profile["sec_ch_ua_platform_version"] = f'"{uad["platformVersion"]}"'
        if uad.get("architecture"):
            profile["sec_ch_ua_arch"] = f'"{uad["architecture"]}"'
        if uad.get("bitness"):
            profile["sec_ch_ua_bitness"] = f'"{uad["bitness"]}"'
        if "mobile" in uad:
            profile["sec_ch_ua_mobile"] = "?1" if uad.get("mobile") else "?0"
        return {"device_id": device_id, "browser_profile": profile, "impersonate": impersonate}
    except Exception as exc:
        logger.warning("[Roxy注册] 设备档案只读采集失败（type=%s）", type(exc).__name__)
        return None


def persist_roxy_registration_device_profile(
    account_id: int,
    email: str,
    driver: Any,
    opened: Any,
    *,
    registration_driver: str = "roxy",
) -> bool:
    """在核心注册检查点唯一位置落库 Roxy 设备档案（幂等、容错，不影响主流程）。"""
    if getattr(opened, "_device_profile_persisted", False):
        return True
    try:
        captured = capture_roxy_device_profile(driver, opened)
        if captured is None:
            return False
        from core.registration.device_profile_capture import classify_registration_origin
        from core.storage.accounts import device_profiles

        snapshot = getattr(opened, "device_capture_snapshot", None)
        origin = classify_registration_origin(snapshot, driver_name=registration_driver)
        saved = bool(device_profiles.save_profile(
            int(account_id), str(email or ""), captured, origin=origin, overwrite=False,
        ))
        opened._device_profile_persisted = True
        return saved
    except Exception as exc:
        logger.warning("[Roxy注册] 设备档案保存失败（type=%s）", type(exc).__name__)
        return False
