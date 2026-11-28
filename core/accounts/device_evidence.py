"""Read-only eligibility of captured source facts, independent of execution kernels."""
from __future__ import annotations

import math
import re


_DEVICE_HEADERS = frozenset({
    "user-agent", "accept-language", "sec-ch-ua", "sec-ch-ua-mobile", "sec-ch-ua-platform",
    "sec-ch-ua-full-version-list", "sec-ch-ua-full-version", "sec-ch-ua-arch",
    "sec-ch-ua-bitness", "sec-ch-ua-model", "sec-ch-ua-platform-version",
    "sec-ch-ua-wow64", "sec-ch-ua-form-factors",
})
_HTTP_SCOPES = (
    "transport_dispatch_explicit_headers", "transport_dispatch_effective_device_headers",
)


def _number(value, *, positive=False) -> bool:
    return (isinstance(value, (int, float)) and not isinstance(value, bool)
            and math.isfinite(value) and (value > 0 if positive else value >= 0))


def _core_fields(environment: dict, path: str, *, native: bool) -> list[str]:
    missing = []
    nav = environment.get("navigator")
    nav = nav if isinstance(nav, dict) else {}
    for name in ("userAgent", "platform", "vendor", "language"):
        value = nav.get(name)
        if not isinstance(value, str) or (name != "vendor" and not value.strip()):
            missing.append(f"{path}.navigator.{name}")
    languages = nav.get("languages")
    if (not isinstance(languages, list) or not languages
            or any(not isinstance(value, str) or not value.strip() for value in languages)):
        missing.append(f"{path}.navigator.languages")
    for name in ("hardwareConcurrency", "maxTouchPoints"):
        if not _number(nav.get(name), positive=name == "hardwareConcurrency"):
            missing.append(f"{path}.navigator.{name}")
    memory = nav.get("deviceMemory")
    if native:
        memory_valid = _number(memory, positive=True)
    else:
        memory_valid = isinstance(memory, dict) and (
            memory.get("state") == "undefined"
            or memory.get("state") == "value" and _number(memory.get("value"), positive=True)
        )
    if not memory_valid:
        missing.append(f"{path}.navigator.deviceMemory")
    for section, names in (
        ("screen", ("width", "height", "availWidth", "availHeight", "colorDepth", "pixelDepth")),
        ("window", ("innerWidth", "innerHeight", "outerWidth", "outerHeight", "devicePixelRatio")),
    ):
        values = environment.get(section)
        values = values if isinstance(values, dict) else {}
        for name in names:
            if not _number(values.get(name), positive=name in {"width", "height", "devicePixelRatio"}):
                missing.append(f"{path}.{section}.{name}")
    webgl = environment if native else environment.get("webgl")
    webgl = webgl if isinstance(webgl, dict) else {}
    for name in (("webgl_vendor", "webgl_renderer") if native else ("vendor", "renderer")):
        if not isinstance(webgl.get(name), str) or not webgl[name].strip():
            missing.append(f"{path}.{'' if native else 'webgl.'}{name}")
    return missing


