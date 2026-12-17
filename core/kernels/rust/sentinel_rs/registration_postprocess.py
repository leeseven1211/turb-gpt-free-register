"""Rust 原生注册的无 HTTP 会话上下文、环境透传与后处理辅助。"""
from __future__ import annotations

import logging

from .remote_error import explain, http_failure, valid_status

logger = logging.getLogger(__name__)

_TWOFA_ERROR_CODES = frozenset({
    "already_enabled", "invalid_code", "invalid_otp", "otp_expired", "session_expired",
    "rate_limit_exceeded", "too_many_requests", "access_denied",
})


class NativeRegistrationSession:
    """供 sentinel_rs 注册生命周期使用的零 HTTP 会话对象，不依赖 BrowserSession。"""

    def __init__(self, *, proxy: str = "", device_id: str = "", browser_profile: dict | None = None):
        self.proxy = str(proxy or "").strip()
        self.device_id = str(device_id or "").strip()
        self.browser_profile = dict(browser_profile) if isinstance(browser_profile, dict) else {}

    def close(self) -> None:
        return None


def build_registration_env_overrides(options: dict | None = None) -> dict[str, str]:
    """根据当前配置和任务快照生成传递给 sentinel-rs 进程的环境变量开关。"""
    opts = options if isinstance(options, dict) else {}
    try:
        from config import openai_protocol as _protocol_cfg
        boot_enabled = bool(getattr(_protocol_cfg, "CHATGPT_AUTH_BOOTSTRAP_ENABLED", True))
        boot_strict = bool(getattr(_protocol_cfg, "CHATGPT_BOOTSTRAP_STRICT", False))
    except Exception:
        boot_enabled, boot_strict = True, False
    boot_enabled = bool(opts.get("bootstrap_enabled", boot_enabled))
    boot_strict = bool(opts.get("bootstrap_strict", boot_strict))
    try:
        from config import proxy as _proxy_cfg
        timeout = max(1, min(60, int(round(float(getattr(_proxy_cfg, "PLAN_CHECK_TIMEOUT", 15.0) or 15.0)))))
        max_attempts = max(1, min(4, int(getattr(_proxy_cfg, "PLAN_CHECK_MAX_ATTEMPTS", 2) or 2)))
        retry_ms = max(0, min(30_000, int(round(float(getattr(_proxy_cfg, "PLAN_CHECK_RETRY_DELAY", 1.5) or 0.0) * 1000))))
        raw_recheck = getattr(_proxy_cfg, "PLAN_CHECK_REGISTRATION_RECHECK_DELAY", 2.0)
        recheck_delay = 2.0 if raw_recheck is None else float(raw_recheck)
        recheck_ms = max(0, min(30_000, int(round(recheck_delay * 1000))))
    except Exception:
        timeout, max_attempts, retry_ms, recheck_ms = 15, 2, 1500, 2000

    return {
        "SENTINEL_ENABLE_BOOTSTRAP": "1" if boot_enabled else "0",
        "SENTINEL_BOOTSTRAP_STRICT": "1" if boot_strict else "0",
        "SENTINEL_ENABLE_PLAN_CHECK": "1" if bool(opts.get("plan_check_enabled", True)) else "0",
        "SENTINEL_PLAN_CHECK_TIMEOUT_SECONDS": str(timeout),
        "SENTINEL_PLAN_CHECK_MAX_ATTEMPTS": str(max_attempts),
        "SENTINEL_PLAN_CHECK_RETRY_DELAY_MS": str(retry_ms),
        # Rust 注册只执行单轮正式查询，在请求前先等待该延迟再查，以免刚建号尚未下发优惠。
        "SENTINEL_PLAN_CHECK_RECHECK_DELAY_MS": str(recheck_ms),
    }


def dispatch_checkpoint_prepare(data: dict, hooks: dict) -> dict:
    """处理来自 Rust 内核的 password / totp 持久化检查点请求。"""
    from core.operations.task_gateway import OperationLeaseLost
    from core.registration.service import StopRequested

    challenge = str(data.get("challenge_id") or "")
    kind = str(data.get("kind") or "password").strip().lower()
    persisted = False
    attempt_id = None
    if kind == "totp":
        persist = hooks.get("persist_totp")
        if callable(persist):
            try:
                saved = persist(str(data.get("email") or ""), str(data.get("secret") or ""))
                persisted = bool(saved and saved.get("persisted") is True)
                attempt_id = (saved or {}).get("attempt_id")
            except (StopRequested, OperationLeaseLost):
                raise
            except Exception:
                logger.error("sentinel-rs TOTP 密钥检查点落库失败")
    else:
        persist = hooks.get("persist_password")
        if callable(persist):
            try:
                saved = persist(str(data.get("email") or ""), str(data.get("password") or ""))
                persisted = bool(saved and saved.get("persisted") is True)
                attempt_id = (saved or {}).get("attempt_id")
            except (StopRequested, OperationLeaseLost):
                raise
            except Exception:
                logger.error("sentinel-rs 密码落库失败")
    return {"challenge_id": challenge, "persisted": persisted, "attempt_id": attempt_id}


