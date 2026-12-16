"""sentinel-rs 注册实现：原生执行，本地任务与凭据保存边界保持原样。"""
from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import stat
import tempfile
from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger(__name__)

_SUPPORTED_EMAIL_SOURCE = "generic_api"
_MANAGED_PROTOCOL_CODE_URL = "https://127.0.0.1:1/managed-otp"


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
    """优先用真实会话接口核验 AT；失败时退回 AT 声明，不伪造用户字段。"""
    info: dict = {}
    try:
        from core.auth.protocol.chatgpt_auth import probe_auth_session

        info = probe_auth_session(session) or {}
    except Exception:
        logger.warning("sentinel-rs 会话核验失败，改用 Token 声明")
        info = {}
    if (
        isinstance(info, dict)
        and str(info.get("accessToken") or "") == access_token
        and isinstance(info.get("user"), dict)
        and info.get("user")
    ):
        return info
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
    snapshot = (native_runtime_snapshot(account.device_snapshot)
                or native_runtime_snapshot(getattr(exc, "device_snapshot", None)))
    account = replace(account, device_snapshot=snapshot)
    if isinstance(snapshot, dict):
        setattr(exc, "device_snapshot", snapshot)
        setattr(exc, "kernel_account", account)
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
    if str(account.access_token or "").strip():
        # 2FA 等后置步骤失败时，内核已写回 AT；这里带出去让生命周期保存账号。
        setattr(exc, "kernel_account", account)
    logger.warning(
        "sentinel-rs 失败后已保存内核生成的密码：status=%s account_id=%s",
        account.status, account.account_id,
    )


def _run_sentinel_rs_flow(
    session, *, email, name, birthday, otp_code, email_source,
    existing_password, existing_totp_secret, options,
):
    """把一次已分配邮箱/线路交给原生进程，并返回本地后处理需要的会话事实。"""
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
        _salvage_kernel_account(
            exc, workdir=workdir, email=email, proxy=proxy, email_source=source,
        )
        raise
    finally:
        _cleanup_registration_workdir(workdir, workdir_identity)

    snapshot = account.device_snapshot if isinstance(account.device_snapshot, dict) else None
    if hasattr(session, "sync_default_headers") and getattr(session, "session", None) is not None:
        _install_cookies(session, account.cookies)
        if snapshot is not None:
            # 决策 6B：兼容直接传入已有 BrowserSession 的测试入口。
            session._registration_device_snapshot = snapshot
            try:
                from core.registration.device_profile_capture import sync_postprocess_session

                sync_postprocess_session(session, snapshot)
            except Exception:
                pass
        session_info = _session_info(session, account.access_token, email)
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
            session_info = _session_info(post_session, account.access_token, email)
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


def _rust_refresh_result(*, email, checked_at, payload, remote_started):
    """把原生结果投影成与 protocol v3 同形的刷新结果。"""
    from core.auth.challenge import auth_result_for_operation

    ok = bool(payload.get("ok"))
    session = payload.get("session") if isinstance(payload.get("session"), dict) else {}
    methods = [str(item) for item in (payload.get("methods") or []) if str(item).strip()]
    if ok:
        result = {
            "ok": True,
            "status": "live",
            "checked_at": checked_at,
            "access_token": str(payload.get("access_token") or ""),
            "session": session,
            "proxy_used": payload.get("proxy_used"),
            "validation_method": "authenticated_session",
            "auth_method": "_".join(methods) or "rust",
            "live_check_driver": "rust",
            "session_reused": bool(payload.get("session_reused")),
            "password_auth_status": "verified" if "password" in methods else "skipped",
            "email_otp_status": "success" if "email_otp" in methods else "skipped",
            "mfa_status": "success" if "mfa" in methods else "skipped",
            "fallback_used": False,
            "remote_request_started": bool(remote_started or not payload.get("session_reused")),
            "session_cache_status": "not_applicable",
        }
    else:
        code = str(payload.get("error_code") or payload.get("error") or "protocol_rust_unknown_error")
        result = {
            "ok": False,
            "status": "deactivated" if str(payload.get("status") or "") == "deactivated" else "failed",
            "checked_at": checked_at,
            "error": code,
            "error_code": code,
            "error_category": str(payload.get("error_category") or "runtime"),
            "retryable": bool(payload.get("retryable")),
            "roxy_fallback_allowed": bool(payload.get("roxy_fallback_allowed")),
            "http_status": payload.get("http_status"),
            "auth_method": "rust",
            "live_check_driver": "rust",
            "remote_request_started": bool(remote_started or payload.get("remote_request_started")),
            "session_reused": False,
            "password_auth_status": "skipped",
            "email_otp_status": "skipped",
            "mfa_status": "skipped",
            "fallback_used": False,
        }
        diagnostics = payload.get("auth_diagnostics")
        diagnostics = dict(diagnostics) if isinstance(diagnostics, dict) else {}
        diagnostics.setdefault("operation", "rust_refresh")
        detail = str(payload.get("detail") or "").strip()
        if detail:
            diagnostics["detail"] = detail[:500]
        if diagnostics:
            result["auth_diagnostics"] = diagnostics
    result["auth"] = auth_result_for_operation(result, auth_method=result["auth_method"]).as_dict()
    return result


