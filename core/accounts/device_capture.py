"""Best-effort device evidence, separate from mutable authentication sessions."""
from __future__ import annotations

import hashlib
import importlib.metadata
import json
import logging
import re
import threading
from contextlib import nullcontext
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

logger = logging.getLogger(__name__)
_ROOT = Path(__file__).resolve().parents[2]
_HEADERS = (
    "user-agent", "accept-language", "sec-ch-ua", "sec-ch-ua-mobile",
    "sec-ch-ua-platform", "sec-ch-ua-full-version-list", "sec-ch-ua-arch",
    "sec-ch-ua-bitness", "sec-ch-ua-model", "sec-ch-ua-platform-version",
    "sec-ch-ua-full-version", "sec-ch-ua-wow64", "sec-ch-ua-form-factors",
)
_PRIVATE_FIELDS = frozenset({
    "authorization", "proxy_authorization", "cookie", "cookies", "set_cookie",
    "token", "tokens", "access_token", "refresh_token", "id_token",
    "session", "sessions", "session_token", "session_cookie", "session_id",
    "otp", "otp_code", "verification_code", "password", "passwords",
    "current_password", "new_password", "client_secret", "api_key",
    "code_verifier", "code_challenge", "csrf_token", "auth_code", "proxy",
    "proxy_url", "code_url", "debugger_address", "webdriver_url", "ws_endpoint",
})
_SOURCES = {
    "protocol_oss_2": (
        "core/kernels/protocol/protocol_oss_2/upstream/fingerprint.py",
        "core/kernels/protocol/protocol_oss_2/upstream/http_client_wreq.py",
        "core/kernels/protocol/protocol_oss_2/upstream/sentinel_quickjs.py",
        "core/kernels/protocol/protocol_oss_2/upstream/openai_sentinel_quickjs.js",
        "core/kernels/protocol/protocol_oss_2/upstream/auth_flow.py",
        "core/kernels/protocol/protocol_oss_2/registration/runner.py",
        "core/accounts/device_capture.py",
        "requirements.in", "requirements.txt",
    ),
    "browser_roxy": ("core/browser/roxy/client.py", "requirements.txt"),
}


def _copy_facts(value):
    if isinstance(value, dict):
        return {
            str(key): _copy_facts(item) for key, item in value.items()
            if str(key).lower().replace("-", "_") not in _PRIVATE_FIELDS
            and not str(key).lower().startswith(("react_", "__react"))
        }
    if isinstance(value, (list, tuple)):
        return [_copy_facts(item) for item in value]
    return json.loads(json.dumps(value, ensure_ascii=False, allow_nan=False))


