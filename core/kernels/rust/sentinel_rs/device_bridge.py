"""Native device facts cross the bridge as one envelope, without projection."""
from __future__ import annotations

import copy
import json
from pathlib import Path


SNAPSHOT_FILENAME = "device_snapshot.json"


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
