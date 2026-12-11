"""Codex 凭证兼容入口与授权账号状态更新。"""
from __future__ import annotations

import json

from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import _now
from core.storage.codex.credential_reads import (
    _CODEX_STATE_FIELDS as _CODEX_STATE_FIELDS,
    _codex_dir as _codex_dir,
    _codex_public_row as _codex_public_row,
    _codex_row,
    _load_codex_export_state as _load_codex_export_state,
    _sync_codex_credentials_collection as _sync_codex_credentials_collection,
    _validate_codex_filename,
    codex_accounts_summary as codex_accounts_summary,
    codex_public_row as codex_public_row,
    list_codex_accounts as list_codex_accounts,
    read_codex_credential as read_codex_credential,
    validate_codex_filename as validate_codex_filename,
)
from core.storage.codex.credential_writes import (
    _CODEX_PLANS as _CODEX_PLANS,
    _codex_identity as _codex_identity,
    _codex_identity_lock_key as _codex_identity_lock_key,
    _codex_is_shared_workspace as _codex_is_shared_workspace,
    _codex_payload as _codex_payload,
    _upsert_codex_credential_record as _upsert_codex_credential_record,
    delete_codex_credential as delete_codex_credential,
    save_codex_credential_record as save_codex_credential_record,
    write_codex_credential as write_codex_credential,
)


def _save_codex_export_state(state: dict) -> None:
    """兼容入口：只更新已存在的凭证行，不再保存独立事实副本。"""
    for filename, changes in (state or {}).items():
        row = record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", filename)
        if row:
            record_store.patch_row(record_store.CODEX_CREDENTIALS, int(row["id"]), dict(changes or {}))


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
