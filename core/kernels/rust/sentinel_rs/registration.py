"""Rust 注册进程适配，保留原入口辅助函数的替换边界。"""
from __future__ import annotations

import tempfile
from pathlib import Path

_SUPPORTED_EMAIL_SOURCE = "generic_api"
_MANAGED_PROTOCOL_CODE_URL = "https://127.0.0.1:1/managed-otp"


def _run_sentinel_rs_flow(
    session, *, email, name, birthday, otp_code, email_source,
    existing_password, existing_totp_secret, options,
):
    """把一次已分配邮箱/线路交给原生进程，并返回本地后处理需要的会话事实。"""
    from core.kernels.rust import sentinel_rs as facade
    from core.kernels.rust.sentinel_rs.bridge import (
        BridgeRequest, SentinelRsEmailSourceUnsupported, log_level, protocol_enabled,
        resolve_binary, run_registration, timeout_seconds,
    )
    from core.registration.service import (
        adopt_progress_thread_context,
        report_job_progress,
        snapshot_progress_thread_context,
    )

    progress_context = snapshot_progress_thread_context()
    if existing_password:
        raise RuntimeError("Rust 内核尚不支持原身份续跑，请使用原任务重跑入口或改用协议内核")
    if otp_code:
        raise RuntimeError("Rust 内核尚不支持外部手工验证码输入")
    source = str(email_source or "").strip().lower()
    managed_otp = protocol_enabled() and source == "email_butler"
    if source != _SUPPORTED_EMAIL_SOURCE and not managed_otp:
        raise SentinelRsEmailSourceUnsupported("当前 Rust 交付模式不支持所选邮箱来源")
    email = str(email or "").strip()
    proxy = str(getattr(session, "proxy", "") or "").strip()
    if not proxy:
        raise RuntimeError("Rust 内核注册必须使用统一代理池已领取线路")

    from core import db

    if managed_otp:
        # Native requires a syntactically valid URL in its static pool, even
        # though protocol OTP is served only through Python. This placeholder
        # has no external destination or mailbox credentials.
        code_url = _MANAGED_PROTOCOL_CODE_URL
    else:
        row = db.get_generic_api_email_by_email(email) or {}
        code_url = str(row.get("code_url") or "").strip()
        if not code_url:
            raise RuntimeError("通用 API 邮箱缺少取码地址，无法交给 Rust 内核")

    workdir = Path(tempfile.mkdtemp(prefix="turb-sentinel-rs-"))
    workdir_stat = workdir.stat()
    workdir_identity = (workdir_stat.st_dev, workdir_stat.st_ino)
    try:
        request = BridgeRequest(
            email=email, proxy=proxy, code_url=code_url, binary=resolve_binary(),
            workdir=workdir, timeout_seconds=timeout_seconds(), log_level=log_level(),
        )

        def on_progress(stage: str, state: str, detail: str | None) -> None:
            # sentinel-rs 的 stdout 由独立 reader 线程消费；进度上下文是线程本地的，
            # 必须显式带过去，否则中间阶段不会写入任务时间线。
            adopt_progress_thread_context(progress_context)
            report_job_progress(stage, state, detail)

        def check_cancel() -> None:
            from core.registration.service import check_stop_requested

            check_stop_requested()

        saved_password: dict[str, str] = {}

        def persist_password(address: str, password: str) -> dict:
            from core.registration.checkpoints import save_protocol_password_checkpoint
            from core.registration.service import registration_fact_context

            save_protocol_password_checkpoint(
                email=address or email, password=password, state="prepared",
                proxy=proxy, email_source=source,
            )
            saved_password["value"] = password
            try:
                attempt_id = registration_fact_context().get("attempt_id")
            except Exception:
                attempt_id = None
            return {"persisted": True, "attempt_id": attempt_id}

        def confirm_password() -> None:
            password = saved_password.get("value")
            if not password:
                return
            from core.registration.checkpoints import save_protocol_password_checkpoint

            save_protocol_password_checkpoint(
                email=email, password=password, state="confirmed",
                proxy=proxy, email_source=source,
            )

        # 与统一 OTP 配置对齐：窗口和重发次数都由 OTP_MAX_WAIT / OTP_RESEND_COUNT 决定。
        try:
            from config import email as _email_cfg

            otp_wait = max(1, int(getattr(_email_cfg, "OTP_MAX_WAIT", 300) or 300))
        except Exception:
            otp_wait = 300
        protocol_hooks = {
            "persist_password": persist_password,
            "confirm_password": confirm_password,
            "email_source": source,
            "otp_wait_seconds": otp_wait,
        } if protocol_enabled() else None
        enable_2fa = bool(options.get("twofa_enabled", True))
        account = run_registration(
            request, on_progress=on_progress, check_cancel=check_cancel,
            protocol_hooks=protocol_hooks, enable_2fa=enable_2fa,
        )
    except BaseException as exc:
        # 内核可能已经建号（pending_otp）；超时、取消或异常退出都要先保住密码。
        facade._salvage_kernel_account(
            exc, workdir=workdir, email=email, proxy=proxy, email_source=source,
        )
        raise
    finally:
        facade._cleanup_registration_workdir(workdir, workdir_identity)

    snapshot = account.device_snapshot if isinstance(account.device_snapshot, dict) else None
    if hasattr(session, "sync_default_headers") and getattr(session, "session", None) is not None:
        facade._install_cookies(session, account.cookies)
        if snapshot is not None:
            # 决策 6B：兼容直接传入已有 BrowserSession 的测试入口。
            session._registration_device_snapshot = snapshot
            try:
                from core.registration.device_profile_capture import sync_postprocess_session

                sync_postprocess_session(session, snapshot)
            except Exception:
                pass
        session_info = facade._session_info(session, account.access_token, email)
        extra_post = {}
    else:
        if snapshot is not None:
            session._registration_device_snapshot = snapshot
        from core.registration.postprocess_session import build_postprocess_session

        post_session = build_postprocess_session(
            proxy=proxy, device_snapshot=snapshot, cookie_header=account.cookies,
            protocol_traffic=getattr(session, "protocol_traffic", None),
            fallback_to_base=True,
        )
        try:
            session_info = facade._session_info(post_session, account.access_token, email)
        except BaseException:
            close = getattr(post_session, "close", None)
            if callable(close):
                try:
                    close()
                except Exception:
                    pass
            raise
        extra_post = {"device_id": getattr(post_session, "device_id", None), "postprocess_session": post_session}
    return {
        "access_token": account.access_token,
        "session_info": session_info,
        "registration_password": account.password or None,
        "totp_secret": account.totp_secret or None,
        # Rust 的 user/register 成功且内核写回了密码，等价于密码创建已被接受；
        # 不再强制二次登录校验，否则所有 Rust 注册都会被标成 partial_success。
        "password_validated": bool(str(account.password or "").strip()),
        "remote_identity": "new",
        "sentinel_rs_account_id": account.account_id,
        **({"device_snapshot": snapshot} if snapshot is not None else {}),
        **extra_post,
    }
