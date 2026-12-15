"""Roxy 注册完成检查点后的只读设备指纹采集与长期建档（严格观测，不补默认值）。"""
from __future__ import annotations

import logging
import math
import re
from typing import Any

logger = logging.getLogger(__name__)
_REQUIRED_NUMERIC = (
    "screen_width",
    "screen_height",
    "device_pixel_ratio",
    "hardware_concurrency",
    "device_memory",
    "js_heap_size_limit",
)
_OPTIONAL_POSITIVE_INTS = (
    "screen_avail_width",
    "screen_avail_height",
    "color_depth",
    "outer_width",
    "outer_height",
    "viewport_width",
    "viewport_height",
)
_TRUSTED_COOKIE_HOSTS = ("chatgpt.com", "auth.openai.com", "sentinel.openai.com", "openai.com")

_ROXY_READONLY_SCRIPT = """
return (function() {
  const nav = navigator || {};
  const scr = screen || {};
  const win = window || {};
  const num = (v) => (typeof v === "number" && Number.isFinite(v) ? v : null);
  let tz = "";
  try { tz = Intl.DateTimeFormat().resolvedOptions().timeZone || ""; } catch (e) {}
  let heap = null;
  try { heap = performance && performance.memory ? num(performance.memory.jsHeapSizeLimit) : null; } catch (e) {}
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
        mobile: typeof nav.userAgentData.mobile === "boolean" ? nav.userAgentData.mobile : null,
        brands: Array.isArray(nav.userAgentData.brands) ? nav.userAgentData.brands : []
      };
    }
  } catch (e) {}
  return {
    user_agent: nav.userAgent || "",
    navigator_platform: nav.platform || "",
    navigator_vendor: typeof nav.vendor === "string" ? nav.vendor : "",
    navigator_language: nav.language || "",
    navigator_languages: Array.isArray(nav.languages) ? nav.languages.slice(0, 8) : [],
    hardware_concurrency: num(nav.hardwareConcurrency),
    device_memory: num(nav.deviceMemory),
    max_touch_points: num(nav.maxTouchPoints),
    screen_width: num(scr.width),
    screen_height: num(scr.height),
    screen_avail_width: num(scr.availWidth),
    screen_avail_height: num(scr.availHeight),
    color_depth: num(scr.colorDepth),
    outer_width: num(win.outerWidth),
    outer_height: num(win.outerHeight),
    viewport_width: num(win.innerWidth),
    viewport_height: num(win.innerHeight),
    device_pixel_ratio: num(win.devicePixelRatio),
    timezone_iana: tz,
    js_heap_size_limit: heap,
    webgl_vendor: String(glVendor || ""),
    webgl_renderer: String(glRenderer || ""),
    uad: uad
  };
})();
"""


def _positive_finite(value: Any) -> bool:
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False


def _non_negative_int(value: Any) -> int | None:
    try:
        if type(value) in (int, float) and math.isfinite(value) and value >= 0:
            return int(value)
    except OverflowError:
        return None
    return None


def _read_oai_did(driver: Any) -> str:
    """只接受来自可信 OpenAI 服务域的真实 oai-did Cookie；拒绝外部域或无域标识。"""
    try:
        cookies = list(driver.get_cookies() or [])
    except Exception:
        return ""
    by_host: dict[str, str] = {}
    for cookie in cookies:
        if not isinstance(cookie, dict) or str(cookie.get("name") or "") != "oai-did":
            continue
        value = str(cookie.get("value") or "").strip()
        if not value:
            continue
        domain = str(cookie.get("domain") or "").strip().lower().lstrip(".")
        if domain in _TRUSTED_COOKIE_HOSTS and domain not in by_host:
            by_host[domain] = value
    for host in _TRUSTED_COOKIE_HOSTS:
        if host in by_host:
            return by_host[host]
    return ""


def _format_brands(items: Any) -> str:
    if not isinstance(items, list):
        return ""
    parts = []
    for item in items:
        if isinstance(item, dict) and item.get("brand") and item.get("version") is not None:
            parts.append(f'"{item["brand"]}";v="{item["version"]}"')
    return ", ".join(parts)


def _detect_observed_os(ua: str, plat: str, uad_platform: str) -> str | None:
    hints: list[str] = []
    if uad_platform:
        low = uad_platform.lower()
        if low in {"windows", "win32"}:
            hints.append("Windows")
        elif low in {"macos", "mac", "darwin"}:
            hints.append("macOS")
        else:
            return None
    if plat in {"Win32", "Win64", "Windows"}:
        hints.append("Windows")
    elif plat in {"MacIntel", "MacPPC", "Mac68K"}:
        hints.append("macOS")
    else:
        return None
    if "Windows NT" in ua:
        hints.append("Windows")
    elif "Macintosh" in ua or "Mac OS X" in ua:
        hints.append("macOS")
    else:
        return None
    if len(set(hints)) != 1:
        return None
    return hints[0]


