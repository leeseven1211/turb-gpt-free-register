"""当前 Token 状态的公开摘要，内部版本及凭据引用不进入 API。"""
from __future__ import annotations

import re
from datetime import datetime

from core.storage.accounts.credential_state import token_state


TOKEN_PUBLIC_FIELDS = (
    "token_state", "token_expired", "token_expires_at",
    "token_verification_http_status", "token_verification_cause_code",
    "token_verification_source", "token_verification_checked_at",
)
_SAFE_CODE = re.compile(r"^[A-Za-z0-9_.:-]{1,120}$")


def _bound(row: dict, key: str) -> bool:
    revision = row.get("token_revision")
    return type(revision) is int and revision >= 0 and str(row.get(key)) == str(revision)


def _safe_code(value) -> str | None:
    return value if isinstance(value, str) and _SAFE_CODE.fullmatch(value) else None


def _safe_time(value) -> str | None:
    if not isinstance(value, str) or len(value) > 40:
        return None
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    return value


def public_token_projection(row: dict) -> dict:
    """返回权威清空值，防止状态轮询把上一版的提示留在页面。"""
    result = dict.fromkeys(TOKEN_PUBLIC_FIELDS)
    result["token_state"] = token_state(row)
    if _bound(row, "token_metadata_revision"):
        expired = row.get("token_expired")
        if expired is None or isinstance(expired, bool):
            result["token_expired"] = expired
        result["token_expires_at"] = _safe_time(row.get("token_expires_at"))
    if _bound(row, "token_verification_revision"):
        status = row.get("token_verification_http_status")
        if type(status) is int and 100 <= status <= 599:
            result["token_verification_http_status"] = status
        result["token_verification_cause_code"] = _safe_code(row.get("token_verification_cause_code"))
        result["token_verification_source"] = _safe_code(row.get("token_verification_source"))
        result["token_verification_checked_at"] = _safe_time(row.get("token_verification_checked_at"))
    return result
