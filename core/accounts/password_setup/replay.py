"""选择改密的来源内核；历史资料不足时不冒充严格重放。"""
from __future__ import annotations

import json
import hashlib
import re

from core.storage.accounts import device_snapshots
from core.accounts.device_evidence import source_http_observed, source_vm_evidence


class ReplaySelectionError(RuntimeError):
    def __init__(self, code: str, *, detail: dict | None = None):
        self.code = self.cause_code = code
        self.category = "device"
        self.retryable = False
        self.request_unknown = False
        self.detail = detail or {}
        super().__init__(code)


def registration_driver(account: dict) -> str:
    extra = account.get("extra_json") or {}
    if isinstance(extra, str):
        try:
            extra = json.loads(extra)
        except (TypeError, ValueError):
            extra = {}
    return str(account.get("registration_driver") or (
        extra.get("registration_driver") if isinstance(extra, dict) else ""
    ) or "")


def _source_metadata(snapshot: dict | None) -> dict:
    """Keep safe source facts apart from the snapshot eligible for execution."""
    if not isinstance(snapshot, dict):
        return {}
    vm = source_vm_evidence(snapshot)
    snapshot_id = snapshot.get("id")
    return {
        "registration_snapshot_present": True,
        "snapshot_id": snapshot_id if type(snapshot_id) is int and snapshot_id > 0 else None,
        "source_vm_observed": vm["eligible"],
        "source_vm_unobserved": list(dict.fromkeys([*vm["missing"], *vm["unobserved"]])),
        "source_http_explicit_headers_observed": source_http_observed(snapshot),
    }


def select_replay_context(account: dict, *, mode: str = "auto") -> dict:
    """仅消费独立的注册快照；自动模式缺证据时明确标记普通路径。"""
    if mode not in {"auto", "strict", "compatible"}:
        raise ReplaySelectionError("device_replay_mode_invalid")
    selection = {"mode": mode, "status": "compatible", "driver": "", "snapshot": None,
                 "reason": ""}
    if mode == "compatible":
        return selection
    driver = registration_driver(account)
    reason = ""
    detail = {}
    source_metadata = {}
    snapshot = None
    if driver not in {"protocol_oss_2", "sentinel_rs"}:
        reason = "registration_driver_not_supported" if driver else "registration_driver_missing"
    else:
        try:
            snapshot = device_snapshots.load_registration_snapshot(
                int(account["id"]), str(account["email"]),
            )
        except Exception:
            reason = "registration_snapshot_read_failed"
        if snapshot is None and not reason:
            reason = "registration_snapshot_missing"
    if isinstance(snapshot, dict):
        binding = snapshot.get("binding") or {}
        if (binding.get("account_id") != account.get("id")
                or binding.get("normalized_email") != str(account.get("email") or "").strip().lower()):
            reason = "registration_snapshot_binding_mismatch"
        elif (snapshot.get("capture_kind") != "registration"
              or snapshot.get("operation") != "registration"
              or snapshot.get("registration_driver") != driver
              or snapshot.get("profile_driver") != driver):
            reason = "registration_snapshot_source_mismatch"
        else:
            # Only an account-bound registration row may expose its safe ID.
            source_metadata = _source_metadata(snapshot)
            if any(not snapshot.get(key) for key in (
                "raw_payload", "device_id", "emulation", "kernel_build",
                "generator_version", "vm_observation", "profile_source",
            )):
                reason = "registration_snapshot_incomplete"
            else:
                vm_evidence = source_vm_evidence(snapshot)
                if not vm_evidence["eligible"]:
                    reason = vm_evidence["reason"]
                    detail = {"missing": vm_evidence["missing"]}
    elif snapshot is not None:
        reason = "registration_snapshot_invalid"
    if reason:
        if source_metadata:
            detail["source_metadata"] = source_metadata
        if mode == "strict":
            raise ReplaySelectionError(reason, detail=detail)
        return {**selection, "status": "unavailable", "reason": reason,
                "source_metadata": source_metadata}
    return {**selection, "status": "source_bound", "driver": driver, "snapshot": snapshot}


