"""设备档案信封解码、绑定核验和受限设备字段投影。"""
from __future__ import annotations

import json
import logging

from core.storage import runtime_config
from core.storage.migrations import legacy_device_payload as legacy

_LOG = logging.getLogger(__name__)
_BIRTH = {"registration_native", "registration_protocol", "registration_roxy"}
_BACKFILLED = {"session_backfill", "legacy_account_data", "legacy_extra_json"}
_TIERS = {"birth", "backfilled", "derived", "operational"}


class DeviceProfileError(RuntimeError):
    """不可恢复为新建的档案错误，只携带固定分类。"""


def report(exc: DeviceProfileError) -> None:
    _LOG.warning("设备档案校验失败，保留原记录（%s）", exc)


def tier(source: str) -> str:
    if source in _BIRTH:
        return "birth"
    if source in _BACKFILLED:
        return "backfilled"
    if source == "protocol_identity_derived":
        return "derived"
    return "operational"


def complete(payload: dict) -> bool:
    profile = payload.get("browser_profile")
    return bool(legacy._text(payload.get("device_id")) and isinstance(profile, dict)
                and all(legacy._positive_finite(profile.get(key)) for key in legacy._REQUIRED))


def device_fields(source: dict) -> dict:
    """只从同一个输入提取设备字段，忽略外部提供的元数据和副槽。"""
    if not isinstance(source, dict) or not legacy._text(source.get("device_id")):
        return {}
    payload = {"device_id": source["device_id"]}
    profile = source.get("browser_profile")
    if profile is not None and not isinstance(profile, dict):
        return {}
    if profile:
        clean = legacy._clean_profile(profile)
        if clean:
            payload["browser_profile"] = clean
    hint = source.get("impersonate") or (profile or {}).get("impersonate")
    if legacy._text(hint):
        payload["impersonate"] = hint
    return payload


def _invalid_constant(_value):
    raise ValueError("non_finite_json")


def decode(row, account_id: int, email: str) -> dict:
    if row.account_id != account_id or row.normalized_email != email:
        raise DeviceProfileError("device_profile_binding_conflict")
    try:
        raw = runtime_config.decrypt_private_text(row.encrypted_payload)
        value = json.loads(raw, parse_constant=_invalid_constant)
    except runtime_config.RuntimeConfigStoreError as exc:
        raise DeviceProfileError(exc.code) from None
    except (ValueError, TypeError, RecursionError):
        raise DeviceProfileError("device_profile_format_invalid") from None
    if (not isinstance(value, dict) or type(value.get("version")) is not int
            or value["version"] != 1 or not isinstance(value.get("payload"), dict)):
        raise DeviceProfileError("device_profile_format_invalid")
    if (type(value.get("account_id")) is not int or value["account_id"] != account_id
            or value.get("email") != email):
        raise DeviceProfileError("device_profile_binding_conflict")
    payload = value["payload"]
    if (not legacy._text(payload.get("device_id"))
            or not isinstance(payload.get("browser_profile", {}), dict)
            or not isinstance(payload.get("secondary_profiles", {}), dict)
            or not isinstance(payload.get("profile_tier", "operational"), str)
            or payload.get("profile_tier", "operational") not in _TIERS):
        raise DeviceProfileError("device_profile_format_invalid")
    return value


def encode(envelope: dict) -> str:
    try:
        data = json.dumps(envelope, ensure_ascii=False, allow_nan=False)
        return runtime_config.encrypt_private_text(data)
    except runtime_config.RuntimeConfigStoreError as exc:
        raise DeviceProfileError(exc.code) from None
    except (ValueError, TypeError, RecursionError):
        raise DeviceProfileError("device_profile_format_invalid") from None


def project(envelope: dict, source: str) -> dict:
    # 兼容旧行，但不把未知扩展、私有字段或整个信封暴露给调用方。
    raw = envelope["payload"]
    payload = device_fields(raw)
    payload["profile_tier"] = raw.get("profile_tier", tier(source))
    kernel = raw.get("origin_kernel")
    if kernel in ("rust", "protocol", "browser", "unknown"):
        payload["origin_kernel"] = kernel
    slot = raw.get("secondary_profiles", {}).get("rust")
    if isinstance(slot, dict) and complete(slot):
        visible = device_fields(slot)
        if isinstance(slot.get("updated_at"), str):
            visible["updated_at"] = slot["updated_at"]
        payload["secondary_profiles"] = {"rust": visible}
    if source:
        payload["source"] = source
    return payload


def fill_missing(payload: dict, incoming: dict) -> bool:
    """仅完整同源候选可补全。保留已有有效值和未知扩展。"""
    if not complete(incoming) or payload["device_id"] != incoming["device_id"]:
        return False
    before = payload.get("browser_profile", {})
    candidate = incoming["browser_profile"]
    for key, value in legacy._clean_profile(before).items():
        if key in legacy._REQUIRED and not legacy._positive_finite(value):
            continue
        if value is not None and candidate.get(key) != value:
            return False
    if payload.get("impersonate") and payload["impersonate"] != incoming.get("impersonate"):
        return False
    merged = dict(before)
    for key, value in candidate.items():
        if isinstance(value, dict) and isinstance(before.get(key), dict):
            value = {**before[key], **value}
        merged[key] = value
    payload["browser_profile"] = merged
    if "impersonate" in incoming:
        payload["impersonate"] = incoming["impersonate"]
    return True
