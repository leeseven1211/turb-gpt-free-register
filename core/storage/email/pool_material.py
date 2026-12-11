"""邮箱素材格式、账号关联投影和单条敏感字段读取。"""
from __future__ import annotations

from core.storage import records as record_store
from core.storage._common import _POOL_SOURCE_SPECS
from core.storage.accounts.repository import account_line as _account_line
from core.storage.email.pool_lifecycle import _pool_row_by_email


def outlook_line(row: dict) -> str:
    """生成 Outlook 邮箱素材行。"""
    return "----".join([
        row.get("email") or "",
        row.get("password") or "",
        row.get("client_id") or "",
        row.get("refresh_token") or "",
    ])


_outlook_line = outlook_line


def generic_api_email_line(row: dict) -> str:
    """生成通用 API 邮箱素材行。"""
    return "----".join([
        row.get("email") or "",
        row.get("code_url") or "",
    ])


_generic_api_email_line = generic_api_email_line


def registered_email_line(row: dict) -> str:
    """生成注册成功邮箱素材行。"""
    return row.get("original_email_line") or row.get("email") or ""


_registered_email_line = registered_email_line


def _decorate_outlook(row: dict, account_by_email: dict[str, dict] | None = None) -> dict:
    out = dict(row)
    out["copy_line"] = _outlook_line(out)
    account = None
    if account_by_email is not None:
        account = account_by_email.get((out.get("email") or "").lower())
    if account:
        out["registered_account_id"] = account.get("id")
        out["access_token"] = account.get("access_token")
        out["access_token_preview"] = (
            (account.get("access_token") or "")[:40] + "..."
            if account.get("access_token")
            else ""
        )
        out["account_copy_line"] = _account_line(account)
        out["totp_secret"] = account.get("totp_secret")
    return out


def _decorate_generic_api_email(row: dict, account_by_email: dict[str, dict] | None = None) -> dict:
    out = dict(row)
    out["copy_line"] = _generic_api_email_line(out)
    out["password"] = out.get("password") or ""
    out["client_id"] = out.get("client_id") or ""
    out["refresh_token"] = out.get("refresh_token") or ""
    account = None
    if account_by_email is not None:
        account = account_by_email.get((out.get("email") or "").lower())
    if account:
        out["registered_account_id"] = account.get("id")
        out["access_token"] = account.get("access_token")
        out["access_token_preview"] = (
            (account.get("access_token") or "")[:40] + "..."
            if account.get("access_token")
            else ""
        )
        out["account_copy_line"] = _account_line(account)
        out["totp_secret"] = account.get("totp_secret")
    return out


def email_pool_secret(source: str, email: str, field: str) -> str:
    """按需读取一条邮箱素材的敏感字段；普通列表永不调用。"""
    spec = _POOL_SOURCE_SPECS.get(str(source or "").strip())
    if spec is None:
        raise ValueError("邮箱来源非法")
    row = _pool_row_by_email(spec, email)
    if row is None:
        raise LookupError("邮箱不存在")
    account = None
    if row.get("registered_account_id"):
        account = record_store.get_row(record_store.ACCOUNTS, int(row["registered_account_id"]))
    if account is None:
        account = record_store.get_row_by(record_store.ACCOUNTS, "email", row.get("email"), lower=True)
    key = str(field or "").strip()
    if key == "access_token":
        return str((account or {}).get("access_token") or row.get("access_token") or "")
    if key == "account_copy_line":
        return _account_line(account) if account else ""
    if key == "copy_line":
        if spec is record_store.OUTLOOK_POOL:
            return _outlook_line(row)
        if spec is record_store.GENERIC_API_POOL:
            line = _generic_api_email_line(row)
            return line + "----" + str(row["expires_at"]) if row.get("expires_at") else line
        return str(row.get("email") or "")
    if key in {"password", "client_id", "refresh_token", "code_url"}:
        return str(row.get(key) or "")
    raise ValueError("不支持的敏感字段")
