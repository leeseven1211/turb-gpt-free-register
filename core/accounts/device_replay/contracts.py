"""Strict registration replay contracts; ordinary account operations do not use these."""
from __future__ import annotations

import json
import math
import re
from copy import deepcopy
from dataclasses import dataclass, field
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from core.accounts.device_evidence import source_vm_evidence

class DeviceReplayError(RuntimeError):
    """A sanitized and machine-readable failure before a strict replay can proceed."""

    def __init__(self, code: str, *, detail: dict | None = None, stage="device_replay"):
        self.code = code
        self.cause_code = code
        self.stage = stage
        self.category = "device"
        self.retryable = False
        self.request_unknown = False
        self.detail = detail or {}
        super().__init__(code)


@dataclass
class ReplayValidation:
    ok: bool
    code: str = ""
    missing: list[str] = field(default_factory=list)
    differences: list[dict] = field(default_factory=list)
    mappings: list[dict] = field(default_factory=list)
    profile: dict = field(default_factory=dict, repr=False)

    def as_dict(self) -> dict:
        return {
            "ok": self.ok, "code": self.code,
            "missing": deepcopy(self.missing),
            "differences": deepcopy(self.differences),
            "mappings": deepcopy(self.mappings),
        }

    def require(self) -> "ReplayValidation":
        if not self.ok:
            raise DeviceReplayError(self.code, detail=self.as_dict())
        return self


def _account_driver(account: dict) -> Any:
    value = account.get("registration_driver")
    if value:
        return value
    extra = account.get("extra_json") or {}
    if isinstance(extra, str):
        try:
            extra = json.loads(extra)
        except (TypeError, ValueError):
            extra = {}
    return extra.get("registration_driver") if isinstance(extra, dict) else None


def tree_differences(expected: Any, actual: Any, path: str) -> list[dict]:
    """Report every changed leaf without flattening absent, null, zero or empty."""
    if isinstance(expected, dict) and isinstance(actual, dict):
        differences = []
        for key in sorted(set(expected) | set(actual)):
            name = f"{path}.{key}" if path else key
            if key not in expected:
                differences.append({"field": name, "expected_state": "absent", "actual": actual[key]})
            elif key not in actual:
                differences.append({"field": name, "expected": expected[key], "actual_state": "absent"})
            else:
                differences.extend(tree_differences(expected[key], actual[key], name))
        return differences
    if expected != actual or type(expected) is not type(actual):
        return [{"field": path, "expected": expected, "actual": actual}]
    return []


