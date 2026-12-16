"""普通刷新只使用与选中长期档案一致的完整 native 指纹。"""
from __future__ import annotations

import math
import re
from copy import deepcopy

from .bridge import SentinelRsResultInvalid

_TEXT_FIELDS = (
    "fingerprint_id", "browser_type", "browser_family", "country_code",
    "browser_version", "chrome_major", "chrome_full_version", "emulation", "impersonate",
    "user_agent", "accept_language", "sec_ch_ua", "sec_ch_ua_mobile", "sec_ch_ua_platform",
    "ua_full_version_list", "ua_arch", "ua_bitness", "ua_model", "ua_platform_version",
    "lang", "locale", "lang_full", "platform", "vendor", "timezone",
)
_INTEGER_FIELDS = (
    "hardware_concurrency", "device_memory", "max_touch_points",
    "screen_width", "screen_height", "viewport_w", "viewport_h",
)
_NATIVE_FIELDS = (*_TEXT_FIELDS, *_INTEGER_FIELDS, "device_pixel_ratio", "is_mobile", "has_touch")
_ALIASES = {
    "navigator_platform": "platform", "navigator_vendor": "vendor",
    "navigator_language": "locale", "chrome_full_version": "browser_version",
    "sec_ch_ua_full_version_list": "ua_full_version_list",
    "sec_ch_ua_arch": "ua_arch", "sec_ch_ua_bitness": "ua_bitness",
    "sec_ch_ua_model": "ua_model", "sec_ch_ua_platform_version": "ua_platform_version",
    "viewport_width": "viewport_w", "viewport_height": "viewport_h",
    "raw_timezone_iana": "timezone",
}


def _invalid(reason: str = "incomplete") -> SentinelRsResultInvalid:
    return SentinelRsResultInvalid(f"sentinel_rs_refresh_profile_{reason}")


def _languages(value: str) -> list[str]:
    return [part.split(";", 1)[0].strip() for part in value.split(",") if part.strip()]


def _complete_native(value: object) -> dict | None:
    """只接受完整且自洽的 native 字段，不让 Python 扩展键进入严格反序列化。"""
    if not isinstance(value, dict) or any(key not in value for key in _NATIVE_FIELDS):
        return None
    raw = {key: deepcopy(value[key]) for key in _NATIVE_FIELDS}
    for key in _TEXT_FIELDS:
        if not isinstance(raw[key], str) or (not raw[key].strip() and key != "country_code"):
            return None
    for key in _INTEGER_FIELDS:
        number = raw[key]
        if type(number) not in (int, float) or not math.isfinite(number) or number != int(number):
            return None
        if number < 0 or (key != "max_touch_points" and number == 0):
            return None
        raw[key] = int(number)
    ratio = raw["device_pixel_ratio"]
    if type(ratio) not in (int, float) or not math.isfinite(ratio) or ratio <= 0:
        return None
    if type(raw["is_mobile"]) is not bool or type(raw["has_touch"]) is not bool:
        return None
    major = raw["chrome_major"]
    high = re.search(r'"Google Chrome";v="([\d.]+)"', raw["ua_full_version_list"])
    if (major not in {"140", "145", "146", "149"}
            or raw["browser_type"] != "chrome" or raw["browser_family"] != "chrome"
            or raw["emulation"] != f"Chrome{major}" or raw["impersonate"] != f"chrome{major}"
            or f"Chrome/{raw['browser_version']}" not in raw["user_agent"]
            or raw["browser_version"].split(".")[0] != major
            or f'"Google Chrome";v="{major}"' not in raw["sec_ch_ua"]
            or high is None or high.group(1) != raw["chrome_full_version"]
            or raw["chrome_full_version"].split(".")[0] != major
            or raw["platform"] != "Win32" or raw["sec_ch_ua_platform"] != '"Windows"'
            or raw["accept_language"] != raw["lang_full"]
            or _languages(raw["lang_full"])[:1] != [raw["lang"]]
            or raw["lang"] != raw["locale"]
            or raw["viewport_w"] != raw["screen_width"]
            or raw["viewport_h"] != raw["screen_height"]
            or raw["sec_ch_ua_mobile"] != ("?1" if raw["is_mobile"] else "?0")
            or raw["has_touch"] != (raw["max_touch_points"] > 0)):
        return None
    return raw