def capture_roxy_device_profile(driver: Any, opened: Any = None) -> dict | None:
    """在已验证的页面会话上执行单次只读采集；任一必填观测缺失时返回 None。"""
    del opened
    if driver is None:
        return None
    try:
        device_id = _read_oai_did(driver)
        if not device_id:
            logger.warning("[Roxy注册] 缺少真实 oai-did Cookie 观测，放弃建档")
            return None
        facts = driver.execute_script(_ROXY_READONLY_SCRIPT) or {}
        if not isinstance(facts, dict) or not facts:
            return None

        ua = str(facts.get("user_agent") or "").strip()
        match = re.search(r"Chrome/(\d+)\.([\d.]+)", ua)
        plat = str(facts.get("navigator_platform") or "").strip()
        uad = facts.get("uad") if isinstance(facts.get("uad"), dict) else {}
        uad_platform = str(uad.get("platform") or "").strip()
        device_os = _detect_observed_os(ua, plat, uad_platform) if (ua and match and plat) else None
        if not ua or not match or not plat or device_os is None:
            logger.warning("[Roxy注册] 浏览器核心标识观测缺失或矛盾，放弃建档")
            return None

        missing = [field for field in _REQUIRED_NUMERIC if not _positive_finite(facts.get(field))]
        if missing:
            logger.warning("[Roxy注册] 设备指纹观测不完整，放弃建档（missing=%s）", ",".join(missing))
            return None

        major = match.group(1)
        full_ver = f"{major}.{match.group(2)}"
        impersonate = f"chrome{major}"
        raw_mem = facts["device_memory"]
        profile: dict[str, Any] = {
            "device_os": device_os,
            "browser_os": device_os,
            "browser_family": "chrome",
            "impersonate": impersonate,
            "user_agent": ua,
            "chrome_major": major,
            "chrome_full_version": full_ver,
            "navigator_platform": plat,
            "screen_width": int(facts["screen_width"]),
            "screen_height": int(facts["screen_height"]),
            "device_pixel_ratio": float(facts["device_pixel_ratio"]),
            "hardware_concurrency": int(facts["hardware_concurrency"]),
            "device_memory": int(raw_mem) if isinstance(raw_mem, float) and raw_mem.is_integer() else raw_mem,
            "js_heap_size_limit": int(facts["js_heap_size_limit"]),
            "send_client_hints": True,
        }
        for key in _OPTIONAL_POSITIVE_INTS:
            if _positive_finite(facts.get(key)):
                profile[key] = int(facts[key])
        touch_points = _non_negative_int(facts.get("max_touch_points"))
        if touch_points is not None:
            profile["max_touch_points"] = touch_points
        vendor = str(facts.get("navigator_vendor") or "").strip()
        if vendor:
            profile["navigator_vendor"] = vendor
        if uad_platform:
            profile["user_agent_data_platform"] = uad_platform
            profile["sec_ch_ua_platform"] = f'"{uad_platform}"'
        langs = [str(item).strip() for item in (facts.get("navigator_languages") or []) if isinstance(item, str) and item.strip()]
        if langs:
            profile["navigator_languages"] = langs
        primary_lang = str(facts.get("navigator_language") or "").strip()
        if primary_lang:
            profile["navigator_language"] = primary_lang
            profile["accept_language"] = (
                f"{primary_lang},en-US;q=0.9,en;q=0.8" if primary_lang != "en-US" else "en-US,en;q=0.9"
            )
        if tz := str(facts.get("timezone_iana") or "").strip():
            profile["timezone_iana"] = tz
        if gl_vendor := str(facts.get("webgl_vendor") or "").strip():
            profile["webgl_vendor"] = gl_vendor
        if gl_renderer := str(facts.get("webgl_renderer") or "").strip():
            profile["webgl_renderer"] = gl_renderer
        if brands := _format_brands(uad.get("brands")):
            profile["sec_ch_ua"] = brands
        if full_list := _format_brands(uad.get("fullVersionList")):
            profile["sec_ch_ua_full_version_list"] = full_list
        if uad.get("platformVersion"):
            profile["sec_ch_ua_platform_version"] = f'"{uad["platformVersion"]}"'
        if uad.get("architecture"):
            profile["sec_ch_ua_arch"] = f'"{uad["architecture"]}"'
        if uad.get("bitness"):
            profile["sec_ch_ua_bitness"] = f'"{uad["bitness"]}"'
        if isinstance(uad.get("mobile"), bool):
            profile["sec_ch_ua_mobile"] = "?1" if uad["mobile"] else "?0"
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
