"""sentinel-rs 注册实现：原生执行，本地任务与凭据保存边界保持原样。"""
from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import stat
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

from .refresh import run_refresh_at
from .refresh_result import _rust_profile as _rust_profile, _rust_refresh_result as _rust_refresh_result
from .registration import _run_sentinel_rs_flow

logger = logging.getLogger(__name__)

def _cleanup_registration_workdir(workdir: Path, identity: tuple[int, int]) -> None:
    """Remove each entry only from the temporary directory this run created."""
    try:
        current = workdir.lstat()
        if (not stat.S_ISDIR(current.st_mode)
                or (current.st_dev, current.st_ino) != identity):
            return
        # Anchored directory descriptors and follow_symlinks=False keep a link
        # to a user directory from becoming a traversal target.
        for _path, directories, files, directory_fd in os.fwalk(
            workdir, topdown=False, follow_symlinks=False,
        ):
            for name in files:
                os.unlink(name, dir_fd=directory_fd)
            for name in directories:
                entry = os.stat(name, dir_fd=directory_fd, follow_symlinks=False)
                if stat.S_ISLNK(entry.st_mode):
                    os.unlink(name, dir_fd=directory_fd)
                else:
                    os.rmdir(name, dir_fd=directory_fd)
        current = workdir.lstat()
        if (current.st_dev, current.st_ino) == identity and stat.S_ISDIR(current.st_mode):
            workdir.rmdir()
    except OSError as exc:
        # Temporary cleanup must not replace registration or salvage facts.
        logger.warning("sentinel-rs 临时文件逐项清理未完成：type=%s", type(exc).__name__)


