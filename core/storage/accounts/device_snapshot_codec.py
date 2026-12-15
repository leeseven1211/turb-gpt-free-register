# -*- coding: utf-8 -*-
"""设备快照的验证、规范编码和加密绑定验证。"""
from __future__ import annotations

import hashlib
import json
import math
import re
from datetime import datetime

from core.storage.runtime_config import decrypt_private_text

_FIELDS = (
    "capture_kind", "operation", "registration_driver", "profile_driver",
    "profile_source", "kernel_build", "generator_version", "device_id",
    "emulation", "raw_payload", "captured_fields", "http_observation",
    "vm_observation", "captured_at", "observation_status",
)
_CREDENTIAL_KEYS = frozenset({
    "authorization", "proxy_authorization", "cookie", "cookies", "set_cookie",
    "token", "tokens", "access_token", "refresh_token", "id_token",
    "session", "sessions", "session_token", "session_cookie", "session_id",
    "otp", "otp_code", "verification_code", "password", "passwords",
    "current_password", "new_password", "client_secret", "api_key",
    "code_verifier", "code_challenge", "csrf_token", "auth_code", "proxy",
    "proxy_url", "code_url", "debugger_address", "webdriver_url", "ws_endpoint",
})
_PRIVATE_NAMES = frozenset(key.replace("_", "") for key in _CREDENTIAL_KEYS)
_DEVICE_HEADERS = frozenset({
    "user-agent", "accept-language", "sec-ch-ua", "sec-ch-ua-mobile",
    "sec-ch-ua-platform", "sec-ch-ua-platform-version", "sec-ch-ua-arch",
    "sec-ch-ua-bitness", "sec-ch-ua-model", "sec-ch-ua-full-version",
    "sec-ch-ua-full-version-list", "sec-ch-ua-wow64", "sec-ch-ua-form-factors",
})
_HTTP_CONTAINERS = frozenset({"headers", "request_headers", "sent_headers", "observed_headers"})
_HTTP_SCOPES = frozenset({
    "scope", "site", "origin", "request_kind", "request_category", "status",
    "observation_scope", "observation_status", "observed_at", "captured_at",
    "host", "method", "emulation", "native_defaults_not_observed",
    "wire_verified",
})


class DeviceSnapshotError(ValueError):
    """A sanitized snapshot contract error; never includes supplied values."""


class DeviceSnapshotConflict(DeviceSnapshotError):
    """A different registration snapshot already exists for this identity."""


def _credential_key(key: str) -> bool:
    normalized = key.strip().strip("'\"").lower().replace("-", "_")
    return (normalized.replace("_", "") in _PRIVATE_NAMES or normalized.startswith("react_")
            or normalized.startswith("__react"))


def _device_tree(value):
    """Copy JSON without coercion, removing only explicitly named credentials."""
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise DeviceSnapshotError("device_snapshot_invalid_json_key")
        return {key: _device_tree(item) for key, item in value.items()
                if not _credential_key(key)}
    if isinstance(value, list):
        return [_device_tree(item) for item in value]
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    raise DeviceSnapshotError("device_snapshot_invalid_json_value")


def _http_scope(value):
    if isinstance(value, dict):
        return {key: _http_scope(item) for key, item in value.items()
                if key in _HTTP_SCOPES}
    if isinstance(value, list):
        return [_http_scope(item) for item in value]
    return _device_tree(value)


