"""账号记录的兼容取值与复制格式。"""
from __future__ import annotations


def _account_secret_value(row: dict, field: str) -> str:
    field = (field or "").strip()
    if field == "email":
        return str(row.get("email") or "").strip()
    if field == "access_token":
        return str(row.get("access_token") or "")
    if field == "copy_line":
        return str(row.get("copy_line") or "")
    if field == "account_credentials_line":
        return "----".join((str(row.get("email") or ""), _account_password(row), str(row.get("totp_secret") or "")))
    if field in {"account_password", "registration_password", "login_password"}:
        return _account_password(row)
    if field in {"account_password_line", "registration_password_line", "login_password_line"}:
        password = _account_password(row)
        return f"{row.get('email') or ''}----{password}" if password else ""
    if field == "totp_secret":
        return str(row.get("totp_secret") or "")
    raise ValueError("field 仅支持 email/access_token/copy_line/account_credentials_line/account_password/account_password_line/totp_secret/chatgpt_session")


def _account_password(row: dict) -> str:
    extra = row.get("extra_json") or {}
    if isinstance(extra, str):
        try:
            import json
            extra = json.loads(extra)
        except (TypeError, ValueError):
            extra = {}
    if not isinstance(extra, dict):
        return ""
    return str(
        extra.get("account_password")
        or extra.get("login_password")
        or extra.get("registration_password")
        or ""
    )


def _account_registration_password(row: dict) -> str:
    """旧字段兼容别名；新账号统一使用 account_password。"""
    return _account_password(row)
