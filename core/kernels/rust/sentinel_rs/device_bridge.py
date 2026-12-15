"""原始设备快照保留事实，普通登录使用显式兼容投影。"""
from __future__ import annotations

import copy
import json
import math
from pathlib import Path


SNAPSHOT_FILENAME = "device_snapshot.json"
_NATIVE_PROFILE_GENERATOR = "sentinel-rs/device-fingerprint-v1/vm-observation-v2"


def native_runtime_snapshot(value) -> dict | None:
    if not isinstance(value, dict):
        return None
    raw = value.get("raw_payload")
    if (value.get("profile_driver") != "sentinel_rs"
            or value.get("profile_source") != "runtime"
            or not str(value.get("device_id") or "").strip()
            or not isinstance(raw, dict)
            or not str(raw.get("user_agent") or "").strip()):
        return None
    return value


def read_device_snapshot(workdir: Path) -> dict | None:
    try:
        value = json.loads((Path(workdir) / SNAPSHOT_FILENAME).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return None
    return native_runtime_snapshot(value)


def native_registration_profile(value) -> dict | None:
    """将同份 native 注册采集投影为普通登录画像，不改写原始快照。"""
    snapshot = native_runtime_snapshot(value)
    if (snapshot is None or snapshot.get("capture_kind") != "registration"
            or snapshot.get("operation") != "registration"
            or snapshot.get("generator_version") != _NATIVE_PROFILE_GENERATOR
            or not isinstance(snapshot.get("device_id"), str)):
        return None
    raw = snapshot["raw_payload"]
    required = ("screen_width", "screen_height", "device_pixel_ratio",
                "hardware_concurrency", "device_memory")
    if not all(type(raw.get(field)) in (int, float)
               and math.isfinite(raw[field]) and raw[field] > 0 for field in required):
        return None
    # 当前 native 生成器只有 Windows；不要让 Python 的默认 OS 改写原 UA。
    if (raw.get("platform") != "Win32" or raw.get("sec_ch_ua_platform") != '"Windows"'
            or any(not isinstance(raw.get(field), str) or not raw[field].strip()
                   for field in ("user_agent", "browser_version", "vendor", "locale", "lang_full", "impersonate"))
            or "Windows NT" not in raw["user_agent"]
            or f"Chrome/{raw['browser_version']}" not in raw["user_agent"]):
        return None
    vm = snapshot.get("vm_observation")
    if (not isinstance(vm, dict) or not isinstance(vm.get("navigator"), dict)
            or vm["navigator"].get("userAgent") != raw["user_agent"]
            or vm["navigator"].get("platform") != raw["platform"]
            or any(not isinstance(vm.get(field), str) or not vm[field].strip()
                   for field in ("webgl_vendor", "webgl_renderer"))):
        return None
    profile = {field: raw[field] for field in required}
    profile.update({field: raw[field] for field in (
        "user_agent", "browser_family", "chrome_major", "impersonate", "accept_language",
        "sec_ch_ua", "sec_ch_ua_mobile", "sec_ch_ua_platform", "max_touch_points",
    ) if field in raw})
    profile.update({
        "device_os": "Windows", "browser_os": "Windows", "user_agent_data_platform": "Windows",
        "navigator_platform": raw["platform"], "navigator_vendor": raw["vendor"],
        "navigator_language": raw["locale"],
        "navigator_languages": [part.split(";", 1)[0].strip() for part in raw["lang_full"].split(",")
                                if part.split(";", 1)[0].strip()],
        "chrome_full_version": raw["browser_version"], "send_client_hints": True,
        # 来自该版本 native python_profile()/VM 的固定兼容值，并非 raw 中的观测字段。
        "js_heap_size_limit": 4294967296,
        "timezone_iana": None,
    })
    for source, target in (
        ("ua_full_version_list", "sec_ch_ua_full_version_list"), ("ua_arch", "sec_ch_ua_arch"),
        ("ua_bitness", "sec_ch_ua_bitness"), ("ua_model", "sec_ch_ua_model"),
        ("ua_platform_version", "sec_ch_ua_platform_version"),
        ("viewport_w", "viewport_width"), ("viewport_h", "viewport_height"),
    ):
        if source in raw:
            profile[target] = raw[source]
    # 窗口/GPU/时区只采用同一快照的实际 VM 采集，不套本地 Python 会话的值。
    for section, fields in (
        ("screen", {"width": "screen_width", "height": "screen_height",
                    "availWidth": "screen_avail_width", "availHeight": "screen_avail_height",
                    "colorDepth": "color_depth"}),
        ("window", {"innerWidth": "viewport_width", "innerHeight": "viewport_height",
                    "outerWidth": "outer_width", "outerHeight": "outer_height",
                    "devicePixelRatio": "device_pixel_ratio"}),
        ("navigator", {"hardwareConcurrency": "hardware_concurrency",
                       "deviceMemory": "device_memory", "maxTouchPoints": "max_touch_points"}),
    ):
        observed = vm.get(section)
        if not isinstance(observed, dict):
            return None
        for source, target in fields.items():
            number = observed.get(source)
            positive = target in {*required, "color_depth"}
            if (type(number) not in (int, float) or not math.isfinite(number)
                    or number < 0 or (positive and number == 0)):
                return None
            profile[target] = number
    for field in ("webgl_vendor", "webgl_renderer"):
        profile[field] = vm[field]
    timezone = vm.get("timezone_iana")
    if vm.get("timezone_status") == "observed" and isinstance(timezone, str) and timezone.strip():
        profile["timezone_iana"] = timezone.strip()
    elif isinstance(raw.get("timezone"), str) and raw["timezone"].strip():
        profile["timezone_iana"] = raw["timezone"].strip()
    profile["impersonate"] = str(profile["impersonate"]).removeprefix("Profile.").lower()
    return profile


def native_replay_input(identity: dict) -> dict:
    """Select device ID and raw fields together; never join two sources."""
    from .bridge import SentinelRsResultInvalid

    snapshot = identity.get("device_snapshot")
    if isinstance(snapshot, dict):
        if str(snapshot.get("profile_driver") or "") not in {"sentinel_rs", "rust"}:
            raise SentinelRsResultInvalid("sentinel_rs_replay_profile_driver_mismatch")
        source = snapshot
        fingerprint = source.get("raw_payload")
        strict_vm = source.get("vm_observation")
        strict_build = source.get("kernel_build")
    elif isinstance(identity.get("fingerprint"), dict):
        source = identity
        fingerprint = source["fingerprint"]
        strict_vm = source.get("strict_vm")
        strict_build = source.get("strict_kernel_build")
    else:
        return {}
    device_id = str(source.get("device_id") or "").strip()
    if not device_id or not isinstance(fingerprint, dict) or not fingerprint:
        raise SentinelRsResultInvalid("sentinel_rs_replay_identity_incomplete")
    return {
        "device_id": device_id, "fingerprint": copy.deepcopy(fingerprint),
        "strict_vm": copy.deepcopy(strict_vm),
        "strict_kernel_build": copy.deepcopy(strict_build), "strict_replay": True,
    }
