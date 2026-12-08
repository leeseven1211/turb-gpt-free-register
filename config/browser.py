# -*- coding: utf-8 -*-
"""
浏览器指纹与 HTTP 客户端配置。

这里集中维护同一个“浏览器环境画像”，供三层同时使用：
1. wreq TLS / HTTP2 指纹与 HTTP 头；
2. Python 端生成 Sentinel 初始 p；
3. Node VM 端运行 sdk.js。

原则：同一 BrowserSession 内稳定，不同 BrowserSession 可自然分散；协议头、JS
navigator/screen/timezone/client hints 不能互相打架。
"""
from __future__ import annotations

from config.env_loader import apply_env_overrides
from config.schema import schema_default

import random
import re
from datetime import datetime
from zoneinfo import ZoneInfo


def _latest_chrome_major(default: str = "152") -> str:
    """兼容旧模块导入；默认对齐当前 wreq 支持的主流 Chrome 152 画像。"""
    return default


CHROME_MAJOR = "152"
CHROME_FULL_VERSION = "152.0.0.0"

SAFARI_VERSION = ""
SAFARI_WEBKIT_VERSION = "537.36"
MAC_OS_UA_VERSION = "10_15_7"

# ---------- wreq 模拟浏览器 ----------
# 统一基于 wreq.Emulation 提供 Chrome 152 TLS / HTTP2 与头信息一致的协议画像。
IMPERSONATE = "chrome152"


def format_chromium_sec_ch_ua(major: str) -> str:
    """生成与真实 Chrome（Chromium -> Not?A_Brand -> Google Chrome）一致的低熵头。"""
    return (
        f'"Chromium";v="{major}", "Not?A_Brand";v="24", '
        f'"Google Chrome";v="{major}"'
    )


def format_chromium_sec_ch_ua_full_version_list(full_version: str) -> str:
    """生成与真实 Chrome 一致的高熵完整版本头。"""
    return (
        f'"Chromium";v="{full_version}", "Not?A_Brand";v="24.0.0.0", '
        f'"Google Chrome";v="{full_version}"'
    )


def resolve_impersonate(value: str | None = None) -> str:
    """把配置中的 TLS 画像解析为当前 wreq 运行时真正支持的值。

    设备画像或环境变量可能指定较新或历史 Chrome 版本号；在发请求前
    通过 wreq_transport 解析为当前 wreq 内置且自洽的 Emulation 档位。
    """
    configured = str(value or IMPERSONATE).strip()
    try:
        from core.network.wreq_transport import resolve_impersonate_name

        return resolve_impersonate_name(configured)
    except Exception:
        # 配置模块不能因可选 HTTP 客户端探测失败而阻塞整个应用启动；
        # 真实请求仍会保留原配置并由上层记录明确错误。
        return configured


def resolve_chrome_identity(value: str | None = None) -> dict[str, str]:
    """解析 Protocol 会话实际使用的 Chrome TLS 与公开版本字段。"""
    impersonate = resolve_impersonate(value)
    match = re.fullmatch(r"chrome(\d+)[a-z]?", impersonate)
    major = match.group(1) if match else CHROME_MAJOR
    full_version = f"{major}.0.0.0"
    return {
        "impersonate": impersonate,
        "major": major,
        "full_version": full_version,
        "user_agent": (
            f"Mozilla/5.0 (Macintosh; Intel Mac OS X {MAC_OS_UA_VERSION}) "
            f"AppleWebKit/{SAFARI_WEBKIT_VERSION} (KHTML, like Gecko) "
            f"Chrome/{full_version} Safari/{SAFARI_WEBKIT_VERSION}"
        ),
        "sec_ch_ua": format_chromium_sec_ch_ua(major),
        "sec_ch_ua_full_version_list": format_chromium_sec_ch_ua_full_version_list(full_version),
    }

