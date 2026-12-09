# -*- coding: utf-8 -*-
"""协议重置密码（忘记密码流程）。

协议步骤：
1. 账号 AT 过期时，先跑一次现有刷新 AT，建立可重置的登录状态
2. 新会话：登录预检 -> GET /reset-password
3. POST /api/accounts/password/send-otp（空 JSON，邮箱从会话取）
4. 邮箱取码 -> POST /api/accounts/email-otp/validate
5. 生成新密码，先写本地候选检查点
6. POST /api/accounts/password/reset（sentinel flow=password_reset）
7. 用新密码重新登录校验，确认检查点后保存完整凭据并核验业务接口
"""
from __future__ import annotations

import json
import logging
import math
import time
from contextlib import nullcontext
from urllib.parse import urlparse

from core.accounts.liveness.protocol.legacy import _network_preflight_with_retry
from core.auth.protocol.openai_auth import (
    build_sentinel_header,
    request_sentinel_token,
)
from core.auth.protocol.session import BrowserSession
from core.auth.state_machine import CancellationRequested
from core.email.provider import wait_for_otp
from core.operations.diagnostics.adapters.account_setup import reset_diagnostic
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.accounts.password_setup import protocol as password_protocol
from core.accounts.password_setup.reset_completion import (
    complete_password_reset as _complete_reset,
    validate_password_session as _validate_reset_auth,
)
from core.accounts.password_setup.reset_support import (
    PasswordResetAuthPageSession,
    ProtocolPasswordResetError,
    check_reset_mailbox as _check_reset_mailbox,
    check_reset_page_response,
    check_reset_response,
    classify_reset_mailbox_error,
    generate_reset_password,
    reset_send_response_diagnostics,
)

logger = logging.getLogger(__name__)

_AUTH = "https://auth.openai.com"
_RESET_PAGE = _AUTH + "/reset-password"
_SEND_OTP = _AUTH + "/api/accounts/password/send-otp"
_OTP_VALIDATE = _AUTH + "/api/accounts/email-otp/validate"
_PASSWORD_RESET = _AUTH + "/api/accounts/password/reset"


def _saved_password(account: dict) -> str:
    extra = account.get("extra_json") or {}
    if isinstance(extra, str):
        try:
            extra = json.loads(extra)
        except (TypeError, ValueError):
            extra = {}
    return str(extra.get("account_password") or "") if isinstance(extra, dict) else ""


def _error(
    code: str,
    category: str = "auth",
    *,
    message: str = "",
    retryable: bool = False,
    request_unknown: bool = False,
    stage: str = "",
    cause_code: str = "",
    password_confirmed: bool = False,
    detail: dict | None = None,
    mutation_submitted: bool | None = None,
    rejected: bool = False,
) -> dict:
    result = {
        "ok": False,
        "status": "failed",
        "error": code,
        "error_category": category,
        "retryable": bool(retryable),
        "message": message or code,
        "live_check_driver": "protocol_reset",
        "auth_method": "protocol_reset",
        "stage": stage,
        "failure_stage": stage,
        "cause_code": cause_code or code,
    }
    if password_confirmed:
        result.update(password_confirmed=True, password_reset="confirmed", completion_pending=True)
    if detail:
        result["cause_diagnostics"] = dict(detail)
    if request_unknown:
        result.update(request_unknown=True, outcome="request_unknown")
    if mutation_submitted is not None:
        result.update(mutation_submitted=mutation_submitted, action_dispatched=mutation_submitted)
    if password_confirmed:
        result["remote_receipt_state"] = "local_commit_required"
    elif request_unknown:
        result["remote_receipt_state"] = "unknown"
    elif rejected:
        result["remote_receipt_state"] = "rejected"
    elif mutation_submitted is False:
        result["remote_receipt_state"] = "not_submitted"
    return result


def _session_stale(account: dict) -> bool:
    from core.accounts.plans.client import token_claims

    token = str(account.get("access_token") or "").strip()
    if not token:
        return True
    try:
        claims = token_claims(token)
    except Exception:
        return True
    return claims.get("token_expired") is True


def _has_login_cookies(payload: dict) -> bool:
    """AT 有效不能代替密码重置所需的登录 Cookie 上下文。"""
    return any(
        isinstance(item, dict)
        and str(item.get("name") or "").startswith("__Secure-next-auth.session-token")
        and str(item.get("value") or "").strip()
        and str(item.get("domain") or "").lstrip(".").lower() == "chatgpt.com"
        for item in payload.get("cookies") or []
    )


def _protocol_impersonate_supported(value: str) -> bool:
    """当前 Python wreq 传输能否真正构造该 TLS 档位。

    只做支持性判断，不修改画像值，也不把不支持的档位降级成另一个版本。
    """
    try:
        from core.network.wreq_transport import is_impersonate_supported

        return is_impersonate_supported(value)
    except Exception:
        # 探测失败不阻断流程；真实构造仍会给出明确错误。
        return True


