"""执行前的会话材料、候选验证证据和手动改密检查点围栏。"""
from __future__ import annotations

import json
import math
from types import ModuleType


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


def select_reset_identity(entry: ModuleType, remembered: dict, cached: dict) -> dict | None:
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
        if impersonate and not entry._protocol_impersonate_supported(impersonate):
            entry.logger.info(
                "[改密] 跳过当前传输不支持的设备 TLS 档位：%s",
                impersonate,
            )
            continue
        identity = {"device_id": device_id, "browser_profile": dict(profile)}
        if impersonate:
            identity["chrome_identity"] = {"impersonate": impersonate}
        return identity
    return None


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