# ---------- 桌面 Chrome 画像 ----------
BROWSER_FAMILY = "chrome"
BROWSER_OS = "macOS"
# OS 相关字段必须和 UA / Client Hints / JS navigator 三方一致。
NAVIGATOR_PLATFORM = "MacIntel"
NAVIGATOR_VENDOR = "Google Inc."
USER_AGENT_DATA_PLATFORM = "macOS"
USER_AGENT = (
    f"Mozilla/5.0 (Macintosh; Intel Mac OS X {MAC_OS_UA_VERSION}) "
    f"AppleWebKit/{SAFARI_WEBKIT_VERSION} (KHTML, like Gecko) "
    f"Chrome/{CHROME_FULL_VERSION} Safari/{SAFARI_WEBKIT_VERSION}"
)

SEC_CH_UA = format_chromium_sec_ch_ua(CHROME_MAJOR)
SEC_CH_UA_FULL_VERSION_LIST = format_chromium_sec_ch_ua_full_version_list(CHROME_FULL_VERSION)
SEC_CH_UA_PLATFORM = '"macOS"'
SEC_CH_UA_PLATFORM_VERSION = '"15.7.0"'
SEC_CH_UA_MOBILE = "?0"
SEC_CH_UA_ARCH = '"arm"'
SEC_CH_UA_BITNESS = '"64"'
SEC_CH_UA_MODEL = '""'
SEND_CLIENT_HINTS = True
SEND_HIGH_ENTROPY_CLIENT_HINTS = False

# ---------- 语言 / 时区 ----------
BROWSER_LOCALE_PROFILE = schema_default("BROWSER_LOCALE_PROFILE")
AUTO_BROWSER_LOCALE_FROM_IP = schema_default("AUTO_BROWSER_LOCALE_FROM_IP")
IP_GEO_TIMEOUT = schema_default("IP_GEO_TIMEOUT")
IP_GEO_ENDPOINTS = [
    "https://ipinfo.io/json",
    "https://ipapi.co/json",
    "https://ipwho.is/",
]

# 代理出口质量诊断：默认不拦截，只在手动开启时拒绝云厂商/DC ASN。
# 用户可能明确使用固定云出口复现实验抓包，因此默认 False。
REJECT_CLOUD_PROXY = False
CLOUD_PROXY_ORG_KEYWORDS = [
    "amazon", "aws", "google cloud", "google llc", "microsoft", "azure",
    "digitalocean", "linode", "akamai", "ovh", "hetzner", "oracle",
    "tencent", "alibaba", "aliyun", "huawei cloud", "vultr", "contabo",
    "data center", "datacenter", "hosting", "host", "server", "cloud",
]

# ---------- Roxy/Cloak 本地浏览器省流量模式 ----------
# Roxy 注册在完整会话保存后收口到轻量同源页面；浏览器 2FA 按需恢复资源。
BROWSER_DATA_SAVER_MODE = schema_default("BROWSER_DATA_SAVER_MODE")
BROWSER_DATA_SAVER_AUTH_FLOWS = schema_default("BROWSER_DATA_SAVER_AUTH_FLOWS")
BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES = schema_default("BROWSER_DATA_SAVER_BLOCKED_RESOURCE_TYPES")
BROWSER_DATA_SAVER_BLOCKED_URL_PATTERNS = schema_default("BROWSER_DATA_SAVER_BLOCKED_URL_PATTERNS")
BROWSER_PUBLIC_ASSET_CACHE_MODE = schema_default("BROWSER_PUBLIC_ASSET_CACHE_MODE")
BROWSER_PUBLIC_ASSET_CACHE_MAX_MB = schema_default("BROWSER_PUBLIC_ASSET_CACHE_MAX_MB")
BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS = schema_default("BROWSER_DATA_SAVER_BLOCKED_PROXY_HOSTS")
BROWSER_TRAFFIC_DETAIL_LOG = schema_default("BROWSER_TRAFFIC_DETAIL_LOG")
BROWSER_TRAFFIC_DETAIL_MAX_ENTRIES = schema_default("BROWSER_TRAFFIC_DETAIL_MAX_ENTRIES")
BROWSER_JS_COVERAGE_LOG = schema_default("BROWSER_JS_COVERAGE_LOG")
BROWSER_JS_COVERAGE_MAX_ENTRIES = schema_default("BROWSER_JS_COVERAGE_MAX_ENTRIES")