def source_vm_evidence(snapshot: dict) -> dict:
    """Require an observed original challenge VM, not a configured/offline VM.

    This grants source execution eligibility only. It never says a replay's live
    VM, HTTP headers or TLS handshake matched those source facts.
    """
    vm = snapshot.get("vm_observation") if isinstance(snapshot, dict) else None
    result = {"eligible": False, "reason": "registration_vm_observation_unavailable",
              "missing": [], "unobserved": []}
    if not isinstance(vm, dict) or not vm:
        return {**result, "missing": ["vm_observation"]}
    driver = snapshot.get("profile_driver")
    if driver == "sentinel_rs":
        if vm.get("observation_status") not in ("complete", "observed", "partial"):
            return {**result, "missing": ["vm_observation.observation_status"]}
        scope_missing = []
        if vm.get("observation_scope") != "sentinel_vm_device_allowlist":
            scope_missing.append("vm_observation.observation_scope")
        if vm.get("execution_status") not in ("challenge_executed", "collector_snapshot_executed"):
            scope_missing.append("vm_observation.execution_status")
        if scope_missing:
            return {**result, "reason": "registration_vm_source_scope_unavailable", "missing": scope_missing}
        missing = _core_fields(vm, "vm_observation", native=True)
        if missing:
            return {**result, "reason": "registration_vm_fields_unavailable", "missing": missing}
        timezone = vm.get("timezone_iana")
        unobserved = [] if vm.get("timezone_status") == "observed" and isinstance(timezone, str) and timezone else [
            "vm_observation.timezone_iana",
        ]
        return {**result, "eligible": True, "reason": "", "unobserved": unobserved,
                "source_scope": vm["execution_status"]}
    if driver != "protocol_oss_2":
        return {**result, "reason": "registration_vm_source_driver_unsupported",
                "missing": ["vm_observation.supported_profile_driver"]}
    if vm.get("status") not in ("observed", "partial"):
        return {**result, "missing": ["vm_observation.status"]}
    events = vm.get("observations")
    if not isinstance(events, list) or not events:
        return {**result, "missing": ["vm_observation.observations"]}
    failures = []
    scoped_events = 0
    for index, event in enumerate(events):
        path = f"vm_observation.observations[{index}]"
        if not isinstance(event, dict) or event.get("action") not in ("requirements", "solve"):
            failures.append(path + ".action")
            continue
        scoped_events += 1
        environment = event.get("environment")
        if not isinstance(environment, dict) or environment.get("observation_status") not in ("observed", "partial"):
            failures.append(path + ".environment.observation_status")
            continue
        build = event.get("build")
        build = build if isinstance(build, dict) else {}
        missing = [
            path + ".build." + name for name in ("script_sha256", "sdk_sha256")
            if not isinstance(build.get(name), str) or not re.fullmatch(r"[a-fA-F0-9]{64}", build[name])
        ]
        missing.extend(_core_fields(environment, path + ".environment", native=False))
        if missing:
            failures.extend(missing)
            continue
        timezone = environment.get("timezone")
        timezone = timezone if isinstance(timezone, dict) else {}
        unobserved = []
        if not isinstance(timezone.get("name"), str) or not timezone["name"].strip():
            unobserved.append(path + ".environment.timezone.name")
        offset = timezone.get("offset_minutes")
        if not isinstance(offset, (int, float)) or isinstance(offset, bool) or not math.isfinite(offset):
            unobserved.append(path + ".environment.timezone.offset_minutes")
        return {**result, "eligible": True, "reason": "", "unobserved": unobserved,
                "source_scope": event["action"], "source_event_index": index}
    return {**result, "reason": ("registration_vm_fields_unavailable" if scoped_events
                                else "registration_vm_source_scope_unavailable"),
            "missing": list(dict.fromkeys(failures))}


def source_http_observed(snapshot: dict) -> bool:
    """Report known source dispatch facts; never infer wire or replay equality."""
    http = snapshot.get("http_observation") if isinstance(snapshot, dict) else None
    if not isinstance(http, dict):
        return False
    status = http.get("status", http.get("observation_status"))
    if status not in ("observed", "partial") or http.get("scope") not in _HTTP_SCOPES:
        return False
    requests = http.get("requests")
    if not isinstance(requests, list):
        return False
    for request in requests:
        if not isinstance(request, dict) or not isinstance(request.get("headers"), dict):
            continue
        for name, fact in request["headers"].items():
            if not isinstance(name, str) or name.lower() not in _DEVICE_HEADERS or not isinstance(fact, dict):
                continue
            state, value = fact.get("state"), fact.get("value")
            if isinstance(value, str) and (
                state == "sent_value" and value != "" or state == "sent_empty" and value == ""
            ):
                return True
    return False
