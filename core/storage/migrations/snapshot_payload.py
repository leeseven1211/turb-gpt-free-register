"""设备历史证据迁移的解密、来源与摘要校验。"""
from __future__ import annotations

import json
from datetime import datetime

from cryptography.fernet import InvalidToken

from core.storage.accounts import device_snapshots as snapshots

_SOURCE = "legacy_account_device_profiles"
# Exact origins written by the actual protocol/Rust session cache paths.
# Legacy field backfills and ambiguous generic origins remain unknown.
# "protocol" identifies the Python operation engine, not protocol_oss_2
# registration provenance or a recoverable historical generator/build.
_SOURCE_DRIVERS = {"refresh_at_rust": "rust", "refresh_at": "protocol", "password_setup": "protocol"}
_MISSING_FIELDS = (
    "registration_driver", "profile_driver", "kernel_build", "generator_version",
    "device_id", "emulation", "raw_payload", "captured_at", "http_observation", "vm_observation",
)


def _missing(snapshot):
    return [name for name in _MISSING_FIELDS
            if snapshot.get(name) in (None, "", {}, [], "unknown")]

def _decode_source(row, cipher):
    email = str(row["email"] or "").strip().lower()
    if not email or row["normalized_email"] != email:
        return None, "account_binding_changed"
    try:
        value = json.loads(cipher.decrypt(row["encrypted_payload"].encode("ascii")).decode("utf-8"))
    except (InvalidToken, ValueError, UnicodeError, AttributeError):
        return None, "source_decryption_failed"
    if (not isinstance(value, dict) or type(value.get("version")) is not int
            or value["version"] != 1 or value.get("account_id") != row["id"]
            or value.get("email") != email or not isinstance(value.get("payload"), dict)):
        return None, "source_envelope_binding_invalid"
    payload = value["payload"]
    raw = payload.get("browser_profile")
    if not isinstance(raw, dict) or not raw:
        return None, "source_raw_payload_missing"
    updated = row["source_updated_at"]
    source_updated_at = updated.isoformat() if isinstance(updated, datetime) else None
    source_origin = row["source_origin"] if isinstance(row["source_origin"], str) else ""
    snapshot = {
        "capture_kind": "operation", "operation": "legacy_import",
        "registration_driver": row["registration_driver"] or None,
        "profile_driver": _SOURCE_DRIVERS.get(source_origin, "unknown"),
        "profile_source": _SOURCE, "kernel_build": None, "generator_version": None,
        "device_id": payload.get("device_id"), "emulation": payload.get("impersonate"),
        "raw_payload": raw, "captured_fields": sorted(raw),
        "http_observation": None, "vm_observation": None, "captured_at": None,
        "observation_status": "partial",
        "provenance": {
            "source_table": "account_device_profiles", "source_origin": source_origin,
            "source_updated_at": source_updated_at,
            "time_basis": "source_row_updated_not_capture",
            "field_sources": {
                "raw_payload": "account_device_profiles.payload.browser_profile",
                "device_id": "account_device_profiles.payload.device_id",
                "emulation": "account_device_profiles.payload.impersonate",
                "registration_driver": "registered_accounts.account_registration_driver",
                "profile_driver": "account_device_profiles.source_exact_origin",
            },
        },
    }
    try:
        return snapshots._snapshot(snapshot), None
    except snapshots.DeviceSnapshotError:
        return None, "source_device_fields_invalid"

def _safe_item(row, snapshot, status):
    return {
        "account_id": int(row["id"]), "source": _SOURCE,
        "registration_driver": snapshot["registration_driver"] if snapshot else row["registration_driver"],
        "profile_driver": snapshot["profile_driver"] if snapshot else "unknown",
        "missing_fields": _missing(snapshot or {}), "status": status,
        "digest": snapshots._digest(snapshot) if snapshot else None,
    }

def _decode_snapshot(row, account, cipher):
    email = str(account["email"] or "").strip().lower()
    if row["normalized_email"] != email:
        return None
    try:
        value = json.loads(cipher.decrypt(row["encrypted_payload"].encode("ascii")).decode("utf-8"))
        snapshot = value["snapshot"]
        if (value.get("version") != 1 or value.get("account_id") != account["id"]
                or value.get("email") != email or value.get("digest") != row["snapshot_digest"]
                or snapshots._digest(snapshot) != row["snapshot_digest"]
                or snapshot.get("capture_kind") != row["capture_kind"]
                or snapshot.get("profile_driver") != row["profile_driver"]
                or snapshot.get("registration_driver") != row["registration_driver"]):
            return None
        return snapshot
    except Exception:
        return None