COUNTRY_LOCALE_PROFILE_MAP = {
    "JP": "jp", "CN": "cn", "HK": "hk", "TW": "tw", "US": "us", "CA": "us",
    "SG": "sg", "VN": "vn", "GB": "gb", "AU": "gb", "DE": "de", "FR": "fr", "NL": "nl",
}

BROWSER_LOCALE_PROFILES = {
    "jp": {"navigator_language": "ja-JP", "navigator_languages": ["ja-JP"], "accept_language": "ja-JP,ja;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Tokyo", "timezone_offset_minutes": 9 * 60, "timezone_name": "Japan Standard Time"},
    "cn": {"navigator_language": "zh-CN", "navigator_languages": ["zh-CN"], "accept_language": "zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Shanghai", "timezone_offset_minutes": 8 * 60, "timezone_name": "China Standard Time"},
    "us": {"navigator_language": "en-US", "navigator_languages": ["en-US"], "accept_language": "en-US,en;q=0.9", "timezone_iana": "America/Los_Angeles", "timezone_offset_minutes": -7 * 60, "timezone_name": "Pacific Daylight Time"},
    "sg": {"navigator_language": "en-SG", "navigator_languages": ["en-SG"], "accept_language": "en-SG,en-US;q=0.9,en;q=0.8", "timezone_iana": "Asia/Singapore", "timezone_offset_minutes": 8 * 60, "timezone_name": "Singapore Standard Time"},
    "vn": {"navigator_language": "vi-VN", "navigator_languages": ["vi-VN"], "accept_language": "vi-VN,vi;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Ho_Chi_Minh", "timezone_offset_minutes": 7 * 60, "timezone_name": "Indochina Time"},
    "hk": {"navigator_language": "zh-HK", "navigator_languages": ["zh-HK"], "accept_language": "zh-HK,zh-TW;q=0.9,zh;q=0.8,en-US;q=0.7,en;q=0.6", "timezone_iana": "Asia/Hong_Kong", "timezone_offset_minutes": 8 * 60, "timezone_name": "Hong Kong Standard Time"},
    "tw": {"navigator_language": "zh-TW", "navigator_languages": ["zh-TW"], "accept_language": "zh-TW,zh;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Asia/Taipei", "timezone_offset_minutes": 8 * 60, "timezone_name": "Taipei Standard Time"},
    "gb": {"navigator_language": "en-GB", "navigator_languages": ["en-GB"], "accept_language": "en-GB,en-US;q=0.9,en;q=0.8", "timezone_iana": "Europe/London", "timezone_offset_minutes": 1 * 60, "timezone_name": "British Summer Time"},
    "de": {"navigator_language": "de-DE", "navigator_languages": ["de-DE"], "accept_language": "de-DE,de;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Europe/Berlin", "timezone_offset_minutes": 2 * 60, "timezone_name": "Central European Summer Time"},
    "fr": {"navigator_language": "fr-FR", "navigator_languages": ["fr-FR"], "accept_language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Europe/Paris", "timezone_offset_minutes": 2 * 60, "timezone_name": "Central European Summer Time"},
    "nl": {"navigator_language": "nl-NL", "navigator_languages": ["nl-NL"], "accept_language": "nl-NL,nl;q=0.9,en-US;q=0.8,en;q=0.7", "timezone_iana": "Europe/Amsterdam", "timezone_offset_minutes": 2 * 60, "timezone_name": "Central European Summer Time"},
}

