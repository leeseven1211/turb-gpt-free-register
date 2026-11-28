"""One native reset process, fenced by the existing Python recovery owner."""
from __future__ import annotations

import json
import contextvars
import os
import queue
import re
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable


_SECRET_FIELDS = frozenset({
    "candidate", "password", "new_password", "current_password", "code",
    "access_token", "refresh_token", "totp_secret", "cookies",
})


def _safe_result(value, secrets: tuple[str, ...]):
    if isinstance(value, dict):
        return {
            key: _safe_result(item, secrets) for key, item in value.items()
            if str(key).lower() not in _SECRET_FIELDS
        }
    if isinstance(value, list):
        return [_safe_result(item, secrets) for item in value]
    if isinstance(value, str):
        for secret in secrets:
            if secret:
                value = value.replace(secret, "<redacted>")
    return value


def run_password_reset_protocol(
    binary: Path | str,
    *,
    email: str,
    password: str = "",
    totp_secret: str = "",
    proxy: str = "",
    device_id: str,
    fingerprint: dict,
    strict_vm: dict | None = None,
    strict_kernel_build: dict | None = None,
    cookies: tuple[dict, ...] | list[dict] = (),
    user_id: str = "",
    account_id: str = "",
    prepare_candidate: Callable[[], str],
    before_dispatch: Callable[[], None],
    wait_for_otp: Callable[..., str],
    checkpoint: Callable[[], None] | None = None,
    on_progress: Callable[[str, str, str | None], None] | None = None,
    otp_max_wait: int = 300,
    otp_resend_count: int = 1,
    timeout_seconds: float = 1200,
    log_level: str = "info",
) -> dict:
    """Return native reset facts; Python alone owns candidate persistence.

    Callback errors retain their original type. Once the dispatch ACK can have
    reached the child, exceptions carry conservative unknown-mutation facts.
    No candidate or native free-form output is returned as a diagnostic.
    """
    from .bridge import SentinelRsResultInvalid, SentinelRsUnavailable, _protocol_send

    email = str(email or "").strip()
    if not email or not str(device_id or "").strip() or not isinstance(fingerprint, dict) or not fingerprint:
        raise SentinelRsResultInvalid("sentinel_rs_reset_identity_missing")
    if not all(callable(item) for item in (prepare_candidate, before_dispatch, wait_for_otp)):
        raise SentinelRsResultInvalid("sentinel_rs_reset_callbacks_missing")
    if checkpoint is not None:
        checkpoint()
    try:
        process = subprocess.Popen(
            [str(binary), "password-reset", "--protocol"],
            env={**os.environ, "SENTINEL_PROTOCOL": "1", "SENTINEL_LOG": log_level},
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, start_new_session=True,
        )
    except OSError as exc:
        raise SentinelRsUnavailable("sentinel-rs 无法启动: " + type(exc).__name__) from exc
    assert process.stdin is not None and process.stdout is not None
    incoming: queue.Queue = queue.Queue()
    closed = threading.Event()
    send_lock = threading.Lock()
    trace: list[str] = []
    threads: list[threading.Thread] = []
    candidate = ""
    dispatched = False
    started = False
    result = None
    snapshot = None
    seen_ids: set[str] = set()
    deadline = time.monotonic() + max(0.01, float(timeout_seconds))

    def send(kind: str, data: dict):
        with send_lock:
            if not closed.is_set():
                _protocol_send(process.stdin, {"v": 1, "type": kind, "data": data})

    def reader():
        try:
            for line in process.stdout:
                try:
                    message = json.loads(line)
                except (ValueError, TypeError):
                    continue
                if isinstance(message, dict):
                    incoming.put(message)
        finally:
            incoming.put(None)

    def checked_identity(data: dict, field: str):
        identity = str(data.get("email") or "").strip().casefold()
        request_id = data.get(field)
        if identity != email.casefold():
            raise SentinelRsResultInvalid("sentinel_rs_reset_email_mismatch")
        if (not isinstance(request_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,200}", request_id)
                or request_id in seen_ids):
            raise SentinelRsResultInvalid("sentinel_rs_reset_request_id_invalid")
        seen_ids.add(request_id)
        return request_id

    def otp(challenge: str, after_ts: float):
        try:
            code = str(wait_for_otp(after_ts=after_ts) or "").strip()
            if not code:
                raise SentinelRsResultInvalid("sentinel_rs_reset_otp_empty")
            send("otp_response", {"challenge_id": challenge, "status": "ok", "code": code, "note": ""})
        except BaseException as exc:
            if getattr(exc, "code", None) == "password_reset_otp_timeout":
                try:
                    send("otp_response", {
                        "challenge_id": challenge, "status": "timeout", "code": "", "note": "",
                    })
                except BaseException as send_error:
                    incoming.put({"callback_exception": send_error})
            else:
                incoming.put({"callback_exception": exc})

    thread = threading.Thread(target=reader, name="sentinel-rs-reset", daemon=True)
    thread.start()
    try:
        while True:
            if checkpoint is not None:
                checkpoint()
            if time.monotonic() >= deadline:
                result = {"ok": False, "cause_code": "sentinel_rs_reset_timeout", "stage": "password_reset"}
                break
            try:
                message = incoming.get(timeout=0.1)
            except queue.Empty:
                continue
            if message is None:
                break
            if "callback_exception" in message:
                raise message["callback_exception"]
            kind = str(message.get("type") or "")
            data = message.get("data") if isinstance(message.get("data"), dict) else {}
            trace.append(kind if re.fullmatch(r"[a-z_]{1,60}", kind) else "unknown")
            if kind == "ready":
                if started:
                    raise SentinelRsResultInvalid("sentinel_rs_reset_duplicate_ready")
                send("start", {
                    "email": email, "password": password, "totp_secret": totp_secret,
                    "proxy": proxy or None, "device_id": device_id, "fingerprint": fingerprint,
                    "strict_replay": True, "strict_vm": strict_vm,
                    "strict_kernel_build": strict_kernel_build,
                    "cookies": list(cookies), "user_id": user_id, "account_id": account_id,
                    "otp_max_wait": max(1, int(otp_max_wait)),
                    "resend_count": max(0, int(otp_resend_count)),
                })
                started = True
            elif not started:
                raise SentinelRsResultInvalid("sentinel_rs_reset_handshake_missing")
            elif kind == "password_commit":
                request_id = checked_identity(data, "request_id")
                if candidate or dispatched:
                    raise SentinelRsResultInvalid("sentinel_rs_reset_commit_order_invalid")
                if checkpoint is not None:
                    checkpoint()
                prepared = prepare_candidate()
                if not isinstance(prepared, str) or not prepared.strip():
                    raise SentinelRsResultInvalid("sentinel_rs_reset_candidate_not_persisted")
                candidate = prepared
                send("password_commit_response", {
                    "request_id": request_id, "email": email,
                    "persisted": True, "candidate": candidate,
                })
            elif kind == "password_dispatch":
                request_id = checked_identity(data, "request_id")
                if not candidate or dispatched:
                    raise SentinelRsResultInvalid("sentinel_rs_reset_dispatch_order_invalid")
                if checkpoint is not None:
                    checkpoint()
                before_dispatch()
                # A flush failure may occur after bytes reached native.
                dispatched = True
                send("password_dispatch_response", {
                    "request_id": request_id, "email": email, "allowed": True,
                })
            elif kind == "otp_request":
                challenge = checked_identity(data, "challenge_id")
                try:
                    after_ts = float(data["after_ts"])
                    if not 0 < after_ts < float("inf"):
                        raise ValueError()
                except (KeyError, ValueError, TypeError):
                    raise SentinelRsResultInvalid("sentinel_rs_reset_otp_anchor_invalid") from None
                callback_context = contextvars.copy_context()
                thread_otp = threading.Thread(
                    target=callback_context.run, args=(otp, challenge, after_ts), daemon=True,
                )
                threads.append(thread_otp)
                thread_otp.start()
            elif kind == "device_snapshot":
                snapshot = dict(data)
            elif kind == "progress":
                if on_progress is not None:
                    on_progress(
                        str(data.get("stage") or "password_reset"),
                        str(data.get("state") or "running"), None,
                    )
            elif kind in {"result", "result_partial"}:
                if (data.get("ok") or data.get("reset_accepted")) and not dispatched:
                    raise SentinelRsResultInvalid("sentinel_rs_reset_success_without_fence")
                result = _safe_result(data, (candidate, password, totp_secret))
                result.setdefault("ok", kind == "result")
                break
    except BaseException as exc:
        if dispatched:
            for key in ("mutation_submitted", "action_dispatched", "request_unknown"):
                setattr(exc, key, True)
        if snapshot is not None:
            setattr(exc, "device_snapshot", snapshot)
        raise
    finally:
        closed.set()
        try:
            process.stdin.close()
        except OSError:
            pass
        if process.poll() is None:
            try:
                os.killpg(os.getpgid(process.pid), 15)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(process.pid), 9)
                except (ProcessLookupError, PermissionError):
                    pass
                process.wait(timeout=3)
        thread.join(timeout=1)
        for thread_otp in threads:
            thread_otp.join(timeout=0.01)
        process.stdout.close()
    if result is None:
        result = {"ok": False, "cause_code": "sentinel_rs_reset_result_missing", "stage": "password_reset"}
    submitted = bool(dispatched or result.get("mutation_submitted"))
    result["mutation_submitted"] = submitted
    result["action_dispatched"] = submitted
    result["request_unknown"] = bool(
        result.get("request_unknown") or (submitted and not result.get("reset_accepted")
                                          and not result.get("rejected"))
    )
    result.setdefault("remote_request_started", submitted)
    result.setdefault("error_code", "" if result.get("ok") else result.get("cause_code", "sentinel_rs_reset_failed"))
    if snapshot is not None:
        result.setdefault("device_snapshot", snapshot)
    if not result.get("ok"):
        result["diagnostics"] = " | ".join(trace[-12:])
    return result