def _http_observation(value):
    """Keep scope and actual device-header states, never arbitrary HTTP data."""
    if value is None:
        return None
    if isinstance(value, list):
        return [_http_observation(item) for item in value]
    if not isinstance(value, dict):
        raise DeviceSnapshotError("device_snapshot_invalid_http_observation")
    result = {}
    for key, item in value.items():
        if key.lower() in _DEVICE_HEADERS:
            result[key] = _device_tree(item)
        elif key in _HTTP_CONTAINERS and isinstance(item, dict):
            result[key] = {
                header: _device_tree(state) for header, state in item.items()
                if header.lower() in _DEVICE_HEADERS
            }
        elif key in {"requests", "observations"}:
            result[key] = _http_observation(item)
        elif key == "diagnostics" and isinstance(item, list):
            result[key] = [{
                name: text for name, text in entry.items()
                if name in {"code", "error_type", "type"} and isinstance(text, str)
                and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", text)
            } for entry in item if isinstance(entry, dict)]
        elif key in {"host", "method", "emulation"}:
            if isinstance(item, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{0,255}", item):
                result[key] = item
        elif key in _HTTP_SCOPES:
            result[key] = _http_scope(item)
    return result


def _canonical(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _digest(value: dict) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _capture_time(value):
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise DeviceSnapshotError("device_snapshot_invalid_captured_at")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError()
        return parsed
    except ValueError:
        raise DeviceSnapshotError("device_snapshot_invalid_captured_at") from None


def _snapshot(source: dict) -> dict:
    if not isinstance(source, dict):
        raise DeviceSnapshotError("device_snapshot_invalid_envelope")
    payload = {key: _device_tree(source.get(key)) for key in _FIELDS}
    if payload["capture_kind"] not in ("registration", "operation"):
        raise DeviceSnapshotError("device_snapshot_invalid_capture_kind")
    for field in ("operation", "profile_driver", "profile_source", "observation_status"):
        if not isinstance(payload[field], str) or not payload[field].strip():
            raise DeviceSnapshotError("device_snapshot_missing_" + field)
    # 只在新增时拦截矛盾证据，旧版已保存快照的解码和摘要计算保持不变。
    if (payload["capture_kind"] == "registration") != (payload["operation"] == "registration"):
        raise DeviceSnapshotError("device_snapshot_operation_mismatch")
    if not isinstance(payload["raw_payload"], dict) or not payload["raw_payload"]:
        raise DeviceSnapshotError("device_snapshot_missing_raw_payload")
    fields = payload["captured_fields"]
    if not isinstance(fields, list) or not fields or any(not isinstance(item, str) for item in fields):
        raise DeviceSnapshotError("device_snapshot_missing_captured_fields")
    payload["captured_fields"] = [
        field for field in fields if not any(_credential_key(part) for part in re.split(r"[.\[\]]", field))
    ]
    if not payload["captured_fields"]:
        raise DeviceSnapshotError("device_snapshot_missing_captured_fields")
    for field in ("registration_driver", "device_id", "emulation"):
        if payload[field] is not None and not isinstance(payload[field], str):
            raise DeviceSnapshotError("device_snapshot_invalid_" + field)
    if payload["vm_observation"] is not None and not isinstance(payload["vm_observation"], dict):
        raise DeviceSnapshotError("device_snapshot_invalid_vm_observation")
    payload["http_observation"] = _http_observation(payload["http_observation"])
    if "provenance" in source:
        if not isinstance(source["provenance"], dict):
            raise DeviceSnapshotError("device_snapshot_invalid_provenance")
        payload["provenance"] = _device_tree(source["provenance"])
    _capture_time(payload["captured_at"])
    return payload


def _metadata(row: dict, snapshot: dict) -> dict:
    metadata = {
        key: snapshot[key] for key in (
            "capture_kind", "operation", "registration_driver", "profile_driver",
            "profile_source", "kernel_build", "generator_version", "emulation",
            "captured_at", "observation_status", "captured_fields",
        )
    }
    metadata.update(
        id=int(row["id"]), digest=row["snapshot_digest"],
        missing_fields=[key for key in _FIELDS if snapshot[key] in (None, "", {}, [])],
        device_id_sha256=(hashlib.sha256(snapshot["device_id"].encode("utf-8")).hexdigest()
                          if snapshot["device_id"] is not None else None),
    )
    return metadata


def _decode(row: dict, account_id: int, email: str) -> dict | None:
    try:
        wrapper = json.loads(decrypt_private_text(row["encrypted_payload"]))
        snapshot = wrapper["snapshot"]
        if (wrapper.get("version") != 1 or wrapper.get("account_id") != account_id
                or wrapper.get("email") != email or not isinstance(snapshot, dict)
                or wrapper.get("digest") != row["snapshot_digest"]
                or _digest(snapshot) != row["snapshot_digest"]
                or snapshot.get("capture_kind") != row["capture_kind"]
                or snapshot.get("registration_driver") != row["registration_driver"]
                or snapshot.get("profile_driver") != row["profile_driver"]):
            return None
        return snapshot
    except Exception:
        # Corruption or a wrong key cannot reveal ciphertext or private values.
        return None
