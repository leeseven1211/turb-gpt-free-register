"""识别注册代理故障、账号保护和线路恢复证据。"""

from core.registration.driver_selection import normalize_registration_driver


def _registration_proxy_retry_limit() -> int:
    """读取注册换线重试次数；只允许有限次数，避免任务无限占用线程。"""
    try:
        from config import proxy as proxy_config

        value = int(getattr(proxy_config, "REGISTRATION_PROXY_RETRIES", 2) or 0)
    except (TypeError, ValueError, ImportError):
        value = 2
    return max(0, min(3, value))


def _registration_proxy_retry_delay() -> float:
    try:
        from config import proxy as proxy_config

        value = float(getattr(proxy_config, "REGISTRATION_PROXY_RETRY_DELAY", 1.0) or 0)
    except (TypeError, ValueError, ImportError):
        value = 1.0
    return max(0.0, min(10.0, value))


def _is_transient_registration_proxy_error(error: object) -> bool:
    """只识别线路级瞬时错误，不把页面状态错误伪装成可重试。"""
    text = str(error or "").lower()
    if not text:
        return False
    markers = (
        "err_tunnel_connection_failed",
        "err_proxy_connection_failed",
        "err_connection_reset",
        "err_connection_closed",
        "err_timed_out",
        "proxy connection",
        "ssl_error_syscall",
        "err_ssl_protocol_error",
        "err_ssl_version_or_cipher_mismatch",
        "ssl handshake",
        "ssl protocol",
        "tls handshake",
        "tls error",
        "unexpected eof while reading",
        "remote end closed connection",
        "connection aborted",
        "chrome-error://chromewebdata/",
    )
    if any(marker in text for marker in markers):
        return True
    # A blank ChatGPT auth shell is recorded as an element-not-found error,
    # but it is a recoverable line-level failure when no account checkpoint
    # exists. The empty state snapshot is safe to retry with a new IP.
    empty_actions = "'actions': []" in text or '"actions": []' in text
    empty_inputs = "'inputs': []" in text or '"inputs": []' in text
    return (
        "找不到邮箱输入框/邮箱入口" in text
        and "chatgpt.com/auth/login" in text
        and empty_actions
        and empty_inputs
    )


def _is_pre_account_transport_failure(result: dict | None) -> bool:
    """识别认证页挂载前的线路失败，不把它升级成待人工对账。"""
    if not isinstance(result, dict):
        return False
    if (result.get("route_recovery_blocked") is True
            or result.get("cause_code") == "registration_route_close_failed"):
        return False
    if _has_registration_safety_fence(result):
        return False
    error_text = str(result.get("error") or "").strip().lower()
    if any(marker in error_text for marker in ("passwordtransitiontimeout", "密码提交", "password submit")):
        return False
    return _is_transient_registration_proxy_error(result.get("error"))


def _has_registration_safety_fence(result: dict) -> bool:
    """判断结果是否已有账号、检查点或明确不可用状态，禁止从头换线。"""
    dead_codes = {"account_deactivated", "account_deleted", "account_banned"}
    if (
        result.get("account_id") is not None
        or result.get("request_unknown")
        or result.get("pending_submission_id")
        or result.get("registration_pending")
        or str(result.get("access_token") or "").strip()
        or result.get("manual_reconcile")
        or result.get("email_permanently_unusable") is True
        or str(result.get("error_code") or "").strip().lower() in dead_codes
        or str(result.get("account_unusable_error_code") or "").strip().lower() in dead_codes
    ):
        return True
    for key in ("remote_identity", "remote_identity_state"):
        identity = str(result.get(key) or "").strip().lower()
        if identity not in {"", "unknown", "not_started"}:
            return True
    if str(result.get("remote_account_state") or "").strip().lower() not in {
        "", "unknown", "not_started"
    }:
        return True
    checkpoint = str(
        result.get("checkpoint") or result.get("registration_checkpoint") or ""
    ).strip().lower()
    if checkpoint not in {"", "created", "email_claimed", "auth_started"}:
        return True
    error_text = str(result.get("error") or "").strip().lower()
    return any(marker in error_text for marker in ("passwordtransitiontimeout", "密码提交", "password submit"))