def _jwt_payload(token: str) -> dict:
    """只读取 AT 的声明；不校验签名，签名校验仍由远端接口负责。"""
    parts = str(token or "").split(".")
    if len(parts) < 2:
        return {}
    body = parts[1] + "=" * (-len(parts[1]) % 4)
    try:
        raw = base64.urlsafe_b64decode(body.encode("ascii"))
        data = json.loads(raw.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, binascii.Error, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _install_cookies(session, cookie_header: str) -> int:
    """把内核返回的 Cookie 头装入本地会话，供后处理继续使用。"""
    count = 0
    for part in str(cookie_header or "").split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        name, value = part.split("=", 1)
        name, value = name.strip(), value.strip()
        if not name:
            continue
        if name.lower() == "oai-did" and value:
            # 后续请求必须继续声明内核实际使用的设备标识。
            session.device_id = value
        for domain in ("chatgpt.com", "auth.openai.com", "sentinel.openai.com"):
            try:
                session.session.cookies.set(name, value, domain=domain, path="/")
                count += 1
            except Exception:
                logger.debug("sentinel-rs Cookie 写入失败: %s", name)
    return count


def _session_info(session, access_token: str, email: str) -> dict:
    """优先使用 Rust 同会话采集的完整 `/api/auth/session` JSON；缺失时退回 Token 声明（零 HTTP）。"""
    info = getattr(session, "_native_session_payload", None)
    if (
        isinstance(info, dict)
        and str(info.get("accessToken") or "") == access_token
        and isinstance(info.get("user"), dict)
        and info.get("user")
    ):
        return dict(info)
    claims = _jwt_payload(access_token)
    auth = claims.get("https://api.openai.com/auth")
    auth = auth if isinstance(auth, dict) else {}
    expires = claims.get("exp")
    # ``sub`` is the identity-provider subject (for OpenAI accounts often
    # ``auth0|...``), not the ChatGPT user id.  Refresh verifies the live
    # session user id against this value, so prefer the ChatGPT claim when
    # the session probe above could not provide it.
    user_id = (
        auth.get("user_id")
        or auth.get("chatgpt_user_id")
        or claims.get("sub")
        or ""
    )
    return {
        "accessToken": access_token,
        "user": {"email": email, "id": str(user_id)},
        "account": {"id": str(auth.get("chatgpt_account_id") or claims.get("chatgpt_account_id") or "")},
        "expires": (
            datetime.fromtimestamp(expires, tz=timezone.utc).isoformat()
            if isinstance(expires, (int, float)) else None
        ),
    }


def _salvage_kernel_account(
    exc: BaseException, *, workdir: Path, email: str, proxy: str, email_source: str,
) -> None:
    """内核失败时也把已生成的密码存成候选凭据，避免远端账号无凭据。"""
    from core.kernels.rust.sentinel_rs.bridge import read_accounts
    from core.kernels.rust.sentinel_rs.device_bridge import native_runtime_snapshot

    try:
        accounts = [
            item for item in read_accounts(workdir / "accounts.db")
            if str(item.email or "").strip().lower() == str(email or "").strip().lower()
            and str(item.password or "").strip()
        ]
    except Exception:
        logger.exception("sentinel-rs 失败后读取内核账号行失败")
        return
    if not accounts:
        return
    account = accounts[-1]
    if account.access_token.strip():
        from .registration_control import matches_delivery

        if account.status != "registered" or (
            hasattr(exc, "native_session") and not matches_delivery(exc.native_session, account)
        ):
            logger.warning("原生交付记录与会话不符，跳过账号补写")
            return
    snapshot = (native_runtime_snapshot(account.device_snapshot)
                or native_runtime_snapshot(getattr(exc, "device_snapshot", None)))
    account = replace(account, device_snapshot=snapshot)
    if isinstance(snapshot, dict):
        setattr(exc, "device_snapshot", snapshot)
    if isinstance(snapshot, dict) or account.access_token.strip():
        setattr(exc, "kernel_account", account)
    if account.access_token.strip():
        # AT 已取得时由生命周期一次性保存核心账号，避免回退到密码检查点。
        return
    try:
        from core.registration.checkpoints import save_protocol_password_checkpoint

        saved_checkpoint = save_protocol_password_checkpoint(
            email=email, password=account.password, state="confirmed",
            proxy=proxy, email_source=email_source,
        )
        if isinstance(saved_checkpoint, dict) and saved_checkpoint.get("account_id"):
            setattr(exc, "registration_capture_account_id", saved_checkpoint["account_id"])
    except Exception:
        # 保存失败不能改变任务原本的失败原因，只记录日志。
        logger.exception("sentinel-rs 失败后保存内核密码失败")
        return
    setattr(exc, "password_salvaged", True)
    setattr(exc, "kernel_account_status", account.status)
    logger.warning(
        "sentinel-rs 失败后已保存内核生成的密码：status=%s account_id=%s",
        account.status, account.account_id,
    )


def run_native_password_reset(
    email: str, *, snapshot: dict, prepare_candidate, before_dispatch, wait_for_otp,
    checkpoint=None, report=None, proxy=None, account=None, cached_session=None,
    password=None, totp_secret=None,
) -> dict:
    """Execute native reset only; P1 retains password confirmation and writeback."""
    from core.kernels.rust.sentinel_rs.bridge import (
        _otp_settings, log_level, resolve_binary, run_password_reset_protocol, timeout_seconds,
    )
    from core.kernels.rust.sentinel_rs.device_bridge import native_replay_input

    replay = native_replay_input({"device_snapshot": snapshot})
    target = account if isinstance(account, dict) else {}
    cached = cached_session if isinstance(cached_session, dict) else {}
    if password is None or totp_secret is None:
        from core.accounts.credentials import get_account_login_credentials

        saved_password, saved_secret = get_account_login_credentials(email)
        if password is None:
            password = saved_password
        if totp_secret is None:
            totp_secret = saved_secret
    otp_wait, otp_resend = _otp_settings()
    cookies = tuple(
        item for item in (cached.get("cookies") or []) if isinstance(item, dict)
    ) if str(cached.get("device_id") or "") == replay["device_id"] else ()
    return run_password_reset_protocol(
        resolve_binary(), email=str(email or "").strip(),
        password=str(password or ""), totp_secret=str(totp_secret or ""),
        proxy=str(proxy or ""), device_id=replay["device_id"],
        fingerprint=replay["fingerprint"], strict_vm=replay.get("strict_vm"),
        strict_kernel_build=replay.get("strict_kernel_build"), cookies=cookies,
        user_id=str(target.get("user_id") or ""),
        account_id=str(target.get("chatgpt_account_id") or ""),
        prepare_candidate=prepare_candidate, before_dispatch=before_dispatch,
        wait_for_otp=wait_for_otp, checkpoint=checkpoint, on_progress=report,
        otp_max_wait=otp_wait, otp_resend_count=otp_resend,
        timeout_seconds=timeout_seconds(), log_level=log_level(),
    )


def run_sentinel_rs_registration(
    email: str, name: str, birthday: str | None = None, proxy: str | None = None,
    otp_code: str | None = None, existing_password: str | None = None,
    existing_totp_secret: str | None = None, profile_id: str | None = None,
    registration_options: dict | None = None, email_source: str | None = None,
) -> dict:
    """Rust 内核注册入口；账号落库、后处理和资源归还沿用本地生命周期。"""
    from core.kernels.rust.sentinel_rs.registration_postprocess import NativeRegistrationSession
    from core.registration.protocol_oss_2.lifecycle import run_protocol_oss_2_lifecycle

    if str(existing_password or "").strip():
        # 防御：绕过 dispatcher 直接调用时，也不能把带原密码的任务交给无续跑入口的内核。
        from core.registration.protocol_oss_2 import run_protocol_oss_2_registration

        logger.info("Rust 内核无续跑入口，带原密码注册改走 protocol_oss_2")
        return run_protocol_oss_2_registration(
            email=email, name=name, birthday=birthday, proxy=proxy, otp_code=otp_code,
            existing_password=existing_password, existing_totp_secret=existing_totp_secret,
            profile_id=profile_id, registration_options=registration_options,
            email_source=email_source,
        )
    options = dict(registration_options or {})
    options.update(registration_driver="sentinel_rs", password_enabled=True, password_mode="password")
    return run_protocol_oss_2_lifecycle(
        email=email, name=name, birthday=birthday, proxy=proxy, otp_code=otp_code,
        existing_password=existing_password, existing_totp_secret=existing_totp_secret,
        profile_id=profile_id, registration_options=options, email_source=email_source,
        _flow_runner=_run_sentinel_rs_flow, _driver_name="sentinel_rs", _label="Rust sentinel-rs",
        _session_factory=lambda **kwargs: NativeRegistrationSession(proxy=kwargs.get("proxy") or ""),
    )


__all__ = ["run_sentinel_rs_registration", "run_refresh_at", "run_native_password_reset"]
