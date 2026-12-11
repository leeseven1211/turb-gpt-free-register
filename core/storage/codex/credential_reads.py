"""Codex 凭证详情、历史兼容查询和列表投影。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.storage import records as record_store


_CODEX_STATE_FIELDS = (
    "exported_at", "exported_count", "sub2_uploaded_at", "sub2_uploaded_count",
    "sub2_sync_error", "oauth_refresh_attempted_at", "oauth_refresh_error",
    "archived", "archived_at",
)

def _validate_codex_filename(filename: str) -> str:
    name = str(filename or "").strip()
    if not name.startswith("codex-") or not name.endswith(".json"):
        raise ValueError(f"非法文件名: {filename}")
    if "/" in name or "\\" in name or ".." in name:
        raise ValueError(f"非法文件名: {filename}")
    return name


def validate_codex_filename(filename: str) -> str:
    """校验并返回合法的 Codex 凭证文件名。"""
    return _validate_codex_filename(filename)


def _codex_dir() -> Path:
    from core.storage import db_legacy

    return db_legacy._CODEX_DIR


def _codex_public_row(row: dict) -> dict:
    from core.codex.token_refresh_service import (
        oauth_metadata,
        refresh_error_requires_reauth,
        sub2api_status_requires_reauth,
    )

    content = row.get("content") if isinstance(row.get("content"), dict) else {}
    oauth = oauth_metadata(content)
    account_status = str(row.get("oauth_account_status") or "").strip().lower()
    if account_status == "deactivated":
        oauth["oauth_status"] = "deactivated"
        oauth["oauth_reauth_required"] = True
    return {
        "filename": row.get("filename"),
        "path": str(_codex_dir() / str(row.get("filename") or "")),
        "email": row.get("email") or content.get("email") or "",
        "plan": row.get("plan") or "",
        "account_id": row.get("account_id") or content.get("account_id") or "",
        "type": row.get("type") or content.get("type", "codex"),
        "last_refresh": row.get("last_refresh") or content.get("last_refresh", ""),
        "expired": row.get("expired") or content.get("expired", ""),
        "access_token_preview": row.get("access_token_preview") or str(content.get("access_token") or "")[:32],
        "size": int(row.get("size") or 0),
        "mtime": row.get("mtime") or row.get("updated_at"),
        "exported_at": row.get("exported_at"),
        "exported_count": int(row.get("exported_count") or 0),
        "sub2_uploaded_at": row.get("sub2_uploaded_at"),
        "sub2_uploaded_count": int(row.get("sub2_uploaded_count") or 0),
        "sub2_sync_error": row.get("sub2_sync_error"),
        "sub2api_account_id": row.get("sub2api_account_id"),
        "sub2api_status": row.get("sub2api_status"),
        "sub2api_http_status": row.get("sub2api_http_status"),
        "oauth_refresh_attempted_at": row.get("oauth_refresh_attempted_at"),
        "oauth_refresh_error": row.get("oauth_refresh_error"),
        "oauth_account_status": row.get("oauth_account_status"),
        "oauth_account_status_reason": row.get("oauth_account_status_reason"),
        "oauth_account_status_at": row.get("oauth_account_status_at"),
        "oauth_reauth_required": bool(row.get("oauth_reauth_required")) or bool(oauth.get("oauth_reauth_required")),
        "archived": bool(row.get("archived")),
        "archived_at": row.get("archived_at"),
        **oauth,
        "oauth_reauth_required": (
            refresh_error_requires_reauth(row.get("oauth_refresh_error"))
            or sub2api_status_requires_reauth(row.get("sub2api_http_status"))
        ),
    }


def codex_public_row(row: dict) -> dict:
    """将数据库凭证行投影为公开展示字典。"""
    return _codex_public_row(row)


def _sync_codex_credentials_collection() -> dict:
    """兼容旧调用：返回数据库行映射；不会扫描目录，也不会在 GET 中写数据。"""
    return {
        str(row.get("filename")): row
        for row in record_store.list_rows(record_store.CODEX_CREDENTIALS, order_by="id")
    }


def _load_codex_export_state() -> dict:
    """兼容旧测试/内部调用：导出状态同样从凭证行投影。"""
    result = {}
    for row in record_store.list_rows(record_store.CODEX_CREDENTIALS, order_by="id"):
        state = {
            field: row.get(field)
            for field in _CODEX_STATE_FIELDS
            if field not in {"archived"} and row.get(field) not in (None, "")
        }
        state["archived"] = bool(row.get("archived"))
        result[str(row.get("filename"))] = state
    return result


def list_codex_accounts(
    archived: str | bool | None = "0", date_from: str | None = None, date_to: str | None = None,
) -> list[dict]:
    """读取数据库中的 Codex 凭证元数据；列表请求不访问兼容目录。"""
    where = []
    params: list[Any] = []
    if archived in (True, "1", "true", "yes", "only"):
        where.append("archived IS TRUE")
    elif archived not in ("all", "include"):
        where.append("archived IS FALSE")
    if date_from:
        where.append("LEFT(COALESCE(mtime, updated_at), 10) >= %s")
        params.append(str(date_from)[:10])
    if date_to:
        where.append("LEFT(COALESCE(mtime, updated_at), 10) <= %s")
        params.append(str(date_to)[:10])
    rows = record_store.list_rows(
        record_store.CODEX_CREDENTIALS,
        where=" AND ".join(where),
        params=params,
        order_by="COALESCE(mtime, updated_at) DESC, id DESC",
    )
    return [_codex_public_row(row) for row in rows]


def _codex_row(filename: str) -> dict | None:
    return record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", _validate_codex_filename(filename))


def read_codex_credential(filename: str) -> tuple[str, str]:
    name = _validate_codex_filename(filename)
    row = record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", name)
    content = row.get("content") if row else None
    if not isinstance(content, dict):
        raise ValueError(f"凭证不存在: {name}")
    return json.dumps(content, ensure_ascii=False, indent=2) + "\n", name


def codex_accounts_summary() -> dict:
    total = record_store.count_rows(record_store.CODEX_CREDENTIALS, where="archived IS FALSE")
    exported = record_store.count_rows(
        record_store.CODEX_CREDENTIALS,
        where=(
            "archived IS FALSE AND (exported_count > 0 "
            "OR COALESCE(NULLIF(data->>'sub2_uploaded_count', '')::BIGINT, 0) > 0)"
        ),
    )
    return {"total": total, "exported": exported, "pending": total - exported}
