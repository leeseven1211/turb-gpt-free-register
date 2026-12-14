"""历史设备字段的迁移白名单、来源摘要与候选投影。"""
from __future__ import annotations

import json
import math
from datetime import datetime

from . import device_support as shared

Config = shared.Config
BackfillError = shared.BackfillError
_SOURCE = "registered_accounts_legacy_device_profiles"
_KINDS = {"legacy_extra_json", "legacy_account_data"}
_REQUIRED = shared._REQUIRED_PROFILE_FIELDS

# 来源：auth._STABLE_PROFILE_FIELDS 与 Proto2 上游 fingerprint/sentinel_runner。
# 不含页面样本、build_id、URL、geo、Cookie、Token、代理、react/session/trace 标识。
_SCALAR_FIELDS = frozenset({
    "device_os", "screen_width", "screen_height", "screen_avail_width", "screen_avail_height",
    "outer_width", "outer_height", "inner_width", "inner_height", "viewport_width", "viewport_height",
    "color_depth", "device_pixel_ratio", "hardware_concurrency", "device_memory", "js_heap_size_limit",
    "browser_family", "browser_type", "browser_os", "navigator_platform", "navigator_vendor",
    "user_agent_data_platform", "safari_version", "safari_webkit_version", "chrome_major",
    "chrome_full_version", "user_agent", "send_client_hints", "sec_ch_ua", "sec_ch_ua_platform",
    "sec_ch_ua_platform_version", "sec_ch_ua_arch", "sec_ch_ua_bitness", "sec_ch_ua_model",
    "sec_ch_ua_full_version_list", "sec_ch_ua_mobile", "impersonate", "navigator_language",
    "accept_language", "timezone_iana", "timezone_offset_minutes", "timezone_name", "locale_profile",
    "webgl_vendor", "webgl_renderer", "max_touch_points", "screen", "lang", "lang_full", "locale",
    "timezone", "country_code", "is_mobile", "has_touch", "fingerprint_id", "akamai_fp",
    "client_hints_high_entropy", "ua_full_version_list", "ua_arch", "ua_bitness", "ua_model",
    "ua_platform_version",
})
_LIST_FIELDS = frozenset({"navigator_languages", "languages", "fallback_impersonates"})
_TLS_FIELDS = frozenset({
    "tls_permute_extensions", "tls_grease", "tls_signature_algorithms", "tls_record_size_limit",
    "http2_stream_weight", "http2_stream_exclusive", "http2_no_priority",
})
_POLICY = shared._digest({
    "version": 1, "scalar": sorted(_SCALAR_FIELDS), "lists": sorted(_LIST_FIELDS),
    "tls": sorted(_TLS_FIELDS), "viewport": ["height", "width"],
})


def _object(value) -> dict:
    if isinstance(value, dict):
        return value
    if isinstance(value, str):
        try:
            result = json.loads(value)
            return result if isinstance(result, dict) else {}
        except (ValueError, TypeError):
            return {}
    return {}

def _text(value) -> bool:
    return isinstance(value, str) and bool(value.strip())

def _scalar(value) -> bool:
    return value is None or isinstance(value, (str, bool, int)) or (
        isinstance(value, float) and math.isfinite(value)
    )

def _clean_profile(profile: dict) -> dict:
    result = {key: value for key, value in profile.items() if key in _SCALAR_FIELDS and _scalar(value)}
    for key in _LIST_FIELDS:
        if key not in profile:
            continue
        value = profile[key]
        if value is None or isinstance(value, list) and all(isinstance(item, str) for item in value):
            result[key] = value
    if "tls_fp" in profile:
        value = profile["tls_fp"]
        if isinstance(value, dict):
            result["tls_fp"] = {
                key: item for key, item in value.items() if key in _TLS_FIELDS and (
                    _scalar(item) or key == "tls_signature_algorithms" and isinstance(item, list)
                    and all(isinstance(algorithm, str) for algorithm in item)
                )
            }
        elif _scalar(value):
            result["tls_fp"] = value
    if "viewport" in profile:
        value = profile["viewport"]
        if isinstance(value, dict):
            result["viewport"] = {key: item for key, item in value.items()
                                  if key in {"width", "height"} and _scalar(item)}
        elif value is None:
            result["viewport"] = None
    return json.loads(json.dumps(result, ensure_ascii=False, allow_nan=False))

