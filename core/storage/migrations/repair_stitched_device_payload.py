"""历史 protocol_oss_2 缝合设备画像的识别、上游纯净投影与三道门禁校验。"""
from __future__ import annotations

from copy import deepcopy
from typing import Any

from core.storage.accounts import device_profile_codec as codec
from . import device_support as shared

_SOURCE = "account_device_profiles_stitched_oss2_repair"
_POLICY_NAME = "oss2_upstream_projection_v1"

# 仅保留 protocol_oss_2 上游 Chrome 指纹原生 40 键，显式剥离前置 macOS 外壳残留 24 键。
_UPSTREAM_OSS2_CHROME_KEYS = frozenset({
    "akamai_fp", "browser_family", "browser_type", "client_hints_high_entropy",
    "country_code", "device_memory", "device_pixel_ratio", "fallback_impersonates",
    "fingerprint_id", "hardware_concurrency", "has_touch", "impersonate", "is_mobile",
    "lang", "lang_full", "languages", "locale", "max_touch_points",
    "navigator_platform", "navigator_vendor", "screen", "screen_height", "screen_width",
    "sec_ch_ua", "sec_ch_ua_arch", "sec_ch_ua_bitness", "sec_ch_ua_full_version_list",
    "sec_ch_ua_mobile", "sec_ch_ua_model", "sec_ch_ua_platform", "sec_ch_ua_platform_version",
    "timezone", "tls_fp", "ua_arch", "ua_bitness", "ua_full_version_list", "ua_model",
    "ua_platform_version", "user_agent", "viewport",
})
_POLICY = shared._digest({
    "version": 1,
    "policy": _POLICY_NAME,
    "upstream_keys": sorted(_UPSTREAM_OSS2_CHROME_KEYS),
})


def _validators():
    """延迟加载领域校验与投影模块，避免 CLI `--help` 阶段触发业务配置初始化。"""
    from config.browser import validate_browser_profile
    from core.accounts.device_profile_service import build_protocol_identity
    from core.registration._protocol_oss_2_projection import _project_protocol_oss_2_snapshot

    return validate_browser_profile, build_protocol_identity, _project_protocol_oss_2_snapshot


def manifest_contract() -> dict[str, Any]:
    return {"source": _SOURCE, "policy": _POLICY, "policy_name": _POLICY_NAME}


def is_stitched_oss2_profile(bp: Any) -> bool:
    """严格判定外层 macOS 壳 + 上游 Windows Chrome 指纹的缝合特征。"""
    if not isinstance(bp, dict) or not bp:
        return False
    validate_browser_profile, _, _ = _validators()
    if not validate_browser_profile(bp):
        return False
    return (
        bp.get("browser_os") == "macOS"
        and bp.get("navigator_platform") == "Win32"
        and "Windows NT" in str(bp.get("user_agent") or "")
        and bp.get("sec_ch_ua_platform") == '"Windows"'
        and bp.get("browser_type") == "chrome"
        and bool(str(bp.get("impersonate") or "").strip())
    )


def is_invalid_session_profile(bp: Any) -> bool:
    if not isinstance(bp, dict) or not bp:
        return False
    validate_browser_profile, _, _ = _validators()
    return bool(validate_browser_profile(bp))


def repair_envelope(
    envelope: Any,
    *,
    source: str,
    account_id: int,
    email: str,
    now_iso: str,
) -> tuple[dict | None, str | None, str | None, str | None]:
    """对单条缝合信封执行上游纯净重投影，三道门禁全过才返回新信封。"""
    if source != "legacy_extra_json":
        return None, "source_not_legacy_extra_json", None, None
    if (
        not isinstance(envelope, dict)
        or type(envelope.get("version")) is not int
        or envelope["version"] != 1
        or type(envelope.get("account_id")) is not int
        or envelope["account_id"] != account_id
        or envelope.get("email") != email
        or not isinstance(envelope.get("payload"), dict)
    ):
        return None, "envelope_binding_invalid", None, None

    payload = envelope["payload"]
    bp = payload.get("browser_profile")
    if not is_stitched_oss2_profile(bp):
        return None, "not_stitched", None, None

    validate_browser_profile, build_protocol_identity, project_oss2 = _validators()
    before_payload_sha256 = shared._digest(payload)
    raw_upstream = {k: deepcopy(v) for k, v in bp.items() if k in _UPSTREAM_OSS2_CHROME_KEYS}
    projected = project_oss2({
        "device_id": payload.get("device_id"),
        "profile_driver": "protocol_oss_2",
        "emulation": raw_upstream.get("impersonate") or payload.get("impersonate"),
        "raw_payload": raw_upstream,
    })
    if not isinstance(projected, dict):
        return None, "projection_failed", None, None

    repaired_payload = codec.device_fields(projected)
    for extra_key in ("profile_tier", "origin_kernel", "secondary_profiles"):
        if extra_key in payload:
            repaired_payload[extra_key] = deepcopy(payload[extra_key])

    provenance = deepcopy(envelope["provenance"]) if isinstance(envelope.get("provenance"), dict) else {}
    provenance.update({
        "stitched_profile_repaired_at": now_iso,
        "repair_policy": _POLICY_NAME,
        "repaired_from_payload_sha256": before_payload_sha256,
    })
    repaired_envelope = deepcopy(envelope)
    repaired_envelope["updated_at"] = now_iso
    repaired_envelope["payload"] = repaired_payload
    repaired_envelope["provenance"] = provenance

    if not codec.complete(repaired_payload):
        return None, "repaired_incomplete", None, None
    if validate_browser_profile(repaired_payload.get("browser_profile") or {}):
        return None, "repaired_validation_failed", None, None
    ident = build_protocol_identity(codec.project(repaired_envelope, source))
    if not ident or validate_browser_profile(ident["browser_profile"]):
        return None, "repaired_identity_failed", None, None

    after_payload_sha256 = shared._digest(repaired_payload)
    return repaired_envelope, None, before_payload_sha256, after_payload_sha256
