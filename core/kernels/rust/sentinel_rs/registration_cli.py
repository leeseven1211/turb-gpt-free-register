"""Rust registration_cli：沿用原协议、进程时序与门面依赖注入。"""
from __future__ import annotations

import os
import subprocess
import threading
import time
from typing import Callable
from . import bridge


def run_registration(
    request: bridge.BridgeRequest,
    *,
    on_progress: Callable[[str, str, str | None], None] | None = None,
    check_cancel: Callable[[], None] | None = None,
    protocol_hooks: dict | None = None,
    enable_2fa: bool = True,
    env_overrides: dict[str, str] | None = None,
) -> bridge.BridgeAccount:
    """运行一次真实注册并返回已落库账号；任何成功判断都必须有 AT 和身份证据。"""
    # 业务入口始终提供协议 hooks。即使部署忘记打开全局开关，也必须走双向
    # JSONL，才能在原生内核发出远端写请求前完成密码/TOTP 等检查点。保留
    # ``hooks is None`` 的旧分支，供 CLI 和直接调用方继续使用单向进程。
    if bridge.protocol_enabled() or protocol_hooks is not None:
        kwargs = {} if env_overrides is None else {"env_overrides": env_overrides}
        return bridge.run_registration_protocol(
            request, on_progress=on_progress, check_cancel=check_cancel,
            hooks=protocol_hooks, enable_2fa=enable_2fa, **kwargs,
        )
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
        "SENTINEL_DEVICE_SNAPSHOT_PATH": str(request.workdir / bridge.SNAPSHOT_FILENAME),
        "OTP_MAX_WAIT": str(min(request.timeout_seconds, 300)),
    }
    lines: list[str] = []
    last_stage = None
    deadline = time.monotonic() + request.timeout_seconds

    bridge.logger.info("sentinel-rs 启动：binary=%s timeout=%ss", request.binary.name, request.timeout_seconds)
    try:
        process = subprocess.Popen(
            command, cwd=str(request.workdir), env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
            text=True, bufsize=1, start_new_session=True,
        )
    except OSError as exc:
        raise bridge.SentinelRsUnavailable(f"sentinel-rs 无法启动: {type(exc).__name__}") from exc

    def reader() -> None:
        nonlocal last_stage
        if process.stdout is None:
            return
        for raw in process.stdout:
            line = raw.rstrip("\n")
            lines.append(line)
            if len(lines) > 400:
                del lines[:100]
            for marker, stage, detail in bridge._STAGES:
                if marker in line:
                    if stage != last_stage and on_progress is not None:
                        if last_stage is not None:
                            try:
                                on_progress(last_stage, "success", None)
                            except Exception:
                                bridge.logger.exception("sentinel-rs 阶段完成上报失败")
                        last_stage = stage
                        try:
                            on_progress(stage, "running", detail)
                        except Exception:
                            bridge.logger.exception("sentinel-rs 进度上报失败")
                    break

    reader_thread = threading.Thread(target=reader, name="sentinel-rs-stdout", daemon=True)
    reader_thread.start()

    cancelled = False
    try:
        while process.poll() is None:
            if check_cancel is not None:
                try:
                    check_cancel()
                except BaseException:
                    cancelled = True
                    raise
            if time.monotonic() >= deadline:
                diagnostics = bridge._tail_diagnostics(lines)
                bridge.logger.error("sentinel-rs 超时：diagnostics=%s", diagnostics)
                raise bridge.SentinelRsFailed("sentinel-rs 注册超时", exit_code=None, diagnostics=diagnostics)
            time.sleep(0.2)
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
        reader_thread.join(timeout=3)

    exit_code = process.returncode
    diagnostics = bridge._tail_diagnostics(lines)
    if cancelled:
        bridge.logger.warning("sentinel-rs 已取消：exit=%s diagnostics=%s", exit_code, diagnostics)
        raise bridge.SentinelRsFailed("sentinel-rs 注册已取消", exit_code=exit_code, diagnostics=diagnostics)
    if exit_code != 0:
        bridge.logger.error("sentinel-rs 失败：exit=%s diagnostics=%s", exit_code, diagnostics)
        raise bridge.SentinelRsFailed(
            f"sentinel-rs 退出码 {exit_code}", exit_code=exit_code, diagnostics=diagnostics,
        )
    if last_stage is not None and on_progress is not None:
        try:
            on_progress(last_stage, "success", None)
        except Exception:
            bridge.logger.exception("sentinel-rs 收尾阶段上报失败")
    account = bridge._read_account(db_path, request.email)
    bridge.logger.info("sentinel-rs 完成：exit=0 account=%s", account.email if account else "missing")
    if account is None:
        raise bridge.SentinelRsResultInvalid("sentinel-rs 未写回账号记录")
    if account.email.strip().lower() != request.email.strip().lower():
        raise bridge.SentinelRsResultInvalid("sentinel-rs 返回的邮箱与本次任务不一致")
    if account.status != "registered":
        raise bridge.SentinelRsResultInvalid(f"sentinel-rs 账号状态为 {account.status or '空'}")
    if not account.access_token:
        raise bridge.SentinelRsResultInvalid("sentinel-rs 账号缺少 Access Token")
    return account