def _select_reset_identity(remembered: dict, cached: dict) -> dict | None:
    """整份选择同源的可用设备资料；缺失历史画像时沿用普通认证。"""
    required_fields = (
        "screen_width", "screen_height", "device_pixel_ratio",
        "hardware_concurrency", "device_memory", "js_heap_size_limit",
    )
    for device in (remembered, cached):
        if not isinstance(device, dict):
            continue
        device_id = device.get("device_id")
        profile = device.get("browser_profile")
        if not isinstance(device_id, str) or not device_id.strip() or not isinstance(profile, dict):
            continue
        try:
            values = (profile.get(field) for field in required_fields)
            if not all(
                not isinstance(value, bool) and math.isfinite(float(value)) and float(value) > 0
                for value in values
            ):
                continue
            # BrowserSession 与 Sentinel 会直接转换这些字段，不能只检查数值字符串。
            if any(int(profile[field]) <= 0 for field in (
                "screen_width", "screen_height", "hardware_concurrency",
                "device_memory", "js_heap_size_limit",
            )):
                continue
            # 可选值缺失时沿用消费者默认；显式坏值会让构造或 Sentinel 转换失败。
            optional_integers = {
                field: int(profile[field]) for field in (
                    "screen_avail_width", "screen_avail_height", "outer_width", "outer_height",
                    "inner_width", "inner_height", "viewport_width", "viewport_height",
                    "color_depth", "timezone_offset_minutes",
                )
                if field in profile and not (
                    (field == "viewport_width" and "inner_width" in profile)
                    or (field == "viewport_height" and "inner_height" in profile)
                )
            }
            # Sentinel 使用 datetime.timezone，零与负时区可用，但偏移不能达到 24 小时。
            if not -1440 < optional_integers.get("timezone_offset_minutes", 0) < 1440:
                continue
        except (TypeError, ValueError, OverflowError):
            continue
        impersonate = str(profile.get("impersonate") or device.get("impersonate") or "").strip()
        if impersonate and not _protocol_impersonate_supported(impersonate):
            logger.info(
                "[改密] 跳过当前传输不支持的设备 TLS 档位：%s",
                impersonate,
            )
            continue
        identity = {"device_id": device_id, "browser_profile": dict(profile)}
        if impersonate:
            identity["chrome_identity"] = {"impersonate": impersonate}
        return identity
    return None


def _refresh_before_reset(
    email: str,
    *,
    proxy,
    proxy_supplier,
    account: dict | None = None,
    password_override: str | None = None,
    refresh_driver: str | None = None,
    authenticated_context: dict | None = None,
) -> dict | None:
    """AT 过期/缺失时先刷新一次；成功返回 None，失败返回错误字典。

    沿用明确配置的刷新驱动与可用设备资料，不将普通刷新当成严格重放证明。
    """
    from core.accounts.liveness import service as live_service
    from core.accounts.credentials import (
        get_account_totp_secret_candidate, override_account_login_credentials,
    )

    try:
        driver = refresh_driver or live_service._resolve_refresh_driver(None)
        runner = live_service._refresh_execution_runner(driver)
        credentials = (
            override_account_login_credentials(
                email, password_override, get_account_totp_secret_candidate(account),
            )
            if password_override and isinstance(account, dict)
            else nullcontext()
        )
        def capture(result, active_session):
            if isinstance(authenticated_context, dict) and isinstance(result, dict) and result.get("ok"):
                if active_session is not None:
                    from core.accounts.liveness.protocol.v3 import _cookie_payload

                    authenticated_context.update(_cookie_payload(active_session, result.get("session") or {}))
                elif isinstance(result.get("_protocol_session"), dict):
                    authenticated_context.update(result["_protocol_session"])
            return result

        with credentials:
            options = {} if driver == "browser_roxy" else {"proxy_supplier": proxy_supplier}
            if isinstance(authenticated_context, dict):
                options["on_authenticated"] = capture
                if driver in {"rust", "protocol_v3"}:
                    options["persist_session"] = False
            result = runner(email, proxy=proxy, on_remote_request_started=None, **options)
    except (CancellationRequested, OperationCancelled, OperationLeaseLost):
        raise
    except Exception as exc:  # noqa: BLE001
        return _error(
            "password_change_session_required", "network",
            message=f"改密前刷新 AT 失败：{type(exc).__name__}",
            retryable=True, stage="pre_login", mutation_submitted=False,
        )
    if not isinstance(result, dict) or not result.get("ok"):
        code = str((result or {}).get("error") or "password_change_session_required")
        if code in {"password_change_required", "password_reset_required"}:
            logger.info("[改密] 服务端要求先重置密码，继续接码重置")
            return None
        return _error(code, str((result or {}).get("error_category") or "network"),
                      message=str((result or {}).get("error") or "改密前刷新 AT 未成功"),
                      retryable=bool((result or {}).get("retryable")),
                      stage="pre_login", mutation_submitted=False)
    return None


def _send_reset_otp(session: BrowserSession, *, report=None, check=None) -> None:
    headers = session.get_auth_headers(referer=_RESET_PAGE)
    response = session.post(_SEND_OTP, headers=headers, data="{}", allow_redirects=False)
    if callable(report):
        try:
            report(
                stage="password_reset_otp", state="running", message="重置密码发码请求已返回响应",
                detail=reset_send_response_diagnostics(response, headers),
            )
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            raise
        except Exception:
            pass
    payload = check_reset_response(response, stage="send_otp")
    observe = getattr(session, "observe_payload", None)
    if callable(observe):
        observe(payload)


def _capture_reset_request_error(error: BaseException) -> dict:
    """只提取发码请求的受控诊断，原始异常由 helper 独立写入私有现场。"""
    from core.accounts.password_setup.transport_diagnostics import capture_reset_request_error

    return capture_reset_request_error(
        error, method="POST", endpoint="password_reset_send_otp",
    )


def _wait_reset_otp(email: str, after_ts: float, *, check=None) -> str:
    from config import email as email_cfg

    wait = max(1, int(getattr(email_cfg, "OTP_MAX_WAIT", 300) or 300))
    if callable(check):
        check()
    try:
        return wait_for_otp(email, after_ts=after_ts, max_wait=wait)
    except (CancellationRequested, OperationCancelled, OperationLeaseLost):
        raise
    except Exception as exc:  # noqa: BLE001
        raise classify_reset_mailbox_error(exc, stage="wait_otp") from None


class _RetrySendOtp(RuntimeError):
    """保留兼容：调用方按重发次数重新发起 send-otp。"""


