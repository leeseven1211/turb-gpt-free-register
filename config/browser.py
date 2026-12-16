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

import random
import re
import sys as _sys
from datetime import datetime
from zoneinfo import ZoneInfo

from config import _browser_profile, _browser_profile_defaults
from config.env_loader import apply_env_overrides
from config.schema import schema_default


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


def resolve_chrome_identity(value: str | None = None, *, os_name: str = "macOS") -> dict[str, str]:
    """解析 Protocol 会话实际使用的 Chrome TLS 与公开版本字段。"""
    impersonate = resolve_impersonate(value)
    match = re.fullmatch(r"chrome(\d+)[a-z]?", impersonate)
    major = match.group(1) if match else CHROME_MAJOR
    full_version = f"{major}.0.0.0"
    full_build = _browser_profile_defaults.resolve_chrome_full_build_version(major, full_version)
    if str(os_name or "").strip().lower() == "windows":
        user_agent = (
            f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            f"AppleWebKit/{SAFARI_WEBKIT_VERSION} (KHTML, like Gecko) "
            f"Chrome/{full_version} Safari/{SAFARI_WEBKIT_VERSION}"
        )
    else:
        user_agent = (
            f"Mozilla/5.0 (Macintosh; Intel Mac OS X {MAC_OS_UA_VERSION}) "
            f"AppleWebKit/{SAFARI_WEBKIT_VERSION} (KHTML, like Gecko) "
            f"Chrome/{full_version} Safari/{SAFARI_WEBKIT_VERSION}"
        )
    return {
        "impersonate": impersonate,
        "major": major,
        "full_version": full_version,
        "full_build_version": full_build,
        "user_agent": user_agent,
        "sec_ch_ua": format_chromium_sec_ch_ua(major),
        "sec_ch_ua_full_version_list": format_chromium_sec_ch_ua_full_version_list(full_build),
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
SEC_CH_UA_FULL_VERSION_LIST = format_chromium_sec_ch_ua_full_version_list(
    _browser_profile_defaults.resolve_chrome_full_build_version(CHROME_MAJOR, CHROME_FULL_VERSION)
)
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

# ---------- Roxy 本地浏览器省流量模式 ----------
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

COUNTRY_LOCALE_PROFILE_MAP, BROWSER_LOCALE_PROFILES, _TIMEZONE_NAMES_BY_IANA = _browser_profile_defaults.locale_defaults()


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
HARDWARE_CONCURRENCY = 8
JS_HEAP_SIZE_LIMIT = 4395630592
DEVICE_MEMORY = 8

(
    NAVIGATOR_PROTO_SAMPLES,
    DOCUMENT_KEY_SAMPLES,
    WINDOW_KEY_SAMPLES,
    SCRIPT_SRC_SAMPLES,
    WINDOW_FEATURE_FLAGS,
) = _browser_profile_defaults.sentinel_samples()

# ---------- HTTP 超时 ----------
REQUEST_TIMEOUT = 30

HAR_CAPTURE_BASE_PROFILE, BROWSER_PROFILE_POOL = _browser_profile_defaults.desktop_profiles()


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
    return _browser_profile.build_profile(profile, locale, geo, chrome, settings=_sys.modules[__name__])


def pick_browser_profile(
    geo: dict | None = None,
    *,
    chrome_identity: dict[str, str] | None = None,
) -> dict:
    """为一个 BrowserSession 随机挑选稳定桌面画像；HAR 尺寸只是候选之一。"""
    return build_browser_environment(geo, chrome_identity=chrome_identity)


def validate_browser_profile(profile: dict) -> list[str]:
    """返回画像内部矛盾点，主要用于日志/自测。"""
    return _browser_profile.validate_profile(profile, settings=_sys.modules[__name__])

# ---- 统一运行配置覆盖 ----
apply_env_overrides(globals())