def validate_registration_snapshot(account: dict, snapshot: dict, current_build: dict) -> ReplayValidation:
    """Validate provenance and exact build; never repair or promote latest-profile data."""
    missing, differences, mappings = [], [], []
    snapshot = snapshot if isinstance(snapshot, dict) else {}
    account = account if isinstance(account, dict) else {}
    binding = snapshot.get("binding") if isinstance(snapshot.get("binding"), dict) else {}
    required = (
        "capture_kind", "operation", "email", "registration_driver", "profile_driver",
        "profile_source", "kernel_build", "generator_version", "device_id", "emulation",
        "raw_payload",
    )
    for name in required:
        value = binding.get("normalized_email") if name == "email" and binding else snapshot.get(name)
        if (value is None or value == "" or value == {}
                or isinstance(value, str) and value.strip().lower() in {"", "unknown", "not_observed", "unavailable"}):
            missing.append(name)
        elif name not in {"kernel_build", "raw_payload"} and not isinstance(value, str):
            differences.append({"field": name, "expected_state": "string", "actual_state": "invalid_type"})
    if not str(account.get("email") or "").strip():
        missing.append("account.email")
    account_driver = _account_driver(account)
    if not account_driver or account_driver == "unknown":
        missing.append("account.registration_driver")
    checks = {
        "capture_kind": "registration", "operation": "registration",
        "registration_driver": account_driver,
        "profile_driver": snapshot.get("registration_driver"),
        "profile_source": "upstream_registration",
    }
    for name, expected in checks.items():
        if name not in missing and snapshot.get(name) != expected:
            differences.append({"field": name, "expected": expected, "actual": snapshot.get(name)})
    if snapshot.get("profile_driver") and snapshot["profile_driver"] != "protocol_oss_2":
        differences.append({"field": "supported_profile_driver", "expected": "protocol_oss_2",
                            "actual": snapshot["profile_driver"]})
    email = str(binding.get("normalized_email") or snapshot.get("email") or "").strip().lower()
    if email and email != str(account.get("email") or "").strip().lower():
        # Email values are credentials-adjacent; diagnostics only need the mismatch.
        differences.append({"field": "email", "expected_state": "account_binding",
                            "actual_state": "different_binding"})
    if snapshot.get("account_id") is not None and account.get("id") is not None:
        if snapshot["account_id"] != account["id"]:
            differences.append({"field": "account_id", "expected_state": "account_binding",
                                "actual_state": "different_binding"})
    if binding:
        if account.get("id") is None:
            missing.append("account.id")
        if binding.get("account_id") is None:
            missing.append("binding.account_id")
        elif account.get("id") is not None and binding["account_id"] != account["id"]:
            differences.append({"field": "binding.account_id", "expected_state": "account_binding",
                                "actual_state": "different_binding"})
    build = snapshot.get("kernel_build")
    if isinstance(build, dict) and build:
        for name in ("implementation", "sources", "dependencies", "manifest_sha256"):
            if not build.get(name):
                missing.append("kernel_build." + name)
        if not isinstance(current_build, dict) or not current_build:
            missing.append("current_kernel_build")
        else:
            differences.extend(tree_differences(build, current_build, "kernel_build"))
        sources = build.get("sources")
        if not isinstance(sources, dict):
            differences.append({"field": "kernel_build.sources", "expected_state": "manifest_object",
                                "actual_state": "invalid_type"})
            sources = {}
        fingerprint_sha = sources.get(
            "core/kernels/protocol/protocol_oss_2/upstream/fingerprint.py",
        )
        if fingerprint_sha and "generator_version" not in missing:
            expected_version = f"sha256:{fingerprint_sha}"
            if snapshot.get("generator_version") != expected_version:
                differences.append({"field": "generator_version", "expected": expected_version,
                                    "actual": snapshot.get("generator_version")})
        dependencies = build.get("dependencies")
        if not isinstance(dependencies, dict) or not dependencies.get("wreq"):
            missing.append("kernel_build.dependencies.wreq")
    elif build:
        differences.append({"field": "kernel_build", "expected_state": "manifest_object",
                            "actual_state": "invalid_type"})
    raw = snapshot.get("raw_payload")
    profile = deepcopy(raw) if isinstance(raw, dict) else {}
    raw_required = (
        "user_agent", "lang", "lang_full", "browser_type", "hardware_concurrency",
        "device_pixel_ratio", "max_touch_points", "timezone",
    )
    for name in raw_required:
        if name not in profile or profile[name] is None or profile[name] == "":
            missing.append("raw_payload." + name)
    for name in ("user_agent", "lang", "lang_full", "browser_type", "timezone"):
        if name in profile and not isinstance(profile[name], str):
            differences.append({"field": "raw_payload." + name, "expected_state": "string",
                                "actual_state": "invalid_type"})
    if profile.get("timezone"):
        try:
            ZoneInfo(profile["timezone"])
        except (ValueError, TypeError, ZoneInfoNotFoundError):
            differences.append({"field": "raw_payload.timezone", "expected_state": "supported_IANA_zone",
                                "actual_state": "invalid_or_unsupported"})
    for target, source in (("platform", "navigator_platform"), ("vendor", "navigator_vendor")):
        if target not in profile:
            if source in profile:
                profile[target] = deepcopy(profile[source])
                mappings.append({"source": "raw_payload." + source, "target": target})
            else:
                missing.append("raw_payload." + source)
        if target in profile and not isinstance(profile[target], str):
            differences.append({"field": "raw_payload." + target, "expected_state": "string",
                                "actual_state": "invalid_type"})
        elif target == "platform" and not profile.get(target):
            missing.append("raw_payload." + target)
    for source, target in (("lang_full", "accept_language"), ("lang", "navigator_language")):
        if source in profile:
            profile[target] = deepcopy(profile[source])
            mappings.append({"source": "raw_payload." + source, "target": target})
    dimensions = None
    if "screen" in profile:
        match = re.fullmatch(r"(\d+)x(\d+)", str(profile["screen"]))
        if match and all(int(value) > 0 for value in match.groups()):
            dimensions = tuple(int(value) for value in match.groups())
        else:
            differences.append({"field": "raw_payload.screen", "expected_state": "positive_WIDTHxHEIGHT",
                                "actual_state": "invalid"})
    for index, name in enumerate(("screen_width", "screen_height")):
        if name not in profile:
            if dimensions:
                profile[name] = dimensions[index]
                mappings.append({"source": "raw_payload.screen", "target": name,
                                 "value": dimensions[index]})
            else:
                missing.append("raw_payload." + name)
        elif dimensions and profile[name] != dimensions[index]:
            differences.append({"field": "raw_payload." + name, "expected": dimensions[index],
                                "actual": profile[name]})
    viewport = profile.get("viewport")
    if isinstance(viewport, dict):
        for axis in ("width", "height"):
            if axis in viewport:
                profile["viewport_" + axis] = deepcopy(viewport[axis])
                mappings.append({"source": "raw_payload.viewport." + axis,
                                 "target": "viewport_" + axis})
    for name in ("screen_width", "screen_height", "hardware_concurrency", "device_pixel_ratio",
                 "max_touch_points", "device_memory"):
        if name not in profile:
            continue
        value = profile[name]
        try:
            valid = not isinstance(value, bool) and math.isfinite(float(value))
            valid = valid and (float(value) >= 0 if name == "max_touch_points" else float(value) > 0)
        except (TypeError, ValueError, OverflowError):
            valid = False
        if not valid:
            differences.append({"field": "raw_payload." + name, "expected_state": "valid_number",
                                "actual_state": "invalid"})
    if profile.get("browser_type") == "chrome":
        for name in ("sec_ch_ua", "sec_ch_ua_mobile", "sec_ch_ua_platform", "device_memory"):
            if name not in profile or profile[name] is None or profile[name] == "":
                missing.append("raw_payload." + name)
    vm_evidence = source_vm_evidence(snapshot)
    if not vm_evidence["eligible"]:
        missing.extend(vm_evidence["missing"])
    missing = list(dict.fromkeys(missing))
    ok = not missing and not differences
    return ReplayValidation(ok, "" if ok else "device_replay_snapshot_ineligible",
                            missing, differences, mappings, profile)