def _manual_recovery_owner(email: str, account: dict, execution_fence: dict | None) -> dict | None:
    """把账号任务的执行围栏投影为密码检查点 owner。"""
    fence = execution_fence if isinstance(execution_fence, dict) else {}
    if not all(fence.get(key) for key in ("run_id", "execution_id", "lease_token")):
        return None
    try:
        account_id = int(account.get("id") or 0)
        run_id = int(fence["run_id"])
    except (TypeError, ValueError):
        return None
    if account_id < 1 or run_id < 1:
        return None
    return {
        "email": email,
        "account_id": account_id,
        "purpose": "manual",
        "operation_run_id": run_id,
        "operation_execution_id": str(fence["execution_id"]),
        "operation_lease_token": str(fence["lease_token"]),
        "attempt_id": None,
        "registration_run_id": None,
        "registration_execution_id": None,
    }


def _run_password_verification(
    email: str,
    password: str,
    *,
    account: dict,
    proxy,
    proxy_supplier,
    identity: dict | None = None,
    refresh_driver: str | None = None,
    checkpoint=None,
) -> dict:
    """用本轮候选密码重新认证，并返回带密码证据的结果。"""
    from core.accounts.liveness import service as live_service
    from core.accounts.credentials import (
        get_account_totp_secret_candidate, override_account_login_credentials,
    )
    from core.accounts.liveness.protocol import v3
    if callable(checkpoint):
        checkpoint()
    driver = refresh_driver or live_service._resolve_refresh_driver(None)
    # v1 只做邮箱认证，无法证明候选密码；改密验证明确使用现有 v2 密码能力，
    # 不改变普通刷新任务的版本选择。
    if driver in {"legacy", "protocol_v1"}:
        driver = "protocol_v2"
    runner = live_service._refresh_execution_runner(driver)

    def authenticated(result, active_session):
        if callable(checkpoint):
            checkpoint()
        if isinstance(result, dict) and result.get("ok") and active_session is not None:
            try:
                result["_protocol_session"] = v3._cookie_payload(active_session, result.get("session") or {})
            except (CancellationRequested, OperationCancelled, OperationLeaseLost):
                raise
            except Exception as exc:
                result["_session_capture_error"] = type(exc).__name__
        return result

    options = {"on_authenticated": authenticated}
    if identity and driver in {"protocol_v2", "protocol_v3", "rust"}:
        options["identity"] = identity
    if driver in {"protocol_v3", "rust"}:
        options["persist_session"] = False
        options["reuse_session"] = False
    if driver == "protocol_v2":
        options["allow_password_email_fallback"] = False
    if driver != "browser_roxy":
        options["proxy_supplier"] = proxy_supplier
    with override_account_login_credentials(
        email, password, get_account_totp_secret_candidate(account),
    ):
        return runner(email, proxy=proxy, **options)


def _password_verification_accepted(result: dict) -> bool:
    """只接受明确的密码认证成功，不接受 Cookie 或未提交密码的会话。"""
    if not isinstance(result, dict) or result.get("ok") is not True:
        return False
    if str(result.get("password_auth_status") or "").strip().lower() != "verified":
        return False
    auth_method = str(result.get("auth_method") or "").strip().lower()
    return bool(auth_method) and "session_cookie" not in auth_method and result.get("session_reused") is not True


def _candidate_explicitly_rejected(result: dict) -> bool:
    code = str(result.get("error") or "")
    if code in {"password_reset_required", "password_change_required"}:
        return True
    if code != "password_rejected":
        return False
    if result.get("live_check_driver") != "rust":
        return True
    # Rust 旧二进制把所有 password_verify 400/401 都投影为 password_rejected；
    # 只有原始结构化原因明确为错误密码时，才据此重新执行远端 reset。
    diagnostic = result.get("auth_diagnostics") or {}
    try:
        payload = json.loads(diagnostic.get("detail") or "{}")
    except (TypeError, ValueError, AttributeError):
        return False
    if not isinstance(payload, dict):
        return False
    error = payload.get("error")
    remote_code = error.get("code") if isinstance(error, dict) else payload.get("code")
    return remote_code in {"incorrect_password", "invalid_password", "wrong_password"}


def _prime_login_required_reset(
    session, *, email: str, password: str, landing: str,
) -> None:
    """Prime the login-required reset state on the same auth session.

    OpenAI answers a saved-password login with HTTP 401
    ``password_reset_required``.  The subsequent /reset-password
    send-otp call is only accepted when it runs on that same session;
    starting a fresh forgot-password session returns ``invalid_auth_step``.
    """
    if not str(password or "").strip():
        raise ProtocolPasswordResetError(
            "password_missing", "登录后重置密码需要已保存的账号密码",
            stage="login_password", category="configuration",
            cause_code="password_missing",
        )
    path = urlparse(str(landing or "")).path.rstrip("/")
    if path != "/log-in/password":
        response = session.get(
            _AUTH + "/log-in/password",
            headers=session.get_auth_navigate_headers(referer=str(landing or _AUTH + "/")),
            allow_redirects=True,
        )
        status = int(getattr(response, "status_code", 0) or 0)
        if status != 200 or urlparse(str(getattr(response, "url", "") or "")).path.rstrip("/") != "/log-in/password":
            raise ProtocolPasswordResetError(
                "password_reset_login_page_unconfirmed",
                "未能进入登录密码页，登录后重置流程尚未开始",
                stage="login_password", cause_code="login_page_unconfirmed",
                detail={"http_status": status},
            )
    try:
        sentinel = request_sentinel_token(session, "password_verify")
        sentinel_header, so_header = build_sentinel_header(session, sentinel, "password_verify")
    except Exception as exc:
        raise ProtocolPasswordResetError(
            "password_reset_login_sentinel_failed",
            "登录后重置流程的 sentinel 获取失败，未提交密码",
            stage="login_password", category="network",
            cause_code="password_sentinel_failed", retryable=True,
        ) from exc
    headers = session.get_auth_headers(referer=_AUTH + "/log-in/password")
    headers["openai-sentinel-token"] = sentinel_header
    if so_header:
        headers["openai-sentinel-so-token"] = so_header
    try:
        response = session.post(
            _AUTH + "/api/accounts/password/verify",
            headers=headers,
            data=json.dumps({"password": password}, separators=(",", ":")),
            allow_redirects=False,
        )
    except Exception as exc:
        raise ProtocolPasswordResetError(
            "password_reset_login_request_unknown",
            "登录后重置流程的密码校验请求未完成，结果未知",
            stage="login_password", category="network",
            cause_code="password_verify_request_unknown", retryable=True,
            request_unknown=True,
        ) from exc
    status = int(getattr(response, "status_code", 0) or 0)
    try:
        payload = response.json() if getattr(response, "text", "") else {}
    except Exception:
        payload = {}
    error = payload.get("error") if isinstance(payload, dict) else None
    code = (
        str((error or {}).get("code") or "")
        if isinstance(error, dict)
        else str((payload or {}).get("code") or "")
        if isinstance(payload, dict) else ""
    )
    if status == 401 and code in {"password_reset_required", "password_change_required"}:
        return
    if 200 <= status < 300:
        raise ProtocolPasswordResetError(
            "password_reset_not_required",
            "登录密码已直接通过，当前账号不需要登录后重置密码",
            stage="login_password", cause_code="password_reset_not_required",
        )
    raise ProtocolPasswordResetError(
        "password_reset_login_rejected",
        "登录后重置流程的前置密码校验被远端拒绝",
        stage="login_password", cause_code=code or f"http_{status}",
        detail={"http_status": status, **({"remote_error_code": code} if code else {})},
    )