_TIMEZONE_NAMES_BY_IANA = {
    "Asia/Tokyo": ("Japan Standard Time", "Japan Standard Time"),
    "Asia/Shanghai": ("China Standard Time", "China Standard Time"),
    "Asia/Singapore": ("Singapore Standard Time", "Singapore Standard Time"),
    "Asia/Ho_Chi_Minh": ("Indochina Time", "Indochina Time"),
    "Asia/Hong_Kong": ("Hong Kong Standard Time", "Hong Kong Standard Time"),
    "Asia/Taipei": ("Taipei Standard Time", "Taipei Standard Time"),
    "America/Los_Angeles": ("Pacific Standard Time", "Pacific Daylight Time"),
    "America/New_York": ("Eastern Standard Time", "Eastern Daylight Time"),
    "America/Chicago": ("Central Standard Time", "Central Daylight Time"),
    "America/Denver": ("Mountain Standard Time", "Mountain Daylight Time"),
    "America/Toronto": ("Eastern Standard Time", "Eastern Daylight Time"),
    "America/Vancouver": ("Pacific Standard Time", "Pacific Daylight Time"),
    "Europe/London": ("Greenwich Mean Time", "British Summer Time"),
    "Europe/Berlin": ("Central European Standard Time", "Central European Summer Time"),
    "Europe/Paris": ("Central European Standard Time", "Central European Summer Time"),
    "Europe/Amsterdam": ("Central European Standard Time", "Central European Summer Time"),
    "Australia/Sydney": ("Australian Eastern Standard Time", "Australian Eastern Daylight Time"),
    "UTC": ("Coordinated Universal Time", "Coordinated Universal Time"),
}


