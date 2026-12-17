"""Rust 注册请求、协议回调与返回事实投影。"""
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
    from core.kernels.rust.sentinel_rs.bridge import (
        BridgeRequest, SentinelRsEmailSourceUnsupported, SentinelRsResultInvalid, SentinelRsUnavailable, log_level,
        resolve_binary, run_registration, timeout_seconds,
    )
    from core.registration.service import report_job_progress
    from core.kernels.rust import sentinel_rs as facade
    from core.operations.task_gateway import OperationLeaseLost

    if existing_password:
        raise RuntimeError("Rust 内核尚不支持原身份续跑，请使用原任务重跑入口或改用协议内核")
    if otp_code:
        raise RuntimeError("Rust 内核尚不支持外部手工验证码输入")
    source = str(email_source or "").strip().lower()
    managed_otp = source == "email_butler"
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
            # 所有协议事件均在当前任务线程分发，沿用同一份步骤实例。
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

        def persist_totp(address: str, secret: str) -> dict:
            from core.registration.checkpoints import save_protocol_totp_checkpoint
            from core.registration.service import registration_fact_context

            save_protocol_totp_checkpoint(
                email=address or email, secret=secret, confirmed=False,
            )
            try:
                attempt_id = registration_fact_context().get("attempt_id")
            except Exception:
                attempt_id = None
            return {"persisted": True, "attempt_id": attempt_id}

        # 与统一 OTP 配置对齐：窗口和重发次数都由 OTP_MAX_WAIT / OTP_RESEND_COUNT 决定。
        try:
            from config import email as _email_cfg

            otp_wait = max(1, int(getattr(_email_cfg, "OTP_MAX_WAIT", 300) or 300))
        except Exception:
            otp_wait = 300
        from core.kernels.rust.sentinel_rs.registration_postprocess import build_registration_env_overrides

        protocol_hooks = {
            "persist_password": persist_password,
            "confirm_password": confirm_password,
            "persist_totp": persist_totp,
            "email_source": source,
            "otp_wait_seconds": otp_wait,
            "plan_enabled": bool(options.get("plan_check_enabled", True)),
        }
        persist_core = getattr(session, "_persist_registration_core", None)
        if callable(persist_core):
            protocol_hooks["persist_core"] = lambda account: persist_core(project_registration(session, account, email))
        enable_2fa = bool(options.get("twofa_enabled", True))
        env_overrides = build_registration_env_overrides(options)
        account = run_registration(
            request, on_progress=on_progress, check_cancel=check_cancel,
            protocol_hooks=protocol_hooks, enable_2fa=enable_2fa, env_overrides=env_overrides,
        )
        saved = protocol_hooks.get("saved_account")
        if saved and (account.access_token != saved.access_token or account.password != saved.password):
            raise SentinelRsResultInvalid("核心账号和最终交付记录不一致")
    except (OperationLeaseLost, SentinelRsResultInvalid, SentinelRsUnavailable):
        raise
    except BaseException as exc:
        # 内核可能已经建号（pending_otp）；超时、取消或异常退出都要先保住密码。
        if not getattr(session, "_core_saved", False):
            facade._salvage_kernel_account(
                exc, workdir=workdir, email=email, proxy=proxy, email_source=source,
            )
        raise
    finally:
        facade._cleanup_registration_workdir(workdir, workdir_identity)

    result = project_registration(session, account, email)
    if "saved_plan" in protocol_hooks:
        result["native_postprocess"]["saved_plan"] = protocol_hooks["saved_plan"]
    return result


def project_registration(session, account, email, *, error=None):
    """用本次原生会话事实构造核心持久化和收尾共用的输入。"""
    from core.kernels.rust import sentinel_rs as facade

    evidence = error if error is not None else account
    native_device_id = str(getattr(evidence, "native_device_id", "") or "").strip()
    if native_device_id:
        session.device_id = native_device_id
    if getattr(session, "session", None) is not None:
        facade._install_cookies(session, getattr(account, "cookies", ""))
    snapshot = getattr(account, "device_snapshot", None)
    if not isinstance(snapshot, dict):
        snapshot = getattr(evidence, "device_snapshot", None)
    if isinstance(snapshot, dict):
        # 决策 6B：在落库前 _session_info 之前同步后处理会话为同一 Windows 设备画像；
        # NativeRegistrationSession 直接投影写入，传入测试 BrowserSession 时只同步字段（零 HTTP）。
        session._registration_device_snapshot = snapshot
        if getattr(session, "session", None) is not None:
            try:
                from core.registration.device_profile_capture import sync_postprocess_session

                sync_postprocess_session(session, snapshot)
            except Exception:
                pass
        else:
            try:
                from core.registration.device_profile_capture import project_snapshot_to_device_profile

                projected = project_snapshot_to_device_profile(snapshot)
                if isinstance(projected, dict):
                    session.device_id = native_device_id or str(projected.get("device_id") or session.device_id or "")
                    if isinstance(projected.get("browser_profile"), dict):
                        session.browser_profile = dict(projected["browser_profile"])
            except Exception:
                pass
    native_session = getattr(evidence, "native_session", None)
    if isinstance(native_session, dict):
        session._native_session_payload = native_session
    session_info = facade._session_info(session, account.access_token, email)
    native_postprocess = {
        "session": native_session if isinstance(native_session, dict) else None,
        "cookies": tuple(getattr(evidence, "native_cookies", ()) or ()),
        "device_id": str(native_device_id or getattr(session, "device_id", "") or ""),
        "bootstrap": getattr(account, "native_bootstrap", None),
        "plan_check": getattr(account, "native_plan_check", None),
        "twofa": getattr(account, "native_twofa", None),
        "progress_reported": tuple(getattr(account, "native_progress_reported", ()) or ()),
    }
    return {
        "access_token": account.access_token,
        "session_info": session_info,
        "registration_password": account.password or None,
        "totp_secret": getattr(account, "totp_secret", None) or None,
        # Rust 的 user/register 成功且内核写回了密码，等价于密码创建已被接受；
        # 不再强制二次登录校验，否则所有 Rust 注册都会被标成 partial_success。
        "password_validated": bool(str(account.password or "").strip()),
        "remote_identity": "new",
        "sentinel_rs_account_id": getattr(account, "account_id", None),
        "native_postprocess": native_postprocess,
        **({"device_snapshot": snapshot} if isinstance(snapshot, dict) else {}),
    }