def _rust_profile(payload: dict, cached: dict) -> dict:
    """把原生指纹投影成 Python 稳定画像字段；旧二进制没有画像时沿用缓存。"""
    from core.storage.accounts.auth import _STABLE_PROFILE_FIELDS

    raw = payload.get("browser_profile")
    if isinstance(raw, dict) and raw:
        return {key: value for key, value in raw.items() if key in _STABLE_PROFILE_FIELDS}
    return dict(cached.get("browser_profile") or {})


def run_refresh_at(
    email: str, *, proxy=None, proxy_supplier=None, identity=None,
    context_recorder=None, on_remote_request_started=None,
    on_authenticated=None, account_id: int | None = None, country: str | None = None,
    persist_session: bool = True, reuse_session: bool = True,
) -> dict:
    """Rust 内核刷新 AT；会话复用与保存独立控制。"""
    from datetime import datetime, timezone

    from core.accounts.credentials import get_account_login_credentials
    from core.kernels.rust.sentinel_rs.bridge import (
        RefreshBridgeRequest, log_level, resolve_binary, resolve_refresh_binary, run_refresh_protocol, timeout_seconds,
    )
    from core.storage import accounts as db
    from core.storage.accounts import device_profiles, protocol_sessions
    from core.kernels.rust.sentinel_rs.device_bridge import native_replay_input

    email = str(email or "").strip()
    checked_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    target = (db.get_account(int(account_id)) if account_id else db.get_account_by_email(email)) or {}
    actual_id = int(account_id or target.get("id") or 0) or None
    cached = {}
    remembered = {}
    if actual_id:
        if reuse_session:
            try:
                cached = protocol_sessions.load_session(actual_id, email) or {}
            except Exception:
                logger.warning("Rust 刷新：私有会话读取不可用，改用凭据重登")
        try:
            # 设备画像不带过期时间，会话过期后仍能沿用同一台设备。
            remembered = device_profiles.load_profile(actual_id, email) or {}
        except Exception:
            remembered = {}
    if not str(country or "").strip():
        # 未显式指定时跟随账号刷新区域，避免 JP 线路配 UTC/en-US 画像。
        from config import account as account_config

        country = str(getattr(account_config, "ACCOUNT_AT_REFRESH_COUNTRY", "") or "")
    password, secret = get_account_login_credentials(email)
    identity_payload = identity if isinstance(identity, dict) else {}
    replay = native_replay_input(identity_payload)
    replay_snapshot = identity_payload.get("device_snapshot") if replay else None
    replay_marker = None
    if isinstance(replay_snapshot, dict) and all(
        replay_snapshot.get(field) for field in ("id", "digest", "binding")
    ):
        # Storage validates this loader reference against the checkpoint and
        # immutable source row. Native result fields cannot replace its origin.
        replay_marker = {
            "profile_driver": replay_snapshot["profile_driver"],
            "registration_snapshot_id": replay_snapshot["id"],
            "snapshot_digest": replay_snapshot["digest"],
            "kernel_build": deepcopy(replay_snapshot["kernel_build"]),
            "device_id": replay_snapshot["device_id"],
            "generator_version": deepcopy(replay_snapshot.get("generator_version")),
            "emulation": replay_snapshot.get("emulation"),
            "binding": deepcopy(replay_snapshot["binding"]),
        }
    rust_slot = None
    rust_fallback_profile = cached or remembered
    if replay:
        device_id = replay["device_id"]
        # Cookie sessions are identity-bearing too; an unrelated cache cannot
        # be mixed with the original snapshot's native fingerprint.
        cookies = tuple(
            item for item in (cached.get("cookies") or []) if isinstance(item, dict)
        ) if reuse_session and str(cached.get("device_id") or "") == device_id else ()
    else:
        from core.kernels.rust.sentinel_rs.profile_routing import resolve_rust_refresh_route

        rust_slot, rust_fallback_profile, device_id, cookies = resolve_rust_refresh_route(
            actual_id=actual_id,
            email=email,
            reuse_session=reuse_session,
            cached=cached,
            remembered=remembered,
            identity_payload=identity_payload,
            persist_session=persist_session,
        )
    selected_proxy = None
    if proxy_supplier is not None:
        try:
            selected_proxy = proxy_supplier(1)
        except Exception:
            selected_proxy = proxy
    else:
        selected_proxy = proxy

    remote = {"started": False}

    def note_remote():
        remote["started"] = True
        if callable(on_remote_request_started):
            on_remote_request_started()

    def on_progress(stage: str, state: str, detail: str | None) -> None:
        # 快路径只读 /api/auth/session，不算远端认证提交；重登阶段才算。
        if stage in {"authenticate", "password", "email_otp", "mfa_challenge", "workspace"}:
            remote["started"] = True

    request = RefreshBridgeRequest(
        email=email,
        # 严格回放仍绑定原产物与构建证据，普通刷新才使用可选的新产物。
        binary=resolve_binary() if replay else resolve_refresh_binary(),
        password=str(password or ""),
        totp_secret=str(secret or ""),
        device_id=device_id,
        user_id=str(target.get("user_id") or ""),
        account_id=str(target.get("chatgpt_account_id") or ""),
        proxy=str(selected_proxy or ""),
        country=str(country or ""),
        cookies=cookies,
        timeout_seconds=timeout_seconds(),
        log_level=log_level(),
        fingerprint=replay.get("fingerprint"),
        strict_replay=bool(replay),
        strict_vm=replay.get("strict_vm"),
        strict_kernel_build=replay.get("strict_kernel_build"),
    )
    payload = run_refresh_protocol(request, on_progress=on_progress)
    if replay and payload.get("ok"):
        from core.kernels.rust.sentinel_rs.bridge import SentinelRsResultInvalid

        observed_device_id = payload.get("device_id")
        if not isinstance(observed_device_id, str) or not observed_device_id:
            raise SentinelRsResultInvalid("sentinel_rs_replay_result_device_id_missing")
        if observed_device_id != replay["device_id"]:
            raise SentinelRsResultInvalid("sentinel_rs_replay_result_device_id_mismatch")

    remote_started = bool(payload.get("remote_request_started") or remote["started"])
    if remote_started and payload.get("ok") and callable(on_remote_request_started):
        # 与 v3 对齐：真实发出远端请求后，让外层记录请求边界。
        note_remote()
    result = _rust_refresh_result(
        email=email, checked_at=checked_at, payload=payload, remote_started=remote_started,
    )
    device_snapshot = payload.get("device_snapshot")
    if isinstance(device_snapshot, dict):
        result["_device_snapshot"] = device_snapshot
        if actual_id and persist_session:
            from core.accounts.device_capture import persist_captured_snapshot

            evidence = dict(device_snapshot)
            evidence["registration_driver"] = str(target.get("registration_driver") or "")
            saved_snapshot = persist_captured_snapshot(actual_id, email, evidence)
            if not saved_snapshot.get("ok"):
                result["device_snapshot_diagnostic"] = saved_snapshot.get("diagnostic")

    private_session = None
    if result["ok"]:
        session = result.get("session") or {}
        private_session = {
            "cookies": list(payload.get("cookies") or []),
            "device_id": str(payload.get("device_id") or device_id),
            "browser_profile": (
                deepcopy(replay["fingerprint"]) if replay
                else _rust_profile(payload, rust_fallback_profile or {})
            ),
            "user_id": str((session.get("user") or {}).get("id") or ""),
            "chatgpt_account_id": str((session.get("account") or {}).get("id") or ""),
            "device_snapshot": device_snapshot if isinstance(device_snapshot, dict) else None,
        }
        if replay_marker is not None:
            private_session["_registration_replay"] = replay_marker
        if not persist_session:
            result["_protocol_session"] = private_session

    if result["ok"] and actual_id and persist_session:
        try:
            saved = protocol_sessions.save_session(actual_id, email, private_session)
            result["session_cache_status"] = "saved" if saved is not False else "unavailable"
            if replay:
                device_profiles.remember_session(actual_id, email, {
                    "device_id": str(payload.get("device_id") or device_id),
                    "browser_profile": private_session["browser_profile"],
                }, origin="refresh_at_rust")
            else:
                from core.kernels.rust.sentinel_rs.profile_routing import record_rust_refresh_profile

                record_rust_refresh_profile(
                    slot=rust_slot,
                    actual_id=actual_id,
                    email=email,
                    persist_session=persist_session,
                    device_id=str(payload.get("device_id") or device_id),
                    browser_profile=private_session["browser_profile"],
                )
        except Exception:
            result["session_cache_status"] = "unavailable"
            logger.warning("Rust 刷新：AT 已取得，私有会话缓存未保存")

    if callable(on_authenticated):
        return on_authenticated(result, None)
    return result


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
    )


__all__ = ["run_sentinel_rs_registration", "run_refresh_at", "run_native_password_reset"]