def _resolve_timezone_facts(
    tz_name: str,
    default_offset: int,
    default_name: str = "",
    *,
    now: datetime | None = None,
) -> tuple[int, str]:
    """按 IANA 时区与当前季节解析真实 UTC 偏移与标准时/夏令时英文全称。"""
    resolved_offset = int(default_offset)
    resolved_name = str(default_name or "")
    is_dst = False
    try:
        zone = ZoneInfo(tz_name)
        current = now.astimezone(zone) if now is not None else datetime.now(zone)
        offset = current.utcoffset()
        if offset is not None:
            resolved_offset = int(offset.total_seconds() // 60)
        dst = current.dst()
        is_dst = bool(dst and dst.total_seconds() != 0)
    except Exception:
        # 时区库缺失或非法 IANA 名称时退回配置默认值。
        pair = _TIMEZONE_NAMES_BY_IANA.get(tz_name)
        return resolved_offset, (pair[0] if pair else resolved_name)

    pair = _TIMEZONE_NAMES_BY_IANA.get(tz_name)
    if pair is not None:
        return resolved_offset, pair[1] if is_dst else pair[0]
    if not is_dst and resolved_name:
        if "Daylight Time" in resolved_name:
            resolved_name = resolved_name.replace("Daylight Time", "Standard Time")
        elif resolved_name == "British Summer Time":
            resolved_name = "Greenwich Mean Time"
        elif "Summer Time" in resolved_name:
            resolved_name = resolved_name.replace("Summer Time", "Standard Time")
    return resolved_offset, resolved_name


TIMEZONE_NAME_BY_IANA = {
    tz: _resolve_timezone_facts(tz, 0, names[0])[1]
    for tz, names in _TIMEZONE_NAMES_BY_IANA.items()
}


def _offset_minutes_for_timezone(tz_name: str, default: int, *, now: datetime | None = None) -> int:
    offset, _ = _resolve_timezone_facts(tz_name, default, now=now)
    return offset


def _locale_profile_key_from_geo(geo: dict | None) -> str:
    if not geo or not AUTO_BROWSER_LOCALE_FROM_IP:
        return BROWSER_LOCALE_PROFILE
    country = str(geo.get("country") or geo.get("country_code") or "").upper()
    return COUNTRY_LOCALE_PROFILE_MAP.get(country, BROWSER_LOCALE_PROFILE)


def _build_locale_from_geo(geo: dict | None, *, now: datetime | None = None) -> dict:
    key = _locale_profile_key_from_geo(geo)
    locale = dict(BROWSER_LOCALE_PROFILES.get(key, BROWSER_LOCALE_PROFILES[BROWSER_LOCALE_PROFILE]))
    if geo and AUTO_BROWSER_LOCALE_FROM_IP:
        tz = str(geo.get("timezone") or "").strip()
        if tz:
            locale["timezone_iana"] = tz
    offset, tz_display_name = _resolve_timezone_facts(
        str(locale.get("timezone_iana") or ""),
        int(locale.get("timezone_offset_minutes", 0)),
        str(locale.get("timezone_name") or ""),
        now=now,
    )
    locale["timezone_offset_minutes"] = offset
    locale["timezone_name"] = tz_display_name
    locale["locale_profile"] = key
    return locale


_LOCALE = _build_locale_from_geo(None)
NAVIGATOR_LANGUAGE = _LOCALE["navigator_language"]
NAVIGATOR_LANGUAGES = list(_LOCALE["navigator_languages"])
ACCEPT_LANGUAGE = _LOCALE["accept_language"]
TIMEZONE_IANA = _LOCALE["timezone_iana"]
TIMEZONE_OFFSET_MINUTES = int(_LOCALE["timezone_offset_minutes"])
TIMEZONE_NAME = _LOCALE["timezone_name"]

# ---------- Sentinel / JS VM 环境 ----------
SCREEN_WIDTH = 1680
SCREEN_HEIGHT = 1050
HARDWARE_CONCURRENCY = 6
JS_HEAP_SIZE_LIMIT = 4395630592
DEVICE_MEMORY = 8

# 这些列表必须与 sentinel/sentinel-runner.js 的 createBrowserContext 保持一致。
NAVIGATOR_PROTO_SAMPLES = [
    "createAuctionNonce−function createAuctionNonce() { [native code] }",
    "clearOriginJoinedAdInterestGroups−function clearOriginJoinedAdInterestGroups() { [native code] }",
    "updateAdInterestGroups−function updateAdInterestGroups() { [native code] }",
    "canLoadAdAuctionFencedFrame−function canLoadAdAuctionFencedFrame() { [native code] }",
    "gpu−[object GPU]",
    "getBattery−function getBattery() { [native code] }",
    "getGamepads−function getGamepads() { [native code] }",
    "javaEnabled−function javaEnabled() { [native code] }",
    "sendBeacon−function sendBeacon() { [native code] }",
    "vibrate−function vibrate() { [native code] }",
    "login−[object NavigatorLogin]",
]
DOCUMENT_KEY_SAMPLES = [
    "currentScript", "scripts", "cookie", "URL", "documentURI", "referrer",
    "title", "characterSet", "charset", "compatMode", "contentType", "readyState",
    "visibilityState", "hidden", "hasFocus", "documentElement", "body",
    "addEventListener", "removeEventListener", "querySelector", "querySelectorAll",
    "getElementById", "getElementsByTagName", "createElement",
]
WINDOW_KEY_SAMPLES = [
    "window", "self", "top", "parent", "frames", "navigator", "screen", "location",
    "localStorage", "sessionStorage", "history", "innerWidth", "innerHeight",
    "outerWidth", "outerHeight", "devicePixelRatio", "chrome", "performance", "crypto",
    "TextEncoder", "URL", "URLSearchParams", "AbortController",
    "locationbar", "scrollX", "scrollY", "ondevicemotion",
    "requestAnimationFrame", "queueMicrotask", "onfocus", "onblur", "onpageshow",
]

SCRIPT_SRC_SAMPLES = [
    "https://accounts.google.com/gsi/client",
    "https://chatgpt.com/cdn-cgi/challenge-platform/scripts/jsd/api.js?onload=jsdOnload",
    "https://sentinel.openai.com/sentinel/20260810913b/sdk.js",
]

WINDOW_FEATURE_FLAGS = {
    "ai": 0,
    "InstallTrigger": 0,
    "cache": 0,
    "data": 0,
    "solana": 0,
    "dump": 0,
    # HAR 样本 p[24] 为 0；默认不暴露，必要时由画像开关启用。
    "requestIdleCallback": 0,
}

# ---------- HTTP 超时 ----------
REQUEST_TIMEOUT = 30

# HAR 参考画像：由历史 Reqorder HAR 解码 p[0]/p[2]/p[16] 得出；原始抓包不入库。
HAR_CAPTURE_BASE_PROFILE = {"screen_width": 1680, "screen_height": 1050, "hardware_concurrency": 6, "device_memory": 8, "js_heap_size_limit": 4395630592, "device_pixel_ratio": 2}

# 常见 macOS Chrome 桌面画像池。同一 session 内保持不变；不同 session 随机分散。
# HAR_CAPTURE_BASE_PROFILE 只是候选之一，不全局固定。
BROWSER_PROFILE_POOL = [
    HAR_CAPTURE_BASE_PROFILE,
    {"screen_width": 1440, "screen_height": 900,  "hardware_concurrency": 8,  "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
    {"screen_width": 1512, "screen_height": 982,  "hardware_concurrency": 8,  "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
    {"screen_width": 1680, "screen_height": 1050, "hardware_concurrency": 8,  "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
    {"screen_width": 1728, "screen_height": 1117, "hardware_concurrency": 10, "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
    {"screen_width": 1800, "screen_height": 1169, "hardware_concurrency": 10, "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
    {"screen_width": 2056, "screen_height": 1329, "hardware_concurrency": 12, "device_memory": 8, "js_heap_size_limit": 4294967296, "device_pixel_ratio": 2},
]


def build_browser_environment(
    geo: dict | None = None,
    base_profile: dict | None = None,
    *,
    chrome_identity: dict[str, str] | None = None,
) -> dict:
    """构建完整浏览器环境画像，作为所有指纹字段的单一数据源。"""
    locale = _build_locale_from_geo(geo)
    profile = dict(base_profile or random.choice(BROWSER_PROFILE_POOL))
    chrome = dict(chrome_identity or {})
    # 复用别的驱动（如 rust/Windows）留下的设备画像时，整套 OS 相关字段必须跟着画像走，
    # 否则会出现“Windows 的 UA + macOS 的 client hints”这种一眼假的组合。
    device_os = str(profile.get("device_os") or profile.get("browser_os") or "").strip()
    windows_device = device_os.lower() == "windows"
    if windows_device:
        chrome_major = str(profile.get("chrome_major") or chrome.get("major") or CHROME_MAJOR)
        chrome_full_version = str(
            profile.get("chrome_full_version") or chrome.get("full_version")
            or f"{chrome_major}.0.0.0"
        )
        user_agent = str(
            profile.get("user_agent") or chrome.get("user_agent")
            or f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
               f"(KHTML, like Gecko) Chrome/{chrome_full_version} Safari/537.36"
        )
        sec_ch_ua = str(
            profile.get("sec_ch_ua") or chrome.get("sec_ch_ua")
            or format_chromium_sec_ch_ua(chrome_major)
        )
        sec_ch_ua_full_version_list = str(
            profile.get("sec_ch_ua_full_version_list") or chrome.get("sec_ch_ua_full_version_list")
            or format_chromium_sec_ch_ua_full_version_list(chrome_full_version)
        )
    else:
        chrome_major = str(chrome.get("major") or CHROME_MAJOR)
        chrome_full_version = str(chrome.get("full_version") or CHROME_FULL_VERSION)
        user_agent = str(chrome.get("user_agent") or USER_AGENT)
        sec_ch_ua = str(chrome.get("sec_ch_ua") or SEC_CH_UA)
        sec_ch_ua_full_version_list = str(
            chrome.get("sec_ch_ua_full_version_list") or SEC_CH_UA_FULL_VERSION_LIST
        )
    profile_tz = str(profile.get("timezone_iana") or "").strip()
    if profile_tz and (
        "timezone_offset_minutes" not in profile or "timezone_name" not in profile
    ):
        tz_offset, tz_name = _resolve_timezone_facts(
            profile_tz,
            int(locale["timezone_offset_minutes"]),
            str(locale["timezone_name"]),
        )
    else:
        tz_offset = int(profile.get("timezone_offset_minutes", locale["timezone_offset_minutes"]))
        tz_name = str(profile.get("timezone_name") or locale["timezone_name"])

    profile.update({
        "locale_profile": locale.get("locale_profile", BROWSER_LOCALE_PROFILE),
        "geo": dict(geo or {}),
        "timezone_iana": profile_tz or locale["timezone_iana"],
        "timezone_offset_minutes": tz_offset,
        "timezone_name": tz_name,
        "navigator_language": profile.get("navigator_language") or locale["navigator_language"],
        "navigator_languages": list(
            profile.get("navigator_languages") or locale["navigator_languages"]
        ),
        "accept_language": profile.get("accept_language") or locale["accept_language"],
        "browser_family": BROWSER_FAMILY,
        "browser_os": "Windows" if windows_device else BROWSER_OS,
        "navigator_platform": "Win32" if windows_device else NAVIGATOR_PLATFORM,
        "navigator_vendor": NAVIGATOR_VENDOR,
        "user_agent_data_platform": "Windows" if windows_device else USER_AGENT_DATA_PLATFORM,
        "safari_version": SAFARI_VERSION,
        "safari_webkit_version": SAFARI_WEBKIT_VERSION,
        "chrome_major": chrome_major,
        "chrome_full_version": chrome_full_version,
        "user_agent": user_agent,
        "send_client_hints": SEND_CLIENT_HINTS,
        "sec_ch_ua": sec_ch_ua,
        "sec_ch_ua_platform": str(profile.get("sec_ch_ua_platform") or ('"Windows"' if windows_device else SEC_CH_UA_PLATFORM)),
        "sec_ch_ua_platform_version": str(
            profile.get("sec_ch_ua_platform_version") or ('"15.0.0"' if windows_device else SEC_CH_UA_PLATFORM_VERSION)
        ),
        "sec_ch_ua_arch": str(profile.get("sec_ch_ua_arch") or ('"x86"' if windows_device else SEC_CH_UA_ARCH)),
        "sec_ch_ua_bitness": str(profile.get("sec_ch_ua_bitness") or SEC_CH_UA_BITNESS),
        "sec_ch_ua_model": str(profile.get("sec_ch_ua_model") or SEC_CH_UA_MODEL),
        "sec_ch_ua_full_version_list": sec_ch_ua_full_version_list,
        "sec_ch_ua_mobile": str(profile.get("sec_ch_ua_mobile") or SEC_CH_UA_MOBILE),
        "navigator_proto_samples": list(NAVIGATOR_PROTO_SAMPLES),
        "document_key_samples": list(DOCUMENT_KEY_SAMPLES),
        "window_key_samples": list(WINDOW_KEY_SAMPLES),
        "script_src_samples": list(SCRIPT_SRC_SAMPLES),
        "window_feature_flags": dict(WINDOW_FEATURE_FLAGS),
        "build_id": __import__("config.openai_protocol", fromlist=["OPENAI_BUILD_ID"]).OPENAI_BUILD_ID,
    })
    # Sentinel VM 与 HTTP 指纹必须使用同一组 screen/window/viewport/GPU 画像。
    screen_width = int(profile.get("screen_width", 1680))
    screen_height = int(profile.get("screen_height", 1050))
    profile.setdefault("screen_avail_width", screen_width)
    profile.setdefault("screen_avail_height", max(0, screen_height - 25))
    profile.setdefault("color_depth", 24)
    profile.setdefault("outer_width", int(profile["screen_avail_width"]))
    profile.setdefault("outer_height", int(profile["screen_avail_height"]))
    profile.setdefault("viewport_width", int(profile["outer_width"]))
    profile.setdefault("viewport_height", max(0, int(profile["outer_height"]) - 87))
    cores = int(profile.get("hardware_concurrency", 8))
    if windows_device:
        # Windows 上 Chrome 走 D3D11 ANGLE；沿用 Apple Metal 字符串会自相矛盾。
        profile.setdefault("webgl_vendor", "Google Inc. (NVIDIA)")
        profile.setdefault(
            "webgl_renderer",
            "ANGLE (NVIDIA, NVIDIA GeForce GTX 1660 SUPER Direct3D11 vs_5_0 ps_5_0, D3D11)",
        )
    else:
        chip = "Apple M2 Max" if cores >= 12 else "Apple M2 Pro" if cores >= 10 else "Apple M2"
        profile.setdefault("webgl_vendor", "Google Inc. (Apple)")
        profile.setdefault(
            "webgl_renderer",
            f"ANGLE (Apple, ANGLE Metal Renderer: {chip}, Unspecified Version)",
        )
    return profile


def pick_browser_profile(
    geo: dict | None = None,
    *,
    chrome_identity: dict[str, str] | None = None,
) -> dict:
    """为一个 BrowserSession 随机挑选稳定桌面画像；HAR 尺寸只是候选之一。"""
    return build_browser_environment(geo, chrome_identity=chrome_identity)


def validate_browser_profile(profile: dict) -> list[str]:
    """返回画像内部矛盾点，主要用于日志/自测。"""
    issues: list[str] = []
    ua = str(profile.get("user_agent") or "")
    family = str(profile.get("browser_family") or BROWSER_FAMILY)
    if family == "safari":
        if "Version/" not in ua or "Safari/" not in ua or "Chrome/" in ua or "Chromium/" in ua:
            issues.append("Safari UA 不一致")
        if profile.get("send_client_hints"):
            issues.append("Safari 不应发送 Chromium Client Hints")
    elif f"Chrome/{profile.get('chrome_full_version')}" not in ua:
        issues.append("UA 与 chrome_full_version 不一致")
    if profile.get("browser_os") == "macOS":
        if "Macintosh; Intel Mac OS X" not in ua:
            issues.append("macOS 画像但 UA 不是 Macintosh")
        if str(profile.get("navigator_platform") or "") != "MacIntel":
            issues.append("macOS 画像但 navigator.platform 不是 MacIntel")
        if "macOS" not in str(profile.get("sec_ch_ua_platform") or ""):
            issues.append("macOS 画像但 sec-ch-ua-platform 不是 macOS")
    if profile.get("browser_os") == "Windows":
        if "Windows NT" not in ua:
            issues.append("Windows 画像但 UA 不是 Windows NT")
        if str(profile.get("navigator_platform") or "") != "Win32":
            issues.append("Windows 画像但 navigator.platform 不是 Win32")
        if "Windows" not in str(profile.get("sec_ch_ua_platform") or ""):
            issues.append("Windows 画像但 sec-ch-ua-platform 不是 Windows")
    if not profile.get("navigator_language"):
        issues.append("navigator_language 为空")
    languages = profile.get("navigator_languages") or []
    if profile.get("navigator_language") and profile.get("navigator_language") not in languages:
        issues.append("navigator.language 不在 navigator.languages 中")
    # requestIdleCallback 是否暴露由画像决定。
    return issues

# ---- 统一运行配置覆盖 ----
apply_env_overrides(globals())