def _matches_selected(raw: dict, profile: dict) -> bool:
    projected = {key: raw[key] for key in _NATIVE_FIELDS if key != "chrome_full_version"}
    projected.update({key: raw[source] for key, source in _ALIASES.items()})
    projected.update(
        device_os="Windows", browser_os="Windows", user_agent_data_platform="Windows",
        navigator_languages=_languages(raw["lang_full"]), send_client_hints=True,
    )
    # 这里只核对当前 ordinary VM 的兼容能力，不把固定值伪装成 raw 观测。
    projected.update(
        screen_avail_width=raw["screen_width"], screen_avail_height=raw["screen_height"],
        outer_width=raw["screen_width"], outer_height=raw["screen_height"] + 80,
        color_depth=24, js_heap_size_limit=4294967296,
        webgl_vendor="Google Inc. (Intel)",
        webgl_renderer="ANGLE (Intel, Intel(R) UHD Graphics Direct3D11 vs_5_0 ps_5_0, D3D11)",
    )
    # 普通 VM 的 Intl 时区不可观测；raw 时区不能冒充已观测的 timezone_iana。
    projected["timezone_iana"] = None
    return all(key not in profile or profile[key] == expected for key, expected in projected.items())


def _legacy_native(profile: dict) -> dict:
    """只转换可明确恢复的旧投影；缺原时区、指纹标识等时安全停止。"""
    raw = {key: deepcopy(profile[key]) for key in _NATIVE_FIELDS if key in profile}
    for source, target in _ALIASES.items():
        if source in profile:
            raw[target] = deepcopy(profile[source])
    if not raw.get("timezone") and profile.get("timezone_iana"):
        raw["timezone"] = profile["timezone_iana"]
    high = re.search(r'"Google Chrome";v="([\d.]+)"', str(raw.get("ua_full_version_list") or ""))
    if high:
        raw["chrome_full_version"] = high.group(1)
    if profile.get("browser_family") == "chrome":
        raw["browser_type"] = "chrome"
    major = str(profile.get("chrome_major") or "")
    if profile.get("impersonate") == f"chrome{major}":
        raw["emulation"] = f"Chrome{major}"
    if profile.get("navigator_language"):
        raw["lang"] = profile["navigator_language"]
    if profile.get("accept_language"):
        raw["lang_full"] = profile["accept_language"]
    if profile.get("sec_ch_ua_mobile") in {"?0", "?1"}:
        raw["is_mobile"] = profile["sec_ch_ua_mobile"] == "?1"
    touch = profile.get("max_touch_points")
    if type(touch) in (int, float):
        raw["has_touch"] = touch > 0
    native = _complete_native(raw)
    if native is None or not _matches_selected(native, profile):
        raise _invalid()
    return native


def resolve_refresh_fingerprint(*, actual_id: int | None, email: str,
                                device_id: str, selected: dict) -> dict:
    """候选和所选槽位逐项核对，读取失败绝不降级为重新生成设备。"""
    from core.storage.accounts.device_snapshots import list_rust_profile_sources
    from core.auth.challenge import AuthCancelledError
    from core.auth.protocol.auth_errors import _reraise_control
    from core.registration.service import StopRequested

    profile = selected.get("browser_profile") if isinstance(selected, dict) else None
    if not device_id or not isinstance(profile, dict) or not profile:
        raise _invalid()
    try:
        sources = list_rust_profile_sources(actual_id, email, device_id) if actual_id else []
    except (AuthCancelledError, StopRequested):
        raise
    except Exception as exc:
        _reraise_control(exc)
        raise _invalid("sources_unavailable") from None
    for candidate in sources:
        if (not isinstance(candidate, dict) or candidate.get("device_id") != device_id
                or candidate.get("profile_driver") != "sentinel_rs"
                or candidate.get("profile_source") != "runtime"):
            continue
        raw = _complete_native(candidate.get("raw_payload"))
        if raw is not None and _matches_selected(raw, profile):
            return raw
    return _legacy_native(profile)