def kernel_build_manifest(implementation: str) -> dict:
    """Hash the code actually read from this checkout and pinned dependency input."""
    sources = {}
    for relative in _SOURCES.get(implementation, ()):
        path = _ROOT / relative
        if path.is_file():
            sources[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
    dependencies = {}
    if implementation == "protocol_oss_2":
        try:
            dependencies["wreq"] = importlib.metadata.version("wreq")
        except importlib.metadata.PackageNotFoundError:
            dependencies["wreq"] = None
    facts = {"schema_version": 1, "implementation": implementation,
             "sources": sources, "dependencies": dependencies}
    facts["manifest_sha256"] = hashlib.sha256(
        json.dumps(facts, sort_keys=True, separators=(",", ":")).encode(),
    ).hexdigest()
    return facts


def build_snapshot(
    *, capture_kind: str, operation: str, registration_driver: str,
    profile_driver: str, profile_source: str, device_id: str = "",
    emulation: str = "", raw_payload=None, captured_fields=None,
    http_observation=None, vm_observation=None, kernel_build=None,
    generator_version=None, captured_at=None, observation_status=None,
) -> dict:
    """Copy selected original facts without normalizing values or filling identity."""
    raw = _copy_facts(raw_payload if isinstance(raw_payload, dict) else {})
    http = _copy_facts(http_observation or {"status": "not_observed"})
    vm = _copy_facts(vm_observation or {"status": "not_observed"})
    build = _copy_facts(kernel_build if kernel_build is not None else kernel_build_manifest(profile_driver))
    if generator_version is None:
        digest = build.get("sources", {}).get(
            "core/kernels/protocol/protocol_oss_2/upstream/fingerprint.py",
        )
        generator_version = f"sha256:{digest}" if digest else None
    if captured_at is None:
        captured_at = datetime.now(timezone.utc).isoformat()
    elif isinstance(captured_at, datetime):
        captured_at = captured_at.isoformat()
    return {
        "capture_kind": capture_kind, "operation": operation,
        "registration_driver": registration_driver, "profile_driver": profile_driver,
        "profile_source": profile_source, "kernel_build": build,
        "generator_version": _copy_facts(generator_version),
        "device_id": device_id, "emulation": emulation, "raw_payload": raw,
        "captured_fields": list(captured_fields) if captured_fields is not None else sorted(raw),
        "http_observation": http, "vm_observation": vm, "captured_at": captured_at,
        "observation_status": observation_status or "partial",
    }


def _request_category(method: str, url: str) -> str:
    path = urlsplit(url).path.rstrip("/")
    categories = {
        "/api/accounts/user/register": "password_create",
        "/api/accounts/password/verify": "password_verify",
        "/api/accounts/password/reset": "password_reset",
        "/api/accounts/password/send-otp": "reset_otp_send",
        "/api/accounts/email-otp/validate": "otp_validate",
        "/api/accounts/email-otp/send": "otp_send",
        "/api/accounts/create_account": "profile_submit",
        "/api/auth/session": "session",
        "/backend-api/sentinel/req": "sentinel_challenge",
    }
    return categories.get(path, "script" if path.endswith(".js") else
                          "navigation" if method.upper() == "GET" else "other")


class CaptureCollector:
    """One-operation carrier. It never changes request arguments or flow decisions."""

    def __init__(
        self, *, registration_driver: str, profile_driver: str, profile_source: str,
        raw_payload: dict, capture_kind="registration", operation="registration",
        kernel_build=None, generator_version=None,
    ):
        self._facts = {
            "capture_kind": capture_kind, "operation": operation,
            "registration_driver": registration_driver, "profile_driver": profile_driver,
            "profile_source": profile_source, "raw_payload": _copy_facts(raw_payload),
            "kernel_build": kernel_build if kernel_build is not None else kernel_build_manifest(profile_driver),
            "generator_version": generator_version,
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        self._http = []
        self._vm = []
        self._emulation = ""
        self._diagnostics = []
        self._lock = threading.RLock()

    def diagnostic(self, code: str, error=None) -> None:
        entry = {"code": str(code)}
        if error is not None:
            entry["error_type"] = type(error).__name__
        with self._lock:
            self._diagnostics = [*self._diagnostics, entry][-12:]
        logger.warning("设备采集诊断：code=%s type=%s", code, entry.get("error_type", ""))

    def observe_http(self, method, url, headers, *, emulation="", **_scope) -> None:
        values = {str(key).lower(): value for key, value in (headers or {}).items()}
        facts = {}
        for name in _HEADERS:
            if name not in values:
                facts[name] = {"state": "not_observed"}
            else:
                value = str(values[name])
                facts[name] = {"state": "sent_empty" if value == "" else "sent_value", "value": value}
        observation = {
            "host": urlsplit(url).hostname or "", "method": str(method).upper(),
            "request_category": _request_category(str(method), url),
            "headers": facts, "emulation": str(emulation),
        }
        with self._lock:
            self._emulation = str(emulation or self._emulation)
            # Repeated requests with the same device fields add no new device facts.
            if observation not in self._http:
                self._http = [*self._http, observation][-128:]

    def observe_vm(self, observation: dict, *, action="", build=None) -> None:
        event = {"action": str(action), "environment": _copy_facts(observation),
                 "build": _copy_facts(build or {})}
        with self._lock:
            if event not in self._vm:
                self._vm = [*self._vm, event][-16:]

    def snapshot(self, *, device_id="", emulation="", **fact_overrides) -> dict:
        with self._lock:
            http = {
                "status": "partial" if self._http else "not_observed",
                "scope": "transport_dispatch_explicit_headers",
                "native_defaults_not_observed": True, "requests": self._http,
            }
            vm_status = "not_observed"
            if self._vm:
                vm_status = "partial" if any(
                    item["environment"].get("observation_status") in {"failed", "partial", "not_observed"}
                    for item in self._vm
                ) else "observed"
            vm = {"status": vm_status, "observations": self._vm}
            if self._diagnostics:
                http["diagnostics"] = self._diagnostics
            return build_snapshot(
                **{**self._facts, **fact_overrides},
                device_id=device_id, emulation=emulation or self._emulation,
                http_observation=http, vm_observation=vm,
            )


def persist_captured_snapshot(account_id: int, email: str, snapshot: dict, *, conn=None) -> dict:
    """A capture write can report a failure but cannot change an account operation."""
    if not account_id or not isinstance(snapshot, dict):
        return {"ok": False, "diagnostic": "device_snapshot_not_available"}
    try:
        from core.storage.accounts.device_snapshots import save_snapshot

        # A caught SQL error must not leave a caller's account transaction aborted.
        with conn.transaction() if conn is not None else nullcontext():
            metadata = save_snapshot(account_id, email, snapshot, conn=conn)
        return {"ok": True, **metadata}
    except Exception as exc:
        cause = str(exc)
        safe_cause = cause if re.fullmatch(r"device_snapshot_[a-z0-9_]{1,100}", cause) else ""
        logger.warning("设备快照保存失败：type=%s code=%s", type(exc).__name__, safe_cause)
        return {"ok": False, "diagnostic": "device_snapshot_persist_failed",
                "error_type": type(exc).__name__,
                **({"cause_code": safe_cause} if safe_cause else {})}