def public_replay_result(selection: dict) -> dict:
    snapshot = selection.get("snapshot") or {}
    metadata = selection.get("source_metadata")
    if not isinstance(metadata, dict):
        metadata = _source_metadata(snapshot) if snapshot else {}
    snapshot_id = metadata.get("snapshot_id")
    unobserved = metadata.get("source_vm_unobserved")
    unobserved = [
        item for item in unobserved
        if isinstance(item, str) and re.fullmatch(r"vm_observation(?:\.[A-Za-z0-9_]+|\[\d+\])*", item)
    ] if isinstance(unobserved, list) else []
    evidence = {
        "registration_snapshot_present": metadata.get("registration_snapshot_present") is True,
        "source_kernel_bound": selection.get("status") == "source_bound",
        "source_vm_observed": metadata.get("source_vm_observed") is True,
        "source_vm_unobserved": unobserved,
        "source_http_explicit_headers_observed": metadata.get("source_http_explicit_headers_observed") is True,
        "source_vm_match_verified": False,
        "source_http_match_verified": False,
        "full_tls_equivalence_verified": False,
    }
    if selection.get("reason"):
        evidence["reason"] = selection["reason"]
    return {
        "replay_mode": selection["mode"],
        "replay_status": selection["status"],
        "replay_driver": selection.get("driver") or "",
        "replay_snapshot_id": snapshot_id if type(snapshot_id) is int and snapshot_id > 0 else None,
        "replay_evidence": evidence,
    }


def recovery_provenance(selection: dict) -> dict | None:
    """把候选绑定到实际读取的不可变注册证据，不保存原始设备或凭据。"""
    snapshot = selection.get("snapshot")
    if not isinstance(snapshot, dict):
        return None
    if (type(snapshot.get("id")) is not int or not snapshot.get("digest")
            or not isinstance(snapshot.get("kernel_build"), dict) or not snapshot.get("device_id")):
        raise ReplaySelectionError("registration_snapshot_provenance_missing")
    canonical_build = json.dumps(snapshot["kernel_build"], ensure_ascii=False, sort_keys=True,
                                 separators=(",", ":"), allow_nan=False)
    return {
        "mode": selection["mode"], "driver": selection["driver"],
        "registration_snapshot_id": snapshot["id"], "snapshot_digest": snapshot["digest"],
        "kernel_build_digest": hashlib.sha256(canonical_build.encode("utf-8")).hexdigest(),
        "device_id_digest": hashlib.sha256(snapshot["device_id"].encode("utf-8")).hexdigest(),
        "generator_version": snapshot.get("generator_version"), "emulation": snapshot.get("emulation"),
    }


def select_recovery_replay_context(account: dict, recovered, *, mode: str) -> dict:
    """恢复候选沿用当时的来源，缺失历史来源的候选不被补写为严格执行。"""
    if mode not in {"auto", "strict", "compatible"}:
        raise ReplaySelectionError("device_replay_mode_invalid")
    if recovered is None:
        selection = select_replay_context(account, mode=mode)
        selection["recovery_provenance"] = recovery_provenance(selection)
        return selection
    prior = getattr(recovered, "device_replay_provenance", None)
    if not isinstance(prior, dict):
        if mode == "strict":
            raise ReplaySelectionError("recovery_source_binding_missing")
        return {
            "mode": mode, "status": "legacy_recovery", "driver": "", "snapshot": None,
            "reason": "historical_recovery_source_unknown", "recovery_provenance": None,
        }
    selection = select_replay_context(account, mode="strict")
    source = recovery_provenance({**selection, "mode": prior.get("mode") or "strict"})
    from core.storage.accounts.password_recovery import (
        PasswordRecoveryError, validate_device_replay_provenance,
    )

    try:
        validate_device_replay_provenance(prior, source)
    except PasswordRecoveryError as exc:
        raise ReplaySelectionError(exc.code) from None
    return {**selection, "mode": mode, "recovery_provenance": source}
