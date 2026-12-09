"""密码结果的展示投影；不改变认证或注册执行行为。"""
from __future__ import annotations

PASSWORD_AUTH_STATUSES = frozenset({"verified", "accepted", "rejected", "unknown", "skipped", "change_required"})
PASSWORD_CHANGE_CODES = ("password_change_required", "password_reset_required", "password_setup_password_reset_required")
PASSWORD_CHANGE_MESSAGE = "OpenAI 要求修改密码后重新登录"


def _requires_change(value: object) -> bool:
    text = str(value or "").strip()
    return text.lower() in PASSWORD_CHANGE_CODES or PASSWORD_CHANGE_MESSAGE in text


def password_auth_status(account: dict) -> str | None:
    """兼容历史改密错误；明确清除后的旧查活错误不再覆盖新密码回执。"""
    status = account.get("last_password_auth_status")
    if status == "change_required":
        return status
    error = account.get("last_auth_error_code")
    cleared = status in {"verified", "accepted"} and error == ""
    if not cleared and (_requires_change(error) or _requires_change(account.get("live_check_error"))):
        return "change_required"
    return status if isinstance(status, str) and status in PASSWORD_AUTH_STATUSES else None


def password_auth_changes(account: dict, result: dict) -> dict:
    """将当前远端错误写为需改密，其他未验证结果保留已有改密要求。"""
    diagnostics = result.get("auth_diagnostics")
    diagnostics = diagnostics if isinstance(diagnostics, dict) else {}
    auth_error = diagnostics.get("auth_error")
    auth_error = auth_error if isinstance(auth_error, dict) else {}
    required = not result.get("ok") and any(_requires_change(value) for value in (
        result.get("error_code"), result.get("cause_code"), result.get("error"), auth_error.get("code"),
    ))
    status = result.get("password_auth_status")
    if required:
        return {"last_password_auth_status": "change_required"}
    if status in {"verified", "accepted"}:
        error = str(result.get("error") or "")[:100] if not result.get("ok") else ""
        return {"last_password_auth_status": status, "last_auth_error_code": error}
    if password_auth_status(account) == "change_required":
        return {"last_password_auth_status": "change_required"}
    return {"last_password_auth_status": status} if isinstance(status, str) and status in PASSWORD_AUTH_STATUSES else {}