def run_protocol_password_reset(
    email: str,
    *,
    proxy=None,
    proxy_supplier=None,
    execution_fence=None,
    checkpoint=None,
    report=None,
    refresh_before_reset: bool = True,
    new_password: str | None = None,
    refresh_config_snapshot: dict | None = None,
    replay_mode: str = "auto",
    prime_login: bool = False,
) -> dict:
    """按可用注册快照选择来源内核，保留没有历史快照的普通改密能力。

    ``prime_login`` 用于登录页直接要求改密（``password_reset_required``）
    的账号：先在同一个认证会话里提交已保存密码，拿到 OpenAI 的
    reset-required 状态，再继续 /reset-password 流程。
    """
    from core.accounts.password_setup.replay import public_replay_result

    # 登录后重置依赖同一认证会话中的 reset-required 状态，不能按注册快照
    # 切换到普通改密的来源内核；历史候选的来源约束仍由恢复选择器校验。
    if prime_login:
        replay_mode = "compatible"
    replay_context = {"mode": replay_mode, "status": "compatible", "driver": "",
                      "snapshot": None, "reason": ""}
    result = _run_password_reset(
        email, proxy=proxy, proxy_supplier=proxy_supplier, execution_fence=execution_fence,
        checkpoint=checkpoint, report=report, refresh_before_reset=refresh_before_reset,
        new_password=new_password, refresh_config_snapshot=refresh_config_snapshot,
        replay_context=replay_context, prime_login=prime_login,
    )
    if (not result.get("ok") and replay_context.get("prior_request_unknown")
            and result.get("password_confirmed") is not True):
        # 前次未知不能因本轮发码/预检失败被投影为已明确拒绝。
        result.update(request_unknown=True, outcome="request_unknown", remote_receipt_state="unknown")
        result.setdefault("mutation_submitted", False)
        result.setdefault("action_dispatched", False)
    if "diagnostic" not in result:
        result["diagnostic"] = reset_diagnostic(result)
    return {**result, **public_replay_result(replay_context)}


