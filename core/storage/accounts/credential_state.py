"""当前 ChatGPT Token 的统一状态投影，不采用未绑定的历史查活结果。"""
from __future__ import annotations

import re
from datetime import datetime, timezone


EXPIRY_PATTERN = (
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}"
    r"(?:[T ](?:[01][0-9]|2[0-3]):[0-5][0-9]"
    r"(?::[0-5][0-9](?:[.][0-9]{1,6})?)?"
    r"(?:[zZ]|[+-](?:0[0-9]|1[0-5]):?[0-5][0-9])?)?$"
)
_EXPIRY = re.compile(EXPIRY_PATTERN)
_ALIAS = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_TRUE = {"true", "1", "yes"}


def _revision_text(value) -> str | None:
    if type(value) is int and value >= 0:
        return str(value)
    if isinstance(value, str) and re.fullmatch(r"0|[1-9][0-9]*", value):
        return value
    return None


def _expiry(value) -> datetime | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not _EXPIRY.fullmatch(value):
        return None
    if value.endswith(("z", "Z")):
        value = value[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(value)
    except (ValueError, OverflowError):
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed


def token_state(row: dict) -> str:
    """完整账号和轻量列表共用状态；未绑定到本版凭据的事实保持待验证。"""
    present = (
        row.get("account_has_access_token") is True
        or row.get("has_access_token") is True
        or bool(str(row.get("access_token") or "").strip())
    )
    if not present:
        return "none"
    revision = _revision_text(row.get("token_revision"))
    if revision is None:
        return "unverified"
    if _revision_text(row.get("token_metadata_revision")) == revision:
        expires = _expiry(row.get("token_expires_at"))
        expired = str(row.get("token_expired") or "").strip().lower() in _TRUE
        if expired or (expires is not None and expires <= datetime.now(timezone.utc)):
            return "expired"
    if _revision_text(row.get("token_verification_revision")) != revision:
        return "unverified"
    state = str(row.get("token_verification_state") or "").strip().lower()
    if state == "verified":
        return "has"
    if state == "rejected":
        status = str(row.get("token_verification_http_status") or "").strip()
        return f"invalid_{status}" if status in {"401", "403"} else "invalid_other"
    return "unverified"


def token_state_sql(alias: str = "a") -> str:
    """生成列表、精确计数和批量范围共用的 SQL，不转换不可信 JSON 数字。"""
    if not isinstance(alias, str) or not _ALIAS.fullmatch(alias):
        raise ValueError("Token 状态投影的表别名无效")
    from psycopg.sql import Literal

    from core.storage import postgres

    table = postgres.quote_identifier(alias)
    revision = f"{table}.token_revision"
    metadata_revision = f"{table}.token_metadata_revision"
    evidence_revision = f"{table}.token_verification_revision"
    state = f"LOWER(BTRIM(COALESCE({table}.token_verification_state, '')))"
    status = f"BTRIM(COALESCE({table}.token_verification_http_status::TEXT, ''))"
    metadata_bound = f"({revision} >= 0 AND {metadata_revision} = {revision})"
    evidence_bound = f"({revision} >= 0 AND {evidence_revision} = {revision})"
    expiry_text = f"BTRIM({table}.token_expires_at)"
    expiry_pattern = Literal(EXPIRY_PATTERN).as_string()
    # 使用内建安全解析，避免在模块导入时把函数名固定到错误的数据库 schema。
    expiry = f"""CASE WHEN {expiry_text} ~ {expiry_pattern}
        AND pg_input_is_valid({expiry_text}, 'timestamp with time zone') THEN
            CASE WHEN {expiry_text} ~ '([zZ]|[+-][0-9]{{2}}:?[0-9]{{2}})$'
                THEN {expiry_text}::TIMESTAMPTZ
                ELSE {expiry_text}::TIMESTAMP AT TIME ZONE 'UTC' END
        ELSE NULL END"""
    expired = f"COALESCE({table}.account_token_expired, FALSE)"
    return f"""CASE
        WHEN NOT COALESCE({table}.account_has_access_token, FALSE) THEN 'none'
        WHEN {metadata_bound} AND ({expired} OR {expiry} <= CURRENT_TIMESTAMP) THEN 'expired'
        WHEN {evidence_bound} AND {state} = 'verified' THEN 'has'
        WHEN {evidence_bound} AND {state} = 'rejected' THEN
            CASE {status} WHEN '401' THEN 'invalid_401' WHEN '403' THEN 'invalid_403'
                ELSE 'invalid_other' END
        ELSE 'unverified'
    END"""