def _confirmed_registration_proxy_transport_failure(result: object) -> bool:
    """连接故障和实际使用当前租约必须都有驱动明确事实，旧窗口不能污染新租约。"""
    return (
        isinstance(result, dict)
        and result.get("proxy_transport_failure") is True
        and result.get("current_lease_route_verified") is True
    )


def _job_uses_local_roxy_snapshot(job: dict) -> bool:
    """CF换线只信任务冻结的本地Roxy快照，不使用当前全局驱动回退。"""
    snapshot = job.get("config_snapshot")
    if not isinstance(snapshot, dict):
        data = job.get("data")
        snapshot = data.get("config_snapshot") if isinstance(data, dict) else None
    return (isinstance(snapshot, dict) and bool(snapshot.get("registration_driver"))
            and normalize_registration_driver(snapshot["registration_driver"]) == "roxy")


def _confirmed_registration_cf_proxy_failure(
    result: object,
    job: dict,
    *,
    email: str,
    fact_context: dict,
) -> bool:
    """本轮邮箱入口的CF强回执可隔离线路，不代表浏览器已允许重开。"""
    if (not isinstance(result, dict)
            or str(job.get("job_type") or "") not in {"registration", "registration_resume"}
            or not _job_uses_local_roxy_snapshot(job)
            or result.get("current_lease_route_verified") is not True
            or result.get("cause_code") != "auth_cloudflare_challenge"
            or result.get("success")
            or result.get("access_token")
            or result.get("core_persisted")):
        return False
    original_email = str(email or "").strip().casefold()
    if not original_email or original_email != str(result.get("email") or "").strip().casefold():
        return False
    job_email = str(job.get("email") or "").strip().casefold()
    if job_email and job_email != original_email:
        return False
    for key in ("checkpoint", "registration_checkpoint"):
        if str(result.get(key) or "").strip().lower() in {"core_persisted", "completed"}:
            return False
    diagnostics = result.get("cause_diagnostics")
    if (not isinstance(diagnostics, dict)
            or type(diagnostics.get("http_status")) is not int
            or diagnostics["http_status"] != 403
            or diagnostics.get("auth_endpoint") not in {"nextauth_signin", "nextauth_csrf"}
            or diagnostics.get("response_kind") != "cloudflare_challenge"):
        return False
    context = result.get("cf_proxy_rotation_context")
    if not isinstance(context, dict) or fact_context.get("job_id") != job.get("id"):
        return False
    for key in ("job_id", "attempt_id", "run_id", "execution_id"):
        current = fact_context.get(key)
        if (current is None or current == "" or type(context.get(key)) is not type(current)
                or context.get(key) != current):
            return False
    return True


def _confirmed_registration_cf_proxy_rotation(
    result: object,
    job: dict,
    *,
    email: str,
    fact_context: dict,
) -> bool:
    """只有当前CF事实且原环境已确认关闭，才允许在新租约上继续。"""
    return (
        _confirmed_registration_cf_proxy_failure(result, job, email=email, fact_context=fact_context)
        and result.get("cf_proxy_rotation_ready") is True
        and isinstance(result.get("cf_proxy_rotation_profile_id"), str)
    )


def _cf_proxy_new_ip_unverified_result(
    result: dict, *, previous_ip_present: bool, new_ip_present: bool, repeated_ip: bool,
    previous_cause: dict | None = None,
) -> dict:
    """只停止本轮不可核验的换线，保留CF原因、原身份和历史未知提交。"""
    return {
        **result,
        "cf_proxy_previous_cause": dict(previous_cause) if previous_cause is not None else {
            "cause_code": result.get("cause_code"),
            "cause_diagnostics": dict(result.get("cause_diagnostics") or {}),
        },
        "cause_code": "cf_proxy_new_ip_unverified",
        "cause_diagnostics": {"previous_exit_ip_present": previous_ip_present,
                              "exit_ip_present": new_ip_present, "exit_ip_repeated": repeated_ip},
        "error_code": "cf_proxy_new_ip_unverified",
        "error": "cf_proxy_new_ip_unverified: CF换线未获得可核验的新出口IP，停止本轮内部换线，保留原任务重跑",
    }
