# -*- coding: utf-8 -*-
"""Codex 授权账号凭证与操作状态仓储。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import _LOCK, _now
from core.storage.codex.workspace_metadata import workspace_metadata_changes

_CODEX_PLANS = {"free", "plus", "team", "pro", "enterprise"}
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


def _codex_identity(filename: str, content: dict) -> tuple[str, str]:
    without_prefix = Path(filename).stem.removeprefix("codex-")
    parts = without_prefix.rsplit("-", 1)
    inferred_plan = parts[1].lower() if len(parts) == 2 and parts[1].lower() in _CODEX_PLANS else ""
    fallback_email = parts[0] if inferred_plan else without_prefix
    return str(content.get("email") or fallback_email), inferred_plan


def _codex_payload(filename: str, content: dict) -> dict:
    from core.codex.token_refresh_service import oauth_metadata

    rendered = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
    email, plan = _codex_identity(filename, content)
    oauth = oauth_metadata(content)
    now = _now()
    return {
        "filename": filename,
        "email": email,
        "plan": plan,
        "account_id": str(content.get("account_id") or ""),
        "mtime": now,
        "updated_at": now,
        "oauth_status": oauth.get("oauth_status"),
        "oauth_expires_at": oauth.get("oauth_expires_at"),
        # 写入全新的 OAuth 凭证代表完整授权已经成功完成；清掉此前
        # refresh_token 失效留下的重授权标记，避免新凭证仍被显示为“需重授权”。
        # 这些字段位于 JSONB 中，upsert 时会用 null 覆盖旧值。
        "oauth_refresh_attempted_at": None,
        "oauth_refresh_error": None,
        "content": content,
        "type": content.get("type", "codex"),
        "last_refresh": content.get("last_refresh", ""),
        "expired": content.get("expired", ""),
        "access_token_preview": str(content.get("access_token") or "")[:32],
        "size": len(rendered.encode("utf-8")),
        "oauth_seconds_left": oauth.get("oauth_seconds_left"),
        "oauth_refreshable": oauth.get("oauth_refreshable"),
        "oauth_auto_refresh": oauth.get("oauth_auto_refresh"),
    }


def _codex_is_shared_workspace(filename_plan: str, content: dict) -> bool:
    """仅以明确的共享套餐标识区分 workspace；保留普通账号的更名语义。"""
    from core.codex.workspace_policy import _decode_jwt_payload

    shared_plans = {"team", "enterprise"}
    plans = (filename_plan, content.get("plan_type"), content.get("chatgpt_plan_type"))
    if any(str(plan or "").strip().lower() in shared_plans for plan in plans):
        return True
    for token_name in ("id_token", "access_token"):
        claims = _decode_jwt_payload(content.get(token_name))
        auth = claims.get("https://api.openai.com/auth")
        auth = auth if isinstance(auth, dict) else {}
        if str(auth.get("chatgpt_plan_type") or "").strip().lower() in shared_plans:
            return True
    return False


def _codex_identity_lock_key(filename: str, content: dict) -> tuple[str, tuple[Any, ...]]:
    """返回 Codex 凭证的大小写不敏感身份和数据库锁参数。"""
    email, plan = _codex_identity(filename, content)
    account_id = str(content.get("account_id") or "").strip()
    if account_id:
        # Team/enterprise 的 account_id 是共享 workspace，必须再区分成员。
        # 锁仍按 workspace 获取，与旧 account_id 分支共用以避免混合并发。
        if _codex_is_shared_workspace(plan, content):
            return f"codex-account:{account_id}", ("account_email", account_id, email.strip().lower())
        return f"codex-account:{account_id}", ("account_id", account_id)
    plan = str(plan or "").strip().lower()
    return f"codex-email:{email.strip().lower()}:{plan}", ("email_plan", email, plan)


def _upsert_codex_credential_record(filename: str, content: dict) -> int:
    """按账号身份原子保存凭证，并保留 OAuth 返回的邮箱大小写。"""
    from core.storage.accounts import account_is_deactivated

    payload = _codex_payload(filename, content)
    lock_key, identity = _codex_identity_lock_key(filename, content)
    table = postgres_store.qualified(record_store.CODEX_CREDENTIALS.name)
    existing_columns = (
        "id, account_id, email, data->>'workspace_name' AS workspace_name, data->>'name_source' AS name_source"
    )

    with record_store.transaction() as conn, conn.cursor() as cur:
        # 同一账号的不同邮箱大小写会映射到同一 advisory lock，避免两个授权
        # worker 同时查不到旧记录后各自插入一行。
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (lock_key,))
        if identity[0] == "account_id":
            cur.execute(
                f"SELECT {existing_columns} FROM {table} WHERE account_id = %s ORDER BY updated_at DESC, id DESC LIMIT 1 FOR UPDATE",
                (identity[1],),
            )
        elif identity[0] == "account_email":
            cur.execute(
                f"""
                SELECT {existing_columns} FROM {table}
                 WHERE account_id = %s
                   AND lower(btrim(COALESCE(email, ''))) = %s
                 ORDER BY updated_at DESC, id DESC
                 LIMIT 1 FOR UPDATE
                """,
                identity[1:],
            )
        else:
            cur.execute(
                f"""
                SELECT {existing_columns} FROM {table}
                 WHERE lower(COALESCE(email, '')) = lower(%s)
                   AND lower(COALESCE(plan, '')) = lower(%s)
                 ORDER BY updated_at DESC, id DESC
                 LIMIT 1 FOR UPDATE
                """,
                identity[1:],
            )
        existing = cur.fetchone()
        account = record_store.get_row_by(
            record_store.ACCOUNTS,
            "email",
            payload.get("email") or "",
            lower=True,
            conn=conn,
        )
        payload.update(workspace_metadata_changes(
            content, existing, shared_workspace=identity[0] == "account_email", account=account, conn=conn,
        ))
        account_deactivated = account_is_deactivated(account)
        account_reason = str((account or {}).get("account_status_reason") or "account_deactivated").strip()[:500]
        if account_deactivated:
            payload.update({
                "oauth_status": "deactivated",
                "oauth_account_status": "deactivated",
                "oauth_account_status_reason": account_reason,
                "oauth_account_status_at": (account or {}).get("account_status_at") or _now(),
                "oauth_reauth_required": True,
                "oauth_refresh_error": account_reason,
            })
        if existing:
            # 不带 created_at，避免一次重新授权把原始创建时间改掉；其余字段和
            # JSONB 内容使用 patch_row 的服务端合并语义，保留导出/同步统计。
            changes = dict(payload)
            changes.pop("created_at", None)
            if not account_deactivated:
                changes.update({
                    "oauth_account_status": None,
                    "oauth_account_status_reason": None,
                    "oauth_account_status_at": None,
                    "oauth_reauth_required": False,
                })
            record_store.patch_row(
                record_store.CODEX_CREDENTIALS,
                int(existing["id"]),
                changes,
                conn=conn,
            )
            return int(existing["id"])
        return record_store.upsert_row_by(
            record_store.CODEX_CREDENTIALS,
            "filename",
            payload,
            conn=conn,
        )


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


def save_codex_credential_record(filename: str, content: dict) -> None:
    """原子写入凭证行，不生成本地凭证或导出状态快照。"""
    name = _validate_codex_filename(filename)
    if not isinstance(content, dict):
        raise ValueError("Codex 凭证必须是 JSON 对象")
    _upsert_codex_credential_record(name, content)


def write_codex_credential(filename: str, content: dict) -> None:
    """覆盖一份数据库中的 Codex 凭证，不依赖兼容文件是否存在。"""
    name = _validate_codex_filename(filename)
    if record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", name) is None:
        raise ValueError(f"凭证不存在: {name}")
    save_codex_credential_record(name, content)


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


def _save_codex_export_state(state: dict) -> None:
    """兼容入口：只更新已存在的凭证行，不再保存独立事实副本。"""
    for filename, changes in (state or {}).items():
        row = record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", filename)
        if row:
            record_store.patch_row(record_store.CODEX_CREDENTIALS, int(row["id"]), dict(changes or {}))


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


def _patch_codex(filename: str, changes: dict) -> dict | None:
    row = _codex_row(filename)
    if row is None:
        return None
    record_store.patch_row(record_store.CODEX_CREDENTIALS, int(row["id"]), changes)
    return {**row, **changes}


def archive_codex(filename: str, archived: bool = True) -> dict | None:
    now = _now() if archived else None
    row = _patch_codex(filename, {"archived": bool(archived), "archived_at": now})
    return None if row is None else {"archived": bool(archived), "archived_at": now}


def read_codex_credential(filename: str) -> tuple[str, str]:
    name = _validate_codex_filename(filename)
    row = record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", name)
    content = row.get("content") if row else None
    if not isinstance(content, dict):
        raise ValueError(f"凭证不存在: {name}")
    return json.dumps(content, ensure_ascii=False, indent=2) + "\n", name


def _increment_codex_state(filename: str, *, counter: str, timestamp: str, extra: dict | None = None) -> dict:
    """数据库端原子递增状态计数，避免并发下载互相覆盖。"""
    from psycopg.rows import dict_row

    name = _validate_codex_filename(filename)
    now = _now()
    table = postgres_store.qualified(record_store.CODEX_CREDENTIALS.name)
    promoted_counter = counter == "exported_count"
    extra = dict(extra or {})
    extra[timestamp] = now
    record_store.init()
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        if promoted_counter:
            cur.execute(
                f"UPDATE {table} SET exported_count = exported_count + 1, "
                "data = data || %s::jsonb, updated_at = %s WHERE filename = %s RETURNING *",
                (json.dumps(extra, ensure_ascii=False), now, name),
            )
        else:
            extra_without_counter = dict(extra)
            cur.execute(
                f"UPDATE {table} SET data = data || jsonb_build_object(%s::text, "
                f"COALESCE(NULLIF(data->>(%s::text), '')::BIGINT, 0) + 1) || %s::jsonb, "
                "updated_at = %s WHERE filename = %s RETURNING *",
                (counter, counter, json.dumps(extra_without_counter, ensure_ascii=False), now, name),
            )
        raw = cur.fetchone()
    if raw is None:
        raise ValueError(f"凭证不存在: {name}")
    return record_store.merge_row(record_store.CODEX_CREDENTIALS, raw)


def mark_codex_exported(filename: str) -> dict:
    return _increment_codex_state(filename, counter="exported_count", timestamp="exported_at")


def mark_codex_sub2_uploaded(
    filename: str, *, sub2api_account_id: int | None = None, backend_identity: str = "",
) -> dict:
    extra = {"sub2_sync_error": None}
    if type(sub2api_account_id) is int and sub2api_account_id > 0 and backend_identity:
        extra.update(sub2api_account_id=sub2api_account_id, sub2api_backend_identity=backend_identity)
    return _increment_codex_state(
        filename,
        counter="sub2_uploaded_count",
        timestamp="sub2_uploaded_at",
        extra=extra,
    )


def mark_codex_sub2_sync_error(filename: str, error: str | None) -> dict:
    row = _patch_codex(filename, {"sub2_sync_error": str(error or "")[:500] or None})
    if row is None:
        raise ValueError(f"凭证不存在: {filename}")
    return row


def mark_codex_oauth_refresh(filename: str, *, error: str | None = None) -> dict:
    row = _patch_codex(filename, {
        "oauth_refresh_attempted_at": _now(),
        "oauth_refresh_error": str(error or "")[:500] or None,
    })
    if row is None:
        raise ValueError(f"凭证不存在: {filename}")
    return row


def reset_codex_exported(filename: str) -> None:
    row = _patch_codex(filename, {"exported_count": 0, "exported_at": None})
    if row is None:
        raise ValueError(f"凭证不存在: {filename}")


def delete_codex_credential(filename: str) -> bool:
    """只删除数据库凭证，不读取或清理历史兼容文件。"""
    name = _validate_codex_filename(filename)
    with _LOCK:
        row = record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", name)
        if row is None:
            return False
        with record_store.transaction() as conn:
            record_store.delete_rows(record_store.CODEX_CREDENTIALS, [int(row["id"])], conn=conn)
        return True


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
