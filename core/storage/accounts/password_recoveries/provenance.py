"""密码恢复的设备来源和已认证会话绑定校验。"""
from __future__ import annotations

import hashlib
import json

from core.storage.accounts.password_recoveries.storage import PasswordRecoveryError, _Owner


def _protocol_session_digest(protocol_session: dict) -> str:
    material = json.dumps(
        protocol_session,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _json_digest(value) -> str:
    material = json.dumps(value, ensure_ascii=False, sort_keys=True,
                          separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def _text_digest(value: str) -> str:
    return hashlib.sha256(str(value).encode("utf-8")).hexdigest()


def _normalize_device_replay_provenance(value: dict | None, *, required: bool = False) -> dict | None:
    """Normalize a source marker without accepting a partial source identity."""
    if value is None:
        if required:
            raise PasswordRecoveryError("recovery_source_binding_invalid")
        return None
    if not isinstance(value, dict):
        raise PasswordRecoveryError("recovery_source_binding_invalid")
    source = value.get("_registration_replay") if isinstance(value.get("_registration_replay"), dict) else value
    if not isinstance(source, dict):
        raise PasswordRecoveryError("recovery_source_binding_invalid")
    driver = str(source.get("driver") or source.get("profile_driver") or "").strip()
    snapshot_id = source.get("registration_snapshot_id", source.get("snapshot_id"))
    digest = str(source.get("snapshot_digest", source.get("digest") or "")).strip().lower()
    build = source.get("kernel_build")
    build_digest = str(source.get("kernel_build_digest") or "").strip().lower()
    if not build_digest and isinstance(build, dict) and build:
        build_digest = _json_digest(build)
    device_id = str(source.get("device_id") or "").strip()
    device_id_digest = str(source.get("device_id_digest") or "").strip().lower()
    if not device_id_digest and device_id:
        device_id_digest = _text_digest(device_id)
    if (not driver or type(snapshot_id) is not int or snapshot_id < 1
            or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest)
            or len(build_digest) != 64
            or any(ch not in "0123456789abcdef" for ch in build_digest)):
        raise PasswordRecoveryError("recovery_source_binding_invalid")
    if device_id_digest and (
            len(device_id_digest) != 64
            or any(ch not in "0123456789abcdef" for ch in device_id_digest)):
        raise PasswordRecoveryError("recovery_source_binding_invalid")
    mode = source.get("mode")
    mode = str(mode).strip() if mode is not None else None
    marker = {
        "mode": mode,
        "driver": driver,
        "registration_snapshot_id": snapshot_id,
        "snapshot_digest": digest,
        "kernel_build_digest": build_digest,
    }
    if device_id_digest:
        marker["device_id_digest"] = device_id_digest
    if "generator_version" in source:
        marker["generator_version"] = source["generator_version"]
    if "emulation" in source:
        marker["emulation"] = source["emulation"]
    return marker


def _same_device_replay_provenance(left: dict | None, right: dict | None) -> bool:
    if left is None or right is None:
        return left is right
    keys = (
        "driver", "registration_snapshot_id", "snapshot_digest",
        "kernel_build_digest", "device_id_digest", "generator_version", "emulation",
    )
    if any(left.get(key) != right.get(key) for key in keys):
        return False
    return not left.get("mode") or not right.get("mode") or left["mode"] == right["mode"]


def validate_device_replay_provenance(
    actual: dict | None,
    expected: dict,
) -> dict:
    """校验已持久化来源；旧无来源候选不会被本次调用补绑定。"""
    actual_marker = _normalize_device_replay_provenance(actual, required=False)
    expected_marker = _normalize_device_replay_provenance(expected, required=True)
    if actual_marker is None:
        raise PasswordRecoveryError("recovery_source_binding_missing")
    if not _same_device_replay_provenance(actual_marker, expected_marker):
        raise PasswordRecoveryError("recovery_source_binding_conflict")
    return expected_marker


def _session_context(identity: _Owner, access_token: str, session_info: dict) -> dict:
    from core.accounts.plans.client import token_claims

    if (not str(access_token or "").strip() or not isinstance(session_info, dict)):
        raise PasswordRecoveryError("session_context_invalid")
    user = session_info.get("user")
    account_info = session_info.get("account") or {}
    if (not isinstance(user, dict) or not isinstance(account_info, dict)
            or str(user.get("email") or "").strip().casefold() != identity.email
            or str(session_info.get("accessToken") or "").strip() != str(access_token).strip()):
        raise PasswordRecoveryError("session_context_invalid")
    try:
        claims = token_claims(access_token)
    except (TypeError, ValueError, AttributeError):
        raise PasswordRecoveryError("session_context_invalid") from None
    if ((claims.get("email") and str(claims["email"]).strip().casefold() != identity.email)
            or (claims.get("user_id") and str(claims["user_id"]) != str(user.get("id") or ""))
            or (claims.get("account_id") and str(claims["account_id"]) != str(account_info.get("id") or ""))):
        raise PasswordRecoveryError("session_context_invalid")
    return claims


def _validate_registration_replay_session(
    protocol_session: dict,
    session_info: dict,
    identity: _Owner,
    expected_provenance: dict,
    *,
    conn=None,
) -> None:
    from core.storage.accounts import device_snapshots

    source = protocol_session.get("_registration_replay")
    source_binding = source.get("binding") if isinstance(source, dict) else None
    if (not isinstance(source_binding, dict)
            or source_binding.get("account_id") != identity.account_id
            or str(source_binding.get("normalized_email") or "").strip().casefold() != identity.email):
        raise PasswordRecoveryError("protocol_session_invalid")
    try:
        replay = _normalize_device_replay_provenance(source, required=True)
    except PasswordRecoveryError:
        raise PasswordRecoveryError("protocol_session_invalid") from None
    if not _same_device_replay_provenance(replay, expected_provenance):
        raise PasswordRecoveryError("protocol_session_invalid")
    snapshot = device_snapshots.load_registration_snapshot(
        identity.account_id, identity.email, conn=conn,
    )
    if (not isinstance(snapshot, dict)
            or snapshot.get("id") != replay["registration_snapshot_id"]
            or snapshot.get("digest") != replay["snapshot_digest"]):
        raise PasswordRecoveryError("protocol_session_invalid")
    metadata = device_snapshots.list_snapshot_metadata(
        identity.account_id, identity.email, conn=conn,
    )
    metadata_row = next(
        (item for item in metadata if item.get("id") == replay["registration_snapshot_id"]),
        None,
    )
    if not isinstance(metadata_row, dict) or metadata_row.get("digest") != replay["snapshot_digest"]:
        raise PasswordRecoveryError("protocol_session_invalid")
    binding = snapshot.get("binding") or {}
    snapshot_registration_driver = str(snapshot.get("registration_driver") or "").strip()
    snapshot_profile_driver = str(snapshot.get("profile_driver") or "").strip()
    source_profile_driver = str(source.get("profile_driver") or "").strip()

    def same_driver(left: str, right: str) -> bool:
        aliases = {"rust", "sentinel_rs"}
        left = left.casefold()
        right = right.casefold()
        return left == right or (left in aliases and right in aliases)

    if (binding.get("account_id") != identity.account_id
            or binding.get("normalized_email") != identity.email
            or not snapshot_registration_driver
            or not snapshot_profile_driver
            or not same_driver(snapshot_registration_driver, replay["driver"])
            or (source_profile_driver
                and not same_driver(snapshot_profile_driver, source_profile_driver))):
        raise PasswordRecoveryError("protocol_session_invalid")
    if replay.get("device_id_digest") and (
            _text_digest(str(snapshot.get("device_id") or "")) != replay["device_id_digest"]):
        raise PasswordRecoveryError("protocol_session_invalid")
    if replay.get("kernel_build_digest") != _json_digest(snapshot.get("kernel_build")):
        raise PasswordRecoveryError("protocol_session_invalid")
    for key in ("generator_version", "emulation"):
        if key in replay and replay[key] != snapshot.get(key):
            raise PasswordRecoveryError("protocol_session_invalid")
    device_id = protocol_session.get("device_id")
    profile = protocol_session.get("browser_profile")
    if (not isinstance(device_id, str) or not device_id.strip()
            or device_id != str(snapshot.get("device_id") or "")
            or not isinstance(profile, dict)
            or profile != (snapshot.get("raw_payload") or {})):
        raise PasswordRecoveryError("protocol_session_invalid")


def _validate_protocol_session(
    protocol_session: dict,
    session_info: dict,
    identity: _Owner,
    expected_provenance: dict | None = None,
    *,
    conn=None,
) -> None:
    if not isinstance(protocol_session, dict):
        raise PasswordRecoveryError("protocol_session_invalid")
    device_id = protocol_session.get("device_id")
    profile = protocol_session.get("browser_profile")
    cookies = protocol_session.get("cookies")
    if (not isinstance(device_id, str) or not device_id.strip()
            or not isinstance(profile, dict)
            or not isinstance(cookies, list) or not cookies):
        raise PasswordRecoveryError("protocol_session_invalid")
    if not any(
        isinstance(item, dict)
        and str(item.get("name") or "").strip()
        and isinstance(item.get("value"), str)
        and str(item.get("value") or "").strip()
        and str(item.get("domain") or "").strip().lower().lstrip(".") == "chatgpt.com"
        and str(item.get("name") or "").startswith("__Secure-next-auth.session-token")
        for item in cookies
    ):
        raise PasswordRecoveryError("protocol_session_invalid")
    user = session_info.get("user") or {}
    account_info = session_info.get("account") or {}
    if (str(protocol_session.get("user_id") or "") != str(user.get("id") or "")
            or str(protocol_session.get("chatgpt_account_id") or "") != str(account_info.get("id") or "")):
        raise PasswordRecoveryError("protocol_session_invalid")
    if protocol_session.get("_registration_replay") is not None:
        if expected_provenance is None:
            raise PasswordRecoveryError("protocol_session_invalid")
        _validate_registration_replay_session(
            protocol_session, session_info, identity, expected_provenance, conn=conn,
        )
        return
    if expected_provenance is not None:
        raise PasswordRecoveryError("protocol_session_invalid")
    if not {"screen_width", "screen_height", "device_pixel_ratio",
            "hardware_concurrency", "device_memory", "js_heap_size_limit"}.issubset(profile):
        raise PasswordRecoveryError("protocol_session_invalid")