def _run_password_reset(
    email: str, *, proxy=None, proxy_supplier=None, execution_fence=None,
    checkpoint=None, report=None, refresh_before_reset=True, new_password=None,
    refresh_config_snapshot=None, replay_context: dict, prime_login: bool = False,
) -> dict:
    """走忘记密码流程重置账号密码；返回与账号补全一致的结果字典。"""
    from core import db

    email = str(email or "").strip()
    account = db.get_account_by_email(email) or {}
    if not account:
        return _error("account_not_found", "configuration", message="账号不存在", mutation_submitted=False)
    owner = _manual_recovery_owner(email, account, execution_fence)
    if owner is None:
        return _error(
            "password_reset_execution_fence_missing",
            "runtime",
            message="改密需要有效的账号任务执行租约",
            mutation_submitted=False,
        )
    from core.auth.browser.password_recovery import PasswordRecoverySession
    from core.storage.accounts import password_recovery as recovery_store

    recovery = PasswordRecoverySession(**owner)
    try:
        # 当前 durable Task 已确认的密码归属优先，不能被后来任务的候选接管。
        recovery.resume_manual_password_change()
        if recovery.checkpoint is None:
            recovery.resume(allow_prepared_password_add=True)
    except (CancellationRequested, OperationCancelled, OperationLeaseLost):
        raise
    except recovery_store.PasswordRecoveryError as exc:
        from core.operations.errors import classify_task_error

        cause = classify_task_error("", error_code=f"password_recovery_{exc.code}") or {}
        return _error(
            "password_reset_checkpoint_failed",
            "runtime",
            message=f"改密检查点不可用：{cause.get('cause_summary') or exc.code}",
            stage="password_checkpoint",
            cause_code=exc.code,
            mutation_submitted=False,
        )
    prior_request_unknown = getattr(recovery.checkpoint, "state", "") in {"started", "unknown"}
    replay_context["prior_request_unknown"] = prior_request_unknown

    active_stage = "preflight"

    def note(stage: str, message: str, state: str = "running", **detail):
        nonlocal active_stage
        active_stage = stage
        if callable(report):
            try:
                report(stage=stage, state=state, message=message, detail=detail or None)
            except (CancellationRequested, OperationCancelled, OperationLeaseLost):
                raise
            except Exception:
                pass

    # 完整设备资料优先取设备表，其次取会话缓存；Cookie 仍从会话缓存恢复。
    from core.storage.accounts import device_profiles, protocol_sessions

    account_id = int(account.get("id") or 0)
    cached = {}
    try:
        cached = protocol_sessions.load_session(account_id, email) or {}
    except Exception:
        cached = {}
    remembered = {}
    try:
        remembered = device_profiles.load_profile(account_id, email) or {}
    except Exception:
        remembered = {}
    identity = _select_reset_identity(remembered, cached)

    session: BrowserSession | None = None
    replay_snapshot = None
    replay_provenance = None
    remote_dispatched = False
    reset_response_accepted = False
    from core.accounts.liveness import service as live_service

    refresh_driver = live_service._resolve_refresh_driver(None, config_snapshot=refresh_config_snapshot)

    def persist_operation_evidence(observed) -> None:
        if not isinstance(observed, dict):
            return
        try:
            from core.accounts.device_capture import persist_captured_snapshot

            persist_captured_snapshot(account_id, email, observed)
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            raise
        except Exception as exc:
            # 证据保存失败不撤销已经确认的远端密码或替换原始业务错误。
            logger.warning("[改密] 设备证据保存失败：type=%s", type(exc).__name__)

    def persist_error_evidence(exc) -> None:
        persist_operation_evidence(
            getattr(exc, "_device_operation_snapshot", None)
            or getattr(exc, "device_operation_snapshot", None)
            or getattr(exc, "device_snapshot", None)
        )

    def finish(auth: dict) -> dict:
        _validate_reset_auth(account, email, auth)
        if recovery.checkpoint is None or recovery.checkpoint.state != "confirmed":
            password = recovery.checkpoint.password if recovery.checkpoint is not None else ""
            confirmed = recovery.confirm("password_change_response", completion_pending=True)
            if (confirmed != password or recovery.checkpoint is None
                    or recovery.checkpoint.state != "confirmed"):
                raise recovery_store.PasswordRecoveryError("confirmation_uncommitted")
            note("login_password_result", "新密码已重新登录验证并写入本地", state="success",
                 checkpoint="password_change_confirmed")
        completed = _complete_reset(
            recovery=recovery, owner=owner, account=account, email=email, auth=auth,
            proxy=getattr(session, "proxy", None) or proxy, checkpoint=checkpoint, report=report,
        )
        return {**completed, "diagnostic": reset_diagnostic(
            completed, submitted=remote_dispatched, accepted=reset_response_accepted,
        )}

    def verify_candidate(password: str) -> dict:
        if replay_snapshot and replay_context["driver"] == "protocol_oss_2":
            from core.accounts.device_replay import authenticate_replayed_password

            note("login_password", "正在使用原协议内核和候选新密码重新登录",
                 driver="protocol_oss_2", checkpoint="password_change_verification")
            verification = authenticate_replayed_password(
                email, password, account=account, snapshot=replay_snapshot,
                proxy=proxy, checkpoint=checkpoint,
            )
        else:
            selected_driver = "rust" if replay_snapshot else refresh_driver
            note("login_password", "正在使用已保存的新密码重新登录",
                 driver="protocol_v2" if selected_driver in {"legacy", "protocol_v1"} else selected_driver,
                 configured_driver=refresh_driver, checkpoint="password_change_verification")
            verification = _run_password_verification(
                email, password, account=account,
                proxy=getattr(session, "proxy", None) or proxy,
                proxy_supplier=None if session is not None else proxy_supplier,
                identity={"device_snapshot": replay_snapshot} if replay_snapshot else identity,
                refresh_driver=selected_driver, checkpoint=checkpoint,
            )
        persist_operation_evidence(
            verification.get("_device_snapshot") or verification.get("_device_operation_snapshot")
            if isinstance(verification, dict) else None
        )
        return verification

    def mark_unknown() -> None:
        checkpoint_state = recovery.checkpoint
        if checkpoint_state is None or checkpoint_state.state != "started":
            return
        recovery.mark_unknown()

    def dispatched_fact() -> bool:
        """本 Run 的派发事实独立于此前候选的未知结果。"""
        return remote_dispatched

    def pending_unknown() -> bool:
        return prior_request_unknown

    def prepare_candidate(factory) -> str:
        return recovery.prepare(
            factory,
            **({"device_replay_provenance": replay_provenance}
               if replay_provenance is not None else {}),
        )

    try:
        if callable(checkpoint):
            checkpoint()
        recovered = recovery.checkpoint
        if (recovered is not None and recovered.state == "confirmed"
                and getattr(recovered, "completion_pending", None) is False):
            replay_context.update(status="completed_recheck")
            return _complete_reset(
                recovery=recovery, owner=owner, account=account, email=email,
                auth=None,
                proxy=proxy, checkpoint=checkpoint, report=report,
            )
        from core.accounts.password_setup.replay import ReplaySelectionError, select_recovery_replay_context

        try:
            replay_context.update(select_recovery_replay_context(
                account, recovered, mode=replay_context["mode"],
            ))
        except ReplaySelectionError as exc:
            replay_context.update(status="unavailable", reason=exc.code)
            if isinstance(exc.detail.get("source_metadata"), dict):
                replay_context["source_metadata"] = exc.detail["source_metadata"]
            unknown = getattr(recovered, "state", "") in {"started", "unknown"}
            if not unknown:
                note("device_replay", "缺少严格重放所需的注册设备证据", state="failed",
                     replay_status="unavailable", cause_code=exc.code)
            return _error(
                exc.code, "device", message="缺少严格重放所需的注册设备证据",
                stage="device_replay", cause_code=exc.code, mutation_submitted=False,
                request_unknown=unknown,
                password_confirmed=getattr(recovered, "state", "") == "confirmed",
                detail=exc.detail,
            )
        replay_snapshot = replay_context.get("snapshot")
        replay_provenance = replay_context.get("recovery_provenance")
        if replay_context.get("reason"):
            note("device_replay", "注册设备证据不足，本次按普通改密执行", state="skipped",
                 replay_status=replay_context["status"], cause_code=replay_context["reason"])
        elif replay_snapshot:
            note("device_replay", f"已绑定注册设备证据（{replay_context['driver']}）", state="success",
                 replay_status=replay_context["status"], driver=replay_context["driver"])
        if recovered is not None and recovered.state in {"started", "unknown", "confirmed"}:
            verification = verify_candidate(recovered.password)
            if _password_verification_accepted(verification):
                return finish(verification)
            # 只有远端明确拒绝候选密码时，才以同一候选重置；不把网络、MFA 或
            # Cookie 复用等未确认结果当成密码未生效。confirmed 永远只补收尾。
            code = str((verification or {}).get("error") or "")
            if recovered.state == "confirmed" or not _candidate_explicitly_rejected(verification or {}):
                return _error(
                    "password_reset_completion_auth_failed" if recovered.state == "confirmed" else "password_reset_unconfirmed",
                    str((verification or {}).get("error_category") or "auth"),
                    message="密码已确认，重新登录收尾未完成" if recovered.state == "confirmed"
                    else "候选密码尚未取得明确认证结果，可重跑继续核验",
                    retryable=True, request_unknown=recovered.state != "confirmed",
                    password_confirmed=recovered.state == "confirmed", stage="login_password",
                    cause_code=code or "password_auth_evidence_missing",
                    mutation_submitted=False,
                )

        _check_reset_mailbox(email)
        if replay_snapshot and replay_context["driver"] == "sentinel_rs" and not prime_login:
            from core.kernels.rust.sentinel_rs import run_native_password_reset
            from core.accounts.password_setup.transport_diagnostics import (
                native_password_reset_failure_diagnostics,
            )

            def prepare_native_candidate():
                return prepare_candidate(
                    lambda: str(new_password) if new_password is not None else generate_reset_password(
                        _saved_password(account),
                    ),
                )

            def dispatch_native_candidate():
                nonlocal remote_dispatched
                if callable(checkpoint):
                    checkpoint()
                prepare_candidate(lambda: recovery.checkpoint.password)
                if recovery.checkpoint is not None and recovery.checkpoint.state == "prepared":
                    recovery.mark_started()
                # ACK may reach native even if its pipe flush later fails.
                remote_dispatched = True

            native = run_native_password_reset(
                email, snapshot=replay_snapshot, account=account, cached_session=None,
                proxy=proxy, prepare_candidate=prepare_native_candidate,
                before_dispatch=dispatch_native_candidate,
                wait_for_otp=lambda after_ts: _wait_reset_otp(email, after_ts, check=checkpoint),
                checkpoint=checkpoint,
                report=lambda stage, state, detail=None: note(
                    stage, detail or "正在执行原生改密", state=state,
                ),
            )
            persist_operation_evidence(native.get("device_snapshot"))
            remote_dispatched = remote_dispatched or native.get("mutation_submitted") is True
            if native.get("reset_accepted") is not True:
                if remote_dispatched:
                    mark_unknown()
                return _error(
                    str(native.get("error_code") or native.get("cause_code") or "native_password_reset_failed"),
                    str(native.get("error_category") or "auth"),
                    message="原生改密尚未取得明确成功回执",
                    stage=str(native.get("stage") or "password_reset"),
                    cause_code=str(native.get("cause_code") or native.get("error_code") or "native_reset_unconfirmed"),
                    retryable=bool(native.get("retryable")),
                    request_unknown=bool(native.get("request_unknown")),
                    mutation_submitted=remote_dispatched,
                    rejected=remote_dispatched and native.get("request_unknown") is not True,
                    detail=native_password_reset_failure_diagnostics(native),
                )
            reset_response_accepted = True
            verify = verify_candidate(recovery.checkpoint.password)
            if not _password_verification_accepted(verify):
                mark_unknown()
                return _error(
                    "password_reset_unconfirmed", "auth",
                    message="新密码已提交，原内核密码认证尚未完成",
                    retryable=True, request_unknown=True, stage="login_password",
                    cause_code=str((verify or {}).get("error") or "password_auth_evidence_missing"),
                    mutation_submitted=True,
                )
            return finish(verify)

        if not replay_snapshot and refresh_before_reset and (_session_stale(account) or not _has_login_cookies(cached)):
            note("refresh_at", "改密前建立完整登录上下文，取得可重置的会话", state="running")
            refreshed_context = {}
            failure = _refresh_before_reset(
                email, proxy=proxy, proxy_supplier=proxy_supplier, account=account,
                refresh_driver=refresh_driver, authenticated_context=refreshed_context,
            )
            if failure is not None:
                note("refresh_at", str(failure.get("message") or "改密前刷新会话失败"), state="failed",
                     cause_code=failure.get("cause_code") or failure.get("error_code"))
                return failure
            note("refresh_at", "改密前登录上下文已就绪", state="success")
            account = db.get_account_by_email(email) or account
            cached = refreshed_context or protocol_sessions.load_session(account_id, email) or {}
            remembered = device_profiles.load_profile(account_id, email) or {}
            identity = _select_reset_identity(remembered, cached)
        if replay_snapshot:
            from core.accounts.device_replay import preflight_replayed_session

            session, authorize = preflight_replayed_session(
                email, proxy, replay_snapshot, checkpoint, account=account,
            )
        else:
            try:
                session, authorize = _network_preflight_with_retry(
                    email, proxy, proxy_supplier=proxy_supplier, identity=identity,
                )
            except ValueError:
                # 旧普通路径允许缺失画像；严格重放不会进入此分支。
                session, authorize = _network_preflight_with_retry(
                    email, proxy, proxy_supplier=proxy_supplier,
                )
        if not prime_login:
            # 登录后重置必须在同一个已登录/已确认 reset-required 的会话里继续；
            # 额外注入登录页的 auth_page 会让远端判成 invalid_auth_step。
            session = PasswordResetAuthPageSession(session)
        if not replay_snapshot and cached.get("cookies"):
            from core.accounts.liveness.protocol.v3 import _restore_cookies

            _restore_cookies(session, cached)
        if callable(checkpoint):
            checkpoint()
        authorize_response = session.get(
            authorize, headers=session.get_auth_navigate_headers(referer="https://chatgpt.com/"),
            allow_redirects=True,
        )
        authorize_landing = str(getattr(authorize_response, "url", "") or "")
        initial_authorize_path = urlparse(authorize_landing).path
        parsed_authorize = urlparse(authorize_landing)
        if (parsed_authorize.hostname == "auth.openai.com"
                and parsed_authorize.path.rstrip("/") == "/email-verification"):
            from core.accounts.liveness.protocol.v2 import _open_offered_password_login

            note("password_reset", "授权落在邮箱验证页，先进入已有密码登录入口")
            authorize_landing = _open_offered_password_login(session, authorize_landing)
        if prime_login:
            _prime_login_required_reset(
                session, email=email, password=_saved_password(account),
                landing=authorize_landing,
            )
            note("password_reset", "登录页已确认要求重置密码，继续重置流程")
        reset_response = session.get(
            _RESET_PAGE, headers=session.get_auth_navigate_headers(referer=_AUTH + "/log-in/password"),
            allow_redirects=True,
        )
        check_reset_page_response(reset_response)
        note(
            "password_reset", "已请求密码重置页面",
            authorize_status=getattr(authorize_response, "status_code", None),
            authorize_path=initial_authorize_path,
            password_entry_path=urlparse(authorize_landing).path,
            reset_status=getattr(reset_response, "status_code", None),
            reset_path=urlparse(str(getattr(reset_response, "url", "") or "")).path,
            restored_login_cookies=_has_login_cookies(cached),
            auth_page_present=bool(getattr(session, "_auth_page", False)),
        )
        # 本轮已选中的设备交给后续重新认证，旧认证 Cookie 不作为新会话保存。
        if getattr(session, "device_id", None) and isinstance(getattr(session, "browser_profile", None), dict):
            identity = {"device_id": session.device_id, "browser_profile": dict(session.browser_profile)}

        from config import email as email_cfg

        attempts = 1 + max(0, int(getattr(email_cfg, "OTP_RESEND_COUNT", 1) or 0))
        otp_code = None
        last_otp_error = None
        for attempt in range(1, attempts + 1):
            if callable(checkpoint):
                checkpoint()
            otp_after_ts = time.time()
            try:
                _send_reset_otp(session, report=report)
            except (CancellationRequested, OperationCancelled, OperationLeaseLost):
                raise
            except ProtocolPasswordResetError:
                raise
            except Exception as exc:  # noqa: BLE001
                try:
                    diagnostics = _capture_reset_request_error(exc)
                except Exception:
                    diagnostics = None
                if (
                    not isinstance(diagnostics, dict)
                    or diagnostics.get("native_wreq_error") is not True
                    or diagnostics.get("native_category") != "request"
                ):
                    raise
                diagnostics = dict(diagnostics)
                diagnostics.update(operation="email_otp_send", response_observed=False)
                raise ProtocolPasswordResetError(
                    "password_reset_request_failed",
                    "重置密码发码请求未完成，未收到远端响应",
                    stage="email_otp",
                    category="network",
                    cause_code="password_reset_request_failed",
                    retryable=True,
                    detail=diagnostics,
                ) from None
            note("password_reset_otp", f"发码请求返回，开始等待重置验证码（{attempt}/{attempts}）")
            try:
                otp_code = _wait_reset_otp(email, otp_after_ts, check=checkpoint)
                break
            except (CancellationRequested, OperationCancelled, OperationLeaseLost):
                raise
            except ProtocolPasswordResetError as exc:
                last_otp_error = exc
                if exc.code != "password_reset_otp_timeout":
                    raise
                if attempt >= attempts:
                    break
                note("password_reset_otp", f"验证码未到，重新发送（{attempt}/{attempts}）")
        if not otp_code:
            if last_otp_error is not None:
                raise last_otp_error
            note("password_reset_otp", "等待本轮重置验证码超时", state="failed",
                 cause_code="password_reset_otp_timeout")
            return _error("password_reset_otp_timeout", "email", stage="wait_otp",
                          message="等待本轮重置验证码超时", retryable=True)

        headers = session.get_auth_headers(referer=_AUTH + "/email-verification")
        response = session.post(_OTP_VALIDATE, headers=headers,
                                data=json.dumps({"code": otp_code}), allow_redirects=False)
        payload = check_reset_response(response, stage="validate_otp")
        observe_payload = getattr(session, "observe_payload", None)
        if callable(observe_payload):
            observe_payload(payload)
        continue_url = password_protocol._continuation(payload)
        if continue_url:
            from core.accounts.credentials import get_account_totp_secret_candidate

            if password_protocol._is_mfa_page(continue_url):
                continue_url = password_protocol._verify_mfa(
                    session, payload, continue_url, get_account_totp_secret_candidate(account),
                    checkpoint=checkpoint,
                )
            password_protocol._follow_password_page(
                session, continue_url, referer=_AUTH + "/email-verification", checkpoint=checkpoint,
            )
        elif (payload.get("page") or {}).get("type") not in {"new_password", "password_reset"}:
            raise ProtocolPasswordResetError(
                "password_reset_page_unconfirmed", "验码后尚未确认进入新密码步骤",
                stage="validate_otp", category="auth", cause_code="reset_page_missing", retryable=True,
            )
        note("password_reset_otp", "重置验证码校验通过", state="success")
        note("password_reset", "验证码通过，准备提交新密码")

        try:
            password = prepare_candidate(
                lambda: str(new_password) if new_password is not None else generate_reset_password(
                    _saved_password(account),
                ),
            )
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            raise
        except recovery_store.PasswordRecoveryError as exc:
            return _error(
                "password_reset_checkpoint_failed",
                "runtime",
                message=f"新密码候选写入失败：{exc.code}",
            )
        note("login_password", "新密码候选已写入本地，正在提交重置", checkpoint="password_reset_submitted")

        sentinel = request_sentinel_token(session, "password_reset")
        sentinel_header, so_header = build_sentinel_header(session, sentinel, "password_reset")
        headers = session.get_auth_headers(referer=_AUTH + "/reset-password/new-password")
        headers["openai-sentinel-token"] = sentinel_header
        if so_header:
            headers["openai-sentinel-so-token"] = so_header
        if replay_snapshot:
            # 原设备检查必须先于 started/派发事实，避免本地拒绝被记为远端未知。
            session._check()
        try:
            # unknown 重跑仍沿用同一候选，但每次最终 POST 前重新校验 Run 与租约。
            password = prepare_candidate(lambda: password)
            if recovery.checkpoint is not None and recovery.checkpoint.state == "prepared":
                recovery.mark_started()
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            raise
        except recovery_store.PasswordRecoveryError as exc:
            return _error(
                "password_reset_checkpoint_failed",
                "runtime",
                message=f"最终提交前检查点校验失败：{exc.code}",
            )
        remote_dispatched = True
        response = session.post(_PASSWORD_RESET, headers=headers,
                                data=json.dumps({"password": password}), allow_redirects=False)
        check_reset_response(response, stage="reset", result_unknown=True)
        reset_response_accepted = True
        note("password_reset", "重置请求已接受，开始用新密码重新登录验证", state="success")

        verify = verify_candidate(password)
        if not _password_verification_accepted(verify):
            mark_unknown()
            return _error(
                "password_reset_unconfirmed", "auth",
                message="新密码已提交，但未取得明确的密码认证成功证据",
                retryable=True, request_unknown=True, stage="login_password",
                cause_code=str((verify or {}).get("error") or "password_auth_evidence_missing"),
                mutation_submitted=True,
            )
        return finish(verify)
    except (CancellationRequested, OperationCancelled, OperationLeaseLost) as exc:
        persist_error_evidence(exc)
        if remote_dispatched:
            try:
                mark_unknown()
            except (CancellationRequested, OperationCancelled, OperationLeaseLost):
                raise
            except Exception:
                logger.warning("[改密] 取消后未知回执状态保存失败", exc_info=True)
        raise
    except ProtocolPasswordResetError as exc:
        persist_error_evidence(exc)
        confirmed = recovery.checkpoint is not None and recovery.checkpoint.state == "confirmed"
        if remote_dispatched and not confirmed:
            mark_unknown()
        unknown = (exc.request_unknown or reset_response_accepted or pending_unknown()) and not confirmed
        if not unknown and exc.stage:
            note(exc.stage, str(exc), state="failed", cause_code=exc.cause_code or exc.code)
        return _error(
            exc.code, exc.category, message=str(exc), retryable=exc.retryable,
            request_unknown=unknown, stage=exc.stage,
            cause_code=exc.cause_code, password_confirmed=confirmed, detail=exc.detail,
            mutation_submitted=dispatched_fact(),
            rejected=remote_dispatched and not reset_response_accepted and not exc.request_unknown and not confirmed,
        )
    except recovery_store.PasswordRecoveryError as exc:
        persist_error_evidence(exc)
        confirmed = recovery.checkpoint is not None and recovery.checkpoint.state == "confirmed"
        unknown = (remote_dispatched or pending_unknown()) and not confirmed
        msg = f"改密检查点或收尾写回失败：{exc.code}"
        if not unknown and active_stage:
            note(active_stage, msg, state="failed", cause_code=exc.code)
        return _error(
            "password_reset_checkpoint_failed", "runtime",
            message=msg, retryable=True,
            request_unknown=unknown, stage=active_stage,
            cause_code=exc.code, password_confirmed=confirmed,
            mutation_submitted=dispatched_fact(),
        )
    except Exception as exc:  # noqa: BLE001
        persist_error_evidence(exc)
        confirmed = recovery.checkpoint is not None and recovery.checkpoint.state == "confirmed"
        if remote_dispatched and not confirmed:
            try:
                mark_unknown()
            except (CancellationRequested, OperationCancelled, OperationLeaseLost):
                raise
            except Exception:
                logger.warning("[改密] 未知回执状态保存失败", exc_info=True)
        cause = str(getattr(exc, "code", "") or type(exc).__name__)
        unknown = (remote_dispatched or pending_unknown()) and not confirmed
        msg = f"{'密码已确认，收尾' if confirmed else '改密'}在 {active_stage} 阶段未完成：{cause}"
        if not unknown and active_stage:
            note(active_stage, msg, state="failed", cause_code=cause)
        return _error(
            "password_reset_completion_failed" if confirmed else "password_reset_stage_failed",
            str(getattr(exc, "category", "") or "runtime"),
            message=msg,
            retryable=cause != "auth_page_response_headers_invalid",
            request_unknown=unknown,
            password_confirmed=confirmed, stage=active_stage, cause_code=cause,
            mutation_submitted=dispatched_fact(),
        )
    finally:
        if session is not None:
            try:
                collector = getattr(session, "device_capture", None)
                if collector is not None:
                    persist_operation_evidence(collector.snapshot(
                        device_id=session.device_id,
                        emulation=getattr(session, "replay_emulation", ""),
                        capture_kind="operation", operation="password_reset",
                    ))
            except Exception as exc:
                logger.warning("[改密] 设备观察收尾失败：type=%s", type(exc).__name__)
            try:
                session.session.close()
            except Exception:
                pass