def persist_native_session_cache(
    account_id: int,
    email: str,
    native_postprocess: dict | None,
    session_info: dict,
    device_snapshot: dict | None,
) -> bool:
    """将 Rust 进程回传的结构化 Cookie 与设备档案保存到私有会话缓存。"""
    if not isinstance(native_postprocess, dict):
        return False
    cookies = [dict(item) for item in (native_postprocess.get("cookies") or ()) if isinstance(item, dict)]
    device_id = str(
        native_postprocess.get("device_id")
        or (device_snapshot.get("device_id") if isinstance(device_snapshot, dict) else "")
        or ""
    ).strip()
    if not device_id and not cookies:
        return False
    browser_profile: dict = {}
    if isinstance(device_snapshot, dict):
        try:
            from core.registration.device_profile_capture import project_snapshot_to_device_profile

            projected = project_snapshot_to_device_profile(device_snapshot)
            if isinstance(projected, dict) and isinstance(projected.get("browser_profile"), dict):
                browser_profile = dict(projected["browser_profile"])
        except Exception:
            browser_profile = {}
    info = session_info if isinstance(session_info, dict) else {}
    payload = {
        "cookies": cookies,
        "device_id": device_id,
        "browser_profile": browser_profile,
        "user_id": str((info.get("user") or {}).get("id") or ""),
        "chatgpt_account_id": str((info.get("account") or {}).get("id") or ""),
        "device_snapshot": device_snapshot if isinstance(device_snapshot, dict) else None,
    }
    try:
        from core.storage.accounts import protocol_sessions

        return bool(protocol_sessions.save_session(int(account_id), email, payload))
    except Exception:
        logger.warning("sentinel-rs 私有会话缓存保存失败（已忽略，不影响账号结果）")
        return False


def apply_native_bootstrap_result(native_postprocess: dict | None, *, strict: bool) -> str | None:
    """解析 Rust `bootstrap` 事件；仅在 strict=True 且失败时返回非致命告警文案。"""
    outcome = native_postprocess.get("bootstrap") if isinstance(native_postprocess, dict) else None
    if not isinstance(outcome, dict) or not outcome.get("enabled"):
        logger.warning("Rust 内核未返回已启用的预热结果")
        return "登录态预热未完成：Rust 内核缺少预热结果" if strict else None
    if outcome.get("ok") is True:
        return None
    reason = http_failure(outcome.get("error")) or "Rust 预热阶段返回失败"
    logger.warning("Rust 登录态预热失败，核心账号已保存，%s", reason)
    return f"登录态预热未完成：{reason}" if strict else None


def apply_native_twofa_failure(native_postprocess: dict | None) -> str:
    """将 Rust `twofa` 失败事件格式化为脱敏中文诊断。"""
    outcome = native_postprocess.get("twofa") if isinstance(native_postprocess, dict) else None
    if not isinstance(outcome, dict):
        return "2FA 未完成：Rust 内核未返回 2FA 执行结果"
    status = valid_status(outcome.get("http_status"))
    kind = str(outcome.get("error_kind") or "").strip().lower()
    attempts = outcome.get("activate_attempts")
    stage = "activate" if type(attempts) is int and attempts > 0 else "enroll"

    if kind == "checkpoint_failed":
        return "2FA 未完成：TOTP 密钥落库检查点未通过"
    if kind == "transport_error":
        return f"2FA 未完成：MFA {stage} 传输失败"
    if kind in {"activate_unknown", "activate_rejected"}:
        stage = "activate"
    if kind == "auth_required401" and status is None:
        status = 401
    if status is None:
        if kind == "activate_unknown":
            return "2FA 未完成：MFA activate 传输失败"
        if kind == "activate_rejected":
            return "2FA 未完成：activate 返回 success=false"
        if kind == "invalid_response":
            return "2FA 未完成：生成 TOTP 验证码失败" if stage == "activate" else "2FA 未完成：MFA enroll 响应无效"
        return "2FA 未完成：Rust 内核未提供可确认的失败原因"

    message = f"2FA 未完成：MFA {stage} HTTP {status}"
    if kind == "activate_unknown":
        if status == 408:
            message += "（请求超时）"
        elif 200 <= status < 300:
            message += "，缺少明确的激活成功回执"
    elif kind == "activate_rejected":
        message += "，返回 success=false"
    elif kind == "invalid_response":
        message += "，响应字段缺失或格式无效"
    code = outcome.get("error_code")
    if isinstance(code, str) and code in _TWOFA_ERROR_CODES:
        message += f" code={code}"
    return explain(message, outcome.get("error_detail"))


def record_native_event(native_post: dict, kind: str, data: dict) -> None:
    """收集 Rust 进程上报的 session/bootstrap/plan_check/twofa 事件。"""
    if kind == "session":
        native_post["session_received"] = True
        sess = data.get("session")
        native_post["session"] = dict(sess) if isinstance(sess, dict) else None
        cookies = data.get("cookies")
        if isinstance(cookies, list):
            native_post["cookies"] = tuple(dict(item) for item in cookies if isinstance(item, dict))
        native_post["device_id"] = str(data.get("device_id") or "")
    elif kind in {"bootstrap", "plan_check", "twofa"}:
        native_post[kind] = dict(data) if data else None


def attach_native_postprocess(exc: BaseException, native_post: dict, device_snapshot: dict | None) -> None:
    """异常退出前将已收集的设备快照和会话事实挂到异常供 salvage 落库。"""
    if device_snapshot is not None:
        setattr(exc, "device_snapshot", device_snapshot)
    if native_post.get("session_received") or native_post.get("session") is not None:
        setattr(exc, "native_session", native_post["session"])
    if native_post.get("cookies"):
        setattr(exc, "native_cookies", native_post["cookies"])
    if native_post.get("device_id"):
        setattr(exc, "native_device_id", native_post["device_id"])


def terminate_process(process, reader_thread, otp_threads) -> None:
    """确保原生子进程与 IO/OTP 线程安全退出。"""
    import os
    import subprocess

    if process.poll() is None:
        for sig, timeout in ((15, 10), (9, 5)):
            try:
                os.killpg(os.getpgid(process.pid), sig)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                process.wait(timeout=timeout)
                break
            except subprocess.TimeoutExpired:
                continue
    for thread in otp_threads:
        thread.join(timeout=3)
    reader_thread.join(timeout=3)
    try:
        process.stdin.close()
    except Exception:
        pass