def _is_rust(value) -> bool:
    driver = str(value or "").strip().lower().replace("-", "_")
    return driver.startswith("rust") or "sentinel_rs" in driver

def _positive_finite(value) -> bool:
    try:
        return type(value) in (int, float) and math.isfinite(value) and value > 0
    except OverflowError:
        return False

def _extract(data: dict) -> tuple[dict | None, str | None, str | None]:
    extra = _object(data.get("extra_json"))
    if _is_rust(data.get("registration_driver")) or _is_rust(extra.get("registration_driver")):
        return None, None, "rust_registration_placeholder"
    top_device, extra_device = data.get("device_id"), extra.get("device_id")
    top_profile, extra_profile = data.get("browser_profile"), extra.get("browser_profile")
    sources = (("legacy_extra_json", extra_device, extra_profile),
               ("legacy_account_data", top_device, top_profile))
    complete, invalid_numeric = [], False
    for kind, device, profile in sources:
        if not _text(device) or not isinstance(profile, dict) or not profile or not _REQUIRED.issubset(profile):
            continue
        if not all(_positive_finite(profile[key]) for key in _REQUIRED):
            invalid_numeric = True
            continue
        complete.append((kind, device, profile))
    if len(complete) == 2 and complete[0][1:] != complete[1][1:]:
        return None, None, "source_conflict"
    if complete:
        kind, device, profile = complete[0]
        clean = _clean_profile(profile)
        payload = {"device_id": device, "browser_profile": clean}
        if "impersonate" in clean:
            payload["impersonate"] = clean["impersonate"]
        return payload, kind, None
    if invalid_numeric:
        return None, None, "profile_numeric_invalid"
    return None, None, "incomplete_source_pair"

def _source_digest(data: dict) -> str:
    extra = _object(data.get("extra_json"))
    keys = ("device_id", "browser_profile", "registration_driver")
    return shared._digest({
        "top": {key: data.get(key) for key in keys},
        "extra": {key: extra.get(key) for key in keys},
    })

def _source_time(value: str, observed_at: str) -> tuple[str, str]:
    try:
        parsed = datetime.fromisoformat(value)
        if parsed.tzinfo is None:
            # 无时区历史值只作源版本围栏，不能猜服务器当时的本地时区。
            return shared._utc(datetime.fromisoformat(observed_at)), "migration_observed"
        return shared._utc(parsed), "source_row_updated"
    except (ValueError, TypeError):
        raise BackfillError("source_timestamp_invalid") from None

def _candidate(row: dict, observed_at: str) -> tuple[dict | None, str | None]:
    data = _object(row["data"])
    payload, kind, reason = _extract(data)
    if reason:
        return None, reason
    email = str(row["email"] or "").strip().lower()
    if not email:
        return None, "account_email_missing"
    try:
        row_updated = row["updated_at"]
        if not isinstance(row_updated, str) or not row_updated:
            raise BackfillError("source_timestamp_invalid")
        if data.get("updated_at") is not None and not isinstance(data["updated_at"], str):
            raise BackfillError("source_timestamp_invalid")
        last_used, basis = _source_time(row_updated, observed_at)
        result = {
            "account_id": row["id"], "email_sha256": shared._digest(email),
            "source_kind": kind, "source_sha256": _source_digest(data),
            "row_updated_at": row_updated, "data_updated_at": data.get("updated_at"),
            "source_last_used_at": last_used, "time_basis": basis,
            "payload_sha256": shared._digest(payload),
        }
    except (ValueError, TypeError, BackfillError):
        return None, "source_timestamp_or_payload_invalid"
    return result, None


def source_time(value: str, observed_at: str):
    return _source_time(value, observed_at)


def manifest_contract():
    return {"source": _SOURCE, "policy": _POLICY, "kinds": sorted(_KINDS)}
