"""Rust registration_protocol：沿用原协议、进程时序与门面依赖注入。"""
from __future__ import annotations

import math
import os
import queue
import subprocess
import threading
import time
from dataclasses import replace
from typing import Callable
from . import bridge
from .remote_error import progress_failure
from .registration_postprocess import (
    apply_native_twofa_failure, attach_native_postprocess, record_native_event, terminate_process,
)
from .registration_control import dispatch_registration_checkpoint, persist_plan_event, matches_delivery
from .registration_stream import RegistrationProtocolIncompatible, read_registration_output, validate_ready


def run_registration_protocol(
    request: bridge.BridgeRequest,
    *,
    on_progress: Callable[[str, str, str | None], None] | None = None,
    check_cancel: Callable[[], None] | None = None,
    hooks: dict | None = None,
    enable_2fa: bool = True,
    env_overrides: dict[str, str] | None = None,
) -> bridge.BridgeAccount:
    """协议模式：JSON Lines 双向通信，密码落库后才允许内核发 user/register。"""
    business = hooks is not None
    hooks = hooks if hooks is not None else {}
    managed_otp = hooks.get("email_source") == "email_butler"
    email_pool = bridge._write_email_pool(request)
    db_path = request.workdir / "accounts.db"
    command = [
        str(request.binary), "register", "--live", "--count", "1",
        "--db", str(db_path), "--proxy", request.proxy,
    ]
    env = {
        **os.environ,
        **{k: str(v) for k, v in (env_overrides or {}).items()},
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
    # 只有业务生命周期提供了核心落库回调时才启用核心检查点和套餐限流。
    env["SENTINEL_REGISTRATION_CHECKPOINTS"] = "1" if callable(hooks.get("persist_core")) else "0"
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

    incoming: "queue.Queue[dict | BaseException | None]" = queue.Queue()
    raw_lines: list[str] = []
    send_lock = threading.Lock()
    otp_threads: list[threading.Thread] = []

    def send_protocol(message: dict) -> None:
        with send_lock:
            bridge._protocol_send(process.stdin, message)

    def fetch_otp(challenge: str, address: str, after_ts: float) -> None:
        """Python 侧用现有邮箱服务等待验证码，避免内核空转 300 秒。"""
        status, code, note = "malformed", "", ""
        bridge.logger.info("sentinel-rs 协议取码开始")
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
            note = "验证码等待超时" if status == "timeout" else "邮箱服务未返回可用验证码"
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
            incoming.put(exc)

    reader_thread = threading.Thread(
        target=read_registration_output, args=(process.stdout, incoming, raw_lines),
        name="sentinel-rs-protocol", daemon=True,
    )
    reader_thread.start()

    deadline = time.monotonic() + request.timeout_seconds
    started = False
    landing_verdict = ""
    device_snapshot = None
    native_post: dict = {
        "session": None,
        "cookies": (),
        "device_id": "",
        "bootstrap": None,
        "plan_check": None,
        "twofa": None,
        "progress_reported": set(),
    }
    eof_seen = False
    try:
        while True:
            if check_cancel is not None:
                check_cancel()
            if time.monotonic() >= deadline:
                bridge.logger.error("sentinel-rs 协议超时：diagnostics=%s", bridge._tail_diagnostics(raw_lines))
                raise bridge.SentinelRsFailed(
                    "sentinel-rs 注册超时", exit_code=None, diagnostics=bridge._tail_diagnostics(raw_lines),
                )
            try:
                message = incoming.get(timeout=0.25)
            except queue.Empty:
                if eof_seen and process.poll() is not None:
                    break
                continue
            if message is None:
                eof_seen = True
                if process.poll() is not None:
                    break
                continue
            if isinstance(message, BaseException):
                raise message
            kind = str(message.get("type") or "")
            data = message.get("data") if isinstance(message.get("data"), dict) else {}
            if kind == "ready":
                if started:
                    raise RegistrationProtocolIncompatible("sentinel-rs 重复发送注册握手")
                validate_ready(message, env, business=business)
                send_protocol({
                    "v": 1, "seq": 1, "type": "start",
                    "data": {"email": request.email, "proxy_requested": True},
                })
                started = True
            elif kind == "progress":
                stage = str(data.get("stage") or "")
                if stage and on_progress is not None:
                    try:
                        state = str(data.get("state") or "running")
                        detail = data.get("detail")
                        if stage == "twofa" and state == "failed":
                            detail = apply_native_twofa_failure(native_post)
                        elif state == "failed":
                            detail = progress_failure(stage, detail)
                        on_progress(stage, state, detail)
                        if state in {"success", "failed", "skipped"}:
                            native_post["progress_reported"].add(stage)
                    except Exception:
                        bridge.logger.exception("sentinel-rs 协议进度上报失败")
            elif not started:
                raise RegistrationProtocolIncompatible("sentinel-rs 注册握手前收到业务事件")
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
                send_protocol({
                    "v": 1, "seq": 2, "type": "checkpoint_ack",
                    "data": dispatch_registration_checkpoint(
                        data,
                        hooks,
                        request=request,
                        native_post=native_post,
                        device_snapshot=device_snapshot,
                        check_cancel=check_cancel,
                        deadline=deadline,
                    ),
                })
            elif kind in {"session", "bootstrap", "plan_check", "twofa"}:
                record_native_event(native_post, kind, data)
                if kind == "plan_check":
                    persist_plan_event(data, hooks, request)
                if kind == "session" and hooks.get("saved_account"):
                    if not matches_delivery(native_post["session"], hooks["saved_account"]):
                        raise bridge.SentinelRsResultInvalid("结束会话与已保存的账号不一致")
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
        attach_native_postprocess(exc, native_post, device_snapshot)
        raise
    finally:
        terminate_process(process, reader_thread, otp_threads)

    exit_code = process.returncode
    diagnostics = bridge._tail_diagnostics(raw_lines)
    if exit_code != 0:
        bridge.logger.error("sentinel-rs 协议失败：exit=%s diagnostics=%s", exit_code, diagnostics)
        failure = bridge.SentinelRsFailed(
            f"sentinel-rs 退出码 {exit_code}", exit_code=exit_code, diagnostics=diagnostics,
        )
        attach_native_postprocess(failure, native_post, device_snapshot)
        raise failure
    if not started:
        raise RegistrationProtocolIncompatible("sentinel-rs 未完成注册协议握手")
    if callable(hooks.get("persist_core")) and not hooks.get("saved_account"):
        raise bridge.SentinelRsResultInvalid("Rust 内核未完成核心账号检查点")
    account = bridge._read_account(db_path, request.email)
    if account is not None:
        account = replace(
            account,
            device_snapshot=device_snapshot or account.device_snapshot,
            native_session=native_post["session"],
            native_cookies=native_post["cookies"],
            native_device_id=native_post["device_id"],
            native_bootstrap=native_post["bootstrap"],
            native_plan_check=native_post["plan_check"],
            native_twofa=native_post["twofa"],
            native_progress_reported=tuple(sorted(native_post["progress_reported"])),
        )
    bridge.logger.info(
        "sentinel-rs 协议完成：exit=0 account_present=%s landing=%s",
        bool(account), landing_verdict or "unknown",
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
