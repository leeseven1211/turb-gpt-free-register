"""Observe the upstream live VM and compare recorded device evidence layer by layer."""
from __future__ import annotations

import json
import subprocess
from copy import deepcopy

from .contracts import DeviceReplayError, tree_differences, validate_registration_snapshot
from . import session as replay_session
from .session import open_replayed_session


def observe_replayed_vm(session) -> dict:
    """Read the actual registration VM without loading SDK, credentials or a network."""
    from core.kernels.protocol.protocol_oss_2.upstream import sentinel_quickjs as upstream

    values = session.sentinel_kwargs()
    languages = [values["lang"]]
    for part in values["lang_full"].split(","):
        tag = part.split(";")[0].strip()
        if tag and tag not in languages:
            languages.append(tag)
    payload = {
        "action": "device_snapshot", "device_id": session.device_id,
        "user_agent": values["user_agent"],
        "screen_width": session.browser_profile["screen_width"],
        "screen_height": session.browser_profile["screen_height"],
        "language": values["lang"], "languages": languages,
        "platform": values["platform"], "vendor": values["vendor"],
        "hardware_concurrency": values["hardware_concurrency"],
        "max_touch_points": values["max_touch_points"],
        "device_pixel_ratio": values["device_pixel_ratio"], "timezone": values["timezone"],
    }
    if values["device_memory"] is not None:
        payload["device_memory"] = values["device_memory"]
    try:
        result = subprocess.run(
            [upstream._resolve_node_binary(), str(upstream._quickjs_script_path())],
            input=json.dumps(payload), text=True, capture_output=True, timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise DeviceReplayError("device_replay_vm_probe_unavailable",
                                detail={"exception_type": type(exc).__name__}) from None
    if result.returncode:
        raise DeviceReplayError("device_replay_vm_probe_failed",
                                detail={"exit_code": result.returncode})
    try:
        observation = json.loads(result.stdout)
    except (ValueError, TypeError):
        raise DeviceReplayError("device_replay_vm_probe_invalid_response") from None
    if not isinstance(observation, dict) or not isinstance(observation.get("vm_observation"), dict):
        raise DeviceReplayError("device_replay_vm_probe_invalid_response")
    return observation


def _http_comparison(expected: dict, live: dict, missing: list, differences: list) -> dict:
    missing_start, differences_start = len(missing), len(differences)
    compared_fields = 0
    source_requests = expected.get("requests") or []
    live_requests = live.get("requests") or []
    if not source_requests:
        missing.append("http.registration_observation")
    if not live_requests:
        missing.append("http.live_observation")
    for index, request in enumerate(source_requests):
        path = f"http.requests[{index}]"
        candidates = [
            item for item in live_requests if all(
                item.get(key) == request.get(key) for key in ("host", "request_category", "method")
            )
        ]
        if not candidates:
            missing.append(path + ".matching_live_request")
        headers = request.get("headers") or {}
        for name, expected_header in headers.items():
            header_path = path + ".headers." + name
            if expected_header.get("state") in {"not_observed", "unknown", None}:
                missing.append(header_path)
                continue
            actual = [item.get("headers", {}).get(name) for item in candidates]
            known = [item for item in actual if isinstance(item, dict)
                     and item.get("state") not in {"not_observed", "unknown", None}]
            if not known:
                missing.append(header_path + ".live")
            else:
                for actual_index, actual_header in enumerate(known):
                    compared_fields += 1
                    differences.extend(tree_differences(
                        expected_header, actual_header,
                        header_path if len(known) == 1 else f"{header_path}.live[{actual_index}]",
                    ))
        expected_emulation = request.get("emulation")
        if expected_emulation:
            for actual_index, candidate in enumerate(candidates):
                actual_emulation = candidate.get("emulation")
                if not actual_emulation:
                    missing.append(f"{path}.live[{actual_index}].emulation")
                elif actual_emulation != expected_emulation:
                    # Enum spellings can differ without selecting another profile.
                    clean = lambda value: str(value).removeprefix("Profile.").removeprefix("Emulation.").lower()
                    if clean(actual_emulation) != clean(expected_emulation):
                        differences.append({"field": f"{path}.live[{actual_index}].emulation",
                                            "expected": expected_emulation, "actual": actual_emulation})
    # Unknown source headers remain unknown without invalidating comparisons of
    # the known explicit source headers. A missing known scope/live header does.
    explicit_missing = any(
        item.endswith((".matching_live_request", ".live", ".emulation"))
        or item in {"http.registration_observation", "http.live_observation"}
        for item in missing[missing_start:]
    )
    explicit_matches = compared_fields > 0 and len(differences) == differences_start
    if expected.get("native_defaults_not_observed", True):
        missing.append("http.registration_native_defaults")
    if live.get("native_defaults_not_observed", True):
        missing.append("http.live_native_defaults")
    return {
        "observed": bool(live_requests),
        "scope": live.get("scope", "not_observed"),
        "wire_verified": False,
        "explicit_headers_match": explicit_matches,
        "comparison_complete": not explicit_missing and compared_fields > 0,
        "compared_header_observations": compared_fields,
        "registration_requests": len(source_requests), "live_requests": len(live_requests),
    }


def probe_snapshot(account: dict, snapshot: dict, *, session=None, proxy="",
                   live_http: dict | None = None, live_vm: dict | None = None) -> dict:
    """Probe construction, actual VM, and supplied dispatch/wire HTTP observations.

    No business HTTP is sent here. TLS verification requires independent controlled
    handshake evidence and is deliberately never inferred from this report.
    """
    report = {
        "ok": False, "strict_replay_verified": False,
        "source_replay_verified": False, "contract_matches": False,
        "missing": [], "differences": [], "mappings": [],
        "configuration": {"verified": False, "matches": False},
        "http": {"observed": False, "wire_verified": False},
        "vm": {"observed": False, "matches": False, "comparison_complete": False},
        "tls": {"verified": False, "status": "not_observed"},
    }
    owned_session = session is None
    try:
        validate_registration_snapshot(account, snapshot, replay_session.current_kernel_build()).require()
        if session is None:
            session = open_replayed_session(account, snapshot, proxy)
        else:
            # A supplied session must represent this exact immutable snapshot.
            if session.registration_snapshot != snapshot:
                raise DeviceReplayError("device_replay_probe_session_mismatch")
        if not isinstance(session.session, replay_session.WreqSession):
            raise DeviceReplayError("device_replay_probe_transport_mismatch")
        actual_emulation = replay_session._resolve_exact_emulation(str(session.session._emulation))
        if actual_emulation != session.replay_emulation:
            raise DeviceReplayError("device_replay_probe_emulation_mismatch")
        report["configuration"] = {
            "verified": True, "matches": True, "emulation": session.replay_emulation,
            "profile_driver": "protocol_oss_2",
        }
        report["mappings"] = deepcopy(session.replay_mappings)
        captured = session.device_capture.snapshot(
            device_id=session.device_id, emulation=session.replay_emulation,
        )
        if live_vm is None:
            observed = (captured.get("vm_observation") or {}).get("observations") or []
            if observed:
                last = observed[-1]
                live_vm = {"vm_observation": last["environment"], "vm_build": last.get("build") or {},
                           "observations": observed}
            else:
                live_vm = observe_replayed_vm(session)
        environment = live_vm.get("vm_observation") if isinstance(live_vm, dict) else None
        if not isinstance(environment, dict) or environment.get("observation_status") != "observed":
            report["missing"].append("vm.live_observation")
        else:
            vm_missing_start, vm_differences_start = len(report["missing"]), len(report["differences"])
            report["vm"] = {
                "observed": True, "environment": environment,
                "build": live_vm.get("vm_build") or {},
            }
            targets = (snapshot.get("vm_observation") or {}).get("observations") or []
            if not targets:
                report["missing"].append("vm.registration_observation")
            for index, target in enumerate(targets):
                saved = target.get("environment")
                if not isinstance(saved, dict) or saved.get("observation_status", "observed") != "observed":
                    report["missing"].append(f"vm.observations[{index}]")
                    continue
                report["differences"].extend(tree_differences(
                    saved, environment, f"vm.observations[{index}]",
                ))
                expected_build = target.get("build") or {}
                for name, value in expected_build.items():
                    if name not in report["vm"]["build"]:
                        report["missing"].append(f"vm.observations[{index}].build.{name}")
                    elif report["vm"]["build"][name] != value:
                        report["differences"].append({
                            "field": f"vm.observations[{index}].build.{name}",
                            "expected": value, "actual": report["vm"]["build"][name],
                        })
            report["vm"]["matches"] = bool(targets) and len(report["differences"]) == vm_differences_start
            report["vm"]["comparison_complete"] = bool(targets) and len(report["missing"]) == vm_missing_start
        if live_http is None:
            live_http = captured["http_observation"]
        report["http"] = _http_comparison(
            snapshot.get("http_observation") or {}, live_http,
            report["missing"], report["differences"],
        )
        report["missing"].append("tls.handshake_observation")
        report["missing"] = list(dict.fromkeys(report["missing"]))
        report["contract_matches"] = (
            report["configuration"]["matches"]
            and report["http"]["explicit_headers_match"]
            and report["http"]["comparison_complete"]
            and report["vm"]["matches"]
            and report["vm"]["comparison_complete"]
        )
        # This verifies only the explicitly observed source contract. Native HTTP
        # defaults and the complete TLS handshake remain separately unverified.
        report["source_replay_verified"] = report["contract_matches"]
        report["verification_scope"] = "source_build_and_observed_explicit_http_and_vm"
        report["ok"] = not report["differences"]
        return report
    except DeviceReplayError as exc:
        report["error"] = exc.code
        report["diagnostics"] = exc.detail
        report["missing"].extend(exc.detail.get("missing") or [])
        report["differences"].extend(exc.detail.get("differences") or [])
        return report
    finally:
        if owned_session and session is not None:
            session.close()
