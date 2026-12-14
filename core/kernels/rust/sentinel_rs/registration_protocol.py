"""Rust registration_protocol：沿用原协议、进程时序与门面依赖注入。"""
from __future__ import annotations

import json
import math
import os
import queue
import subprocess
import threading
import time
from dataclasses import replace
from typing import Callable
from . import bridge


def run_registration_protocol(
    request: bridge.BridgeRequest,
    *,
    on_progress: Callable[[str, str, str | None], None] | None = None,
    check_cancel: Callable[[], None] | None = None,
    hooks: dict | None = None,
    enable_2fa: bool = True,
) -> bridge.BridgeAccount:
    """协议模式：JSON Lines 双向通信，密码落库后才允许内核发 user/register。"""
    hooks = hooks or {}
    managed_otp = hooks.get("email_source") == "email_butler"
    email_pool = bridge._write_email_pool(request)
    db_path = request.workdir / "accounts.db"
    command = [
        str(request.binary), "register", "--live", "--count", "1",
        "--db", str(db_path), "--proxy", request.proxy,
    ]
    env = {
        **os.environ,
        "REG_MAIL_EMAIL_FILE": str(email_pool),
        "REG_MAIL_ALLOW_INSECURE": "1",
        "SENTINEL_DB_PATH": str(db_path),
        "SENTINEL_LOG": request.log_level,
        "SENTINEL_ENABLE_2FA": "1" if enable_2fa else "0",
        "SENTINEL_FP_GEO_PROBE": "1",
        "SENTINEL_PROTOCOL": "1",
        "SENTINEL_DEVICE_SNAPSHOT_PATH": str(request.workdir / bridge.SNAPSHOT_FILENAME),
        "OTP_MAX_WAIT": str(min(request.timeout_seconds, bridge._otp_settings()[0])),
        "OTP_RESEND_COUNT": str(bridge._otp_settings()[1]),
    }
    bridge.logger.info("sentinel-rs 协议模式启动：binary=%s timeout=%ss", request.binary.name, request.timeout_seconds)
    try:
        process = subprocess.Popen(
            command, cwd=str(request.workdir), env=env,
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, start_new_session=True,
        )
    except OSError as exc:
        raise bridge.SentinelRsUnavailable(f"sentinel-rs 无法启动: {type(exc).__name__}") from exc
    assert process.stdin is not None and process.stdout is not None

    incoming: "queue.Queue[dict]" = queue.Queue()
    raw_lines: list[str] = []
    send_lock = threading.Lock()
    otp_threads: list[threading.Thread] = []

    def send_protocol(message: dict) -> None:
        with send_lock:
            bridge._protocol_send(process.stdin, message)

    def fetch_otp(challenge: str, address: str, after_ts: float) -> None:
        """Python 侧用现有邮箱服务等待验证码，避免内核空转 300 秒。"""
        status, code, note = "malformed", "", ""
        bridge.logger.info("sentinel-rs 协议取码：email=%s after_ts=%s", address or request.email, after_ts)
        try:
            from core.email.provider import wait_for_otp

            max_wait = hooks.get("otp_wait_seconds")
            code = wait_for_otp(
                address or request.email, after_ts=after_ts,
                max_wait=int(max_wait) if max_wait else None,
                email_source=hooks.get("email_source"),
            )
            if managed_otp:
                from core.auth.email_guard import checkpoint

                checkpoint()
            status = "ok" if str(code or "").strip() else "malformed"
            bridge.logger.info("sentinel-rs 协议取码完成：status=%s", status)
            note = "" if status == "ok" else "邮箱服务返回空验证码"
        except Exception as exc:  # noqa: BLE001 - 取码异常必须回给内核
            if managed_otp:
                from core.storage.email.address_allocations import StaleOtpFence

                if isinstance(exc, StaleOtpFence):
                    raise
                # A failed managed read must never return an earlier candidate.
                code = ""
            text = str(exc)
            status = "timeout" if ("超时" in text or "timeout" in text.lower() or "no_mail" in text) else "malformed"
            note = text[:200]
            bridge.logger.warning("sentinel-rs 协议取码失败：status=%s detail=%s", status, note)
        try:
            send_protocol({
                "v": 1, "seq": 3, "type": "otp_response",
                "data": {"challenge_id": challenge, "status": status, "code": code, "note": note},
            })
        except Exception:
            bridge.logger.exception("sentinel-rs 协议取码回执写入失败")

    def run_observed_otp(callback, challenge: str, address: str, after_ts: float) -> None:
        try:
            callback(challenge, address, after_ts)
        except BaseException as exc:
            # Preserve cancellation/fence identity on the owner thread. A
            # failed observer never sends an OTP receipt to the native child.
            incoming.put({"callback_exception": exc})

    def reader() -> None:
        assert process.stdout is not None
        for raw in process.stdout:
            line = raw.rstrip("\n")
            raw_lines.append(bridge._protocol_line_for_diagnostics(line))
            if len(raw_lines) > 400:
                del raw_lines[:100]
            text = line.strip()
            if text.startswith("{"):
                try:
                    incoming.put(json.loads(text))
                    continue
                except ValueError:
                    pass
            # 非协议输出按 CLI 阶段日志处理，保持进度可见。
            for marker_text, stage, detail in bridge._STAGES:
                if marker_text in line and on_progress is not None:
                    try:
                        on_progress(stage, "running", detail)
                    except Exception:
                        bridge.logger.exception("sentinel-rs 协议进度上报失败")
                    break

    reader_thread = threading.Thread(target=reader, name="sentinel-rs-protocol", daemon=True)
    reader_thread.start()

    deadline = time.monotonic() + request.timeout_seconds
    started = False
    landing_verdict = ""
    device_snapshot = None
    cancelled = False
    try:
        while True:
            if check_cancel is not None:
                try:
                    check_cancel()
                except BaseException:
                    cancelled = True
                    raise
            if time.monotonic() >= deadline:
                bridge.logger.error("sentinel-rs 协议超时：diagnostics=%s", bridge._tail_diagnostics(raw_lines))
                raise bridge.SentinelRsFailed(
                    "sentinel-rs 注册超时", exit_code=None, diagnostics=bridge._tail_diagnostics(raw_lines),
                )
            try:
                message = incoming.get(timeout=0.25)
            except queue.Empty:
                if process.poll() is not None:
                    break
                continue
            if "callback_exception" in message:
                raise message["callback_exception"]
            kind = str(message.get("type") or "")
            data = message.get("data") if isinstance(message.get("data"), dict) else {}
            if kind == "ready":
                send_protocol({
                    "v": 1, "seq": 1, "type": "start",
                    "data": {"email": request.email, "proxy_requested": True},
                })
                started = True
            elif kind == "progress":
                stage = str(data.get("stage") or "")
                if stage and on_progress is not None:
                    try:
                        on_progress(stage, str(data.get("state") or "running"), data.get("detail"))
                    except Exception:
                        bridge.logger.exception("sentinel-rs 协议进度上报失败")
            elif kind == "landing":
                landing_verdict = str(data.get("verdict") or "")
                bridge.logger.info("sentinel-rs 授权落地判定：%s", landing_verdict or "unknown")
            elif kind == "device_snapshot":
                device_snapshot = bridge.native_runtime_snapshot(data)
            elif kind == "otp_request":
                challenge = str(data.get("challenge_id") or "")
                address = str(data.get("email") or "") or request.email
                try:
                    after_ts = float(data.get("after_ts") or 0)
                except (TypeError, ValueError):
                    after_ts = 0.0
                callback = fetch_otp
                if managed_otp:
                    if (not str(data.get("email") or "").strip()
                            or address.strip().casefold() != request.email.strip().casefold()):
                        raise bridge.SentinelRsResultInvalid("sentinel_rs_otp_request_email_mismatch")
                    if (not challenge.strip() or isinstance(data.get("after_ts"), bool)
                            or not math.isfinite(after_ts) or after_ts <= 0):
                        raise bridge.SentinelRsResultInvalid("sentinel_rs_otp_request_invalid")
                    from core.auth.email_guard import bind_auth_observer

                    callback = bind_auth_observer(fetch_otp)
                thread = threading.Thread(
                    target=run_observed_otp if managed_otp else fetch_otp,
                    args=(callback, challenge, request.email, after_ts) if managed_otp
                    else (challenge, address, after_ts),
                    name="sentinel-rs-otp", daemon=True,
                )
                otp_threads.append(thread)
                thread.start()
            elif kind == "checkpoint_prepare":
                challenge = str(data.get("challenge_id") or "")
                persisted = False
                attempt_id = None
                persist = hooks.get("persist_password")
                if callable(persist):
                    try:
                        saved = persist(str(data.get("email") or ""), str(data.get("password") or ""))
                        persisted = bool(saved and saved.get("persisted") is True)
                        attempt_id = (saved or {}).get("attempt_id")
                    except Exception:
                        bridge.logger.exception("sentinel-rs 密码落库失败")
                send_protocol({
                    "v": 1, "seq": 2, "type": "checkpoint_ack",
                    "data": {"challenge_id": challenge, "persisted": persisted, "attempt_id": attempt_id},
                })
            elif kind == "submission":
                endpoint = str(data.get("endpoint") or "")
                if endpoint == "user/register" and str(data.get("receipt") or "") == "confirmed":
                    confirm = hooks.get("confirm_password")
                    if callable(confirm):
                        try:
                            confirm()
                        except Exception:
                            bridge.logger.exception("sentinel-rs 密码确认升级失败")
            else:
                bridge.logger.debug("sentinel-rs 协议消息未处理：%s", kind)
    except BaseException as exc:
        if device_snapshot is not None:
            setattr(exc, "device_snapshot", device_snapshot)
        raise
    finally:
        if process.poll() is None:
            try:
                os.killpg(os.getpgid(process.pid), 15)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(os.getpgid(process.pid), 9)
                except (ProcessLookupError, PermissionError):
                    pass
                process.wait(timeout=5)
        for thread in otp_threads:
            thread.join(timeout=3)
        reader_thread.join(timeout=3)
        try:
            process.stdin.close()
        except Exception:
            pass

    exit_code = process.returncode
    diagnostics = bridge._tail_diagnostics(raw_lines)
    if cancelled:
        bridge.logger.warning("sentinel-rs 协议取消：exit=%s diagnostics=%s", exit_code, diagnostics)
        raise bridge.SentinelRsFailed("sentinel-rs 注册已取消", exit_code=exit_code, diagnostics=diagnostics)
    if exit_code != 0:
        bridge.logger.error("sentinel-rs 协议失败：exit=%s diagnostics=%s", exit_code, diagnostics)
        failure = bridge.SentinelRsFailed(
            f"sentinel-rs 退出码 {exit_code}", exit_code=exit_code, diagnostics=diagnostics,
        )
        if device_snapshot is not None:
            failure.device_snapshot = device_snapshot
        raise failure
    if not started:
        raise bridge.SentinelRsResultInvalid("sentinel-rs 未完成协议握手")
    account = bridge._read_account(db_path, request.email)
    if account is not None and account.device_snapshot is None and device_snapshot is not None:
        account = replace(account, device_snapshot=device_snapshot)
    bridge.logger.info(
        "sentinel-rs 协议完成：exit=0 account=%s landing=%s",
        account.email if account else "missing", landing_verdict or "unknown",
    )
    if account is None:
        raise bridge.SentinelRsResultInvalid("sentinel-rs 未写回账号记录")
    if account.email.strip().lower() != request.email.strip().lower():
        raise bridge.SentinelRsResultInvalid("sentinel-rs 返回的邮箱与本次任务不一致")
    if account.status != "registered":
        raise bridge.SentinelRsResultInvalid(f"sentinel-rs 账号状态为 {account.status or '空'}")
    if not account.access_token:
        raise bridge.SentinelRsResultInvalid("sentinel-rs 账号缺少 Access Token")
    return account
