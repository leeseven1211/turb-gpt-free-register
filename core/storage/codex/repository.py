"""Codex 凭证兼容入口与授权账号状态更新。"""
from __future__ import annotations

from sqlalchemy import BigInteger, Text, bindparam, cast, func, update
from sqlalchemy.dialects.postgresql import JSONB

from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import _now
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session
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
    model = record_model(record_store.CODEX_CREDENTIALS)
    promoted_counter = counter == "exported_count"
    extra = dict(extra or {})
    extra[timestamp] = now
    record_store.init()
    values = {'updated_at': now}
    data = model.data
    if promoted_counter:
        values['exported_count'] = model.exported_count + 1
    else:
        incremented = func.coalesce(cast(func.nullif(model.data[counter].astext, ''), BigInteger), 0) + 1
        data = data.op('||')(func.jsonb_build_object(cast(counter, Text), incremented))
    values['data'] = data.op('||')(bindparam('counter_extra', extra, type_=JSONB))
    statement = update(model).where(model.filename == name).values(**values).returning(model).execution_options(
        synchronize_session=False)
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        result = session.scalar(statement)
        raw = entity_row(record_store.CODEX_CREDENTIALS, result) if result is not None else None
    if raw is None:
        raise ValueError(f"凭证不存在: {name}")
    return record_store.merge_row(record_store.CODEX_CREDENTIALS, raw)


def mark_codex_exported(filename: str) -> dict:
    return _increment_codex_state(filename, counter="exported_count", timestamp="exported_at")


def _sub2_upload_fields(sub2api_account_id, backend_identity):
    extra = {"sub2_sync_error": None}
    if type(sub2api_account_id) is int and sub2api_account_id > 0 and backend_identity:
        extra.update(sub2api_account_id=sub2api_account_id, sub2api_backend_identity=backend_identity)
    return extra


def _apply_sub2_job_receipt(conn, credential, metadata, *, remote_account_id, backend):
    """调用方已锁定凭证与补传任务，按稳定凭证 ID 在同一事务内更新。"""
    if metadata["kind"] == "uploaded":
        changes = _sub2_upload_fields(remote_account_id, backend)
        changes.update(
            sub2_uploaded_count=int(credential.get("sub2_uploaded_count") or 0) + 1,
            sub2_uploaded_at=_now(),
        )
    elif metadata["kind"] == "failed":
        changes = {"sub2_sync_error": str(metadata["error"] or "")[:500] or None}
    else:
        raise ValueError("不支持的 Sub2API 元数据写入意图")
    return record_store.patch_row(record_store.CODEX_CREDENTIALS, credential["id"], changes, conn=conn)


def mark_codex_sub2_uploaded(
    filename: str, *, sub2api_account_id: int | None = None, backend_identity: str = "",
) -> dict:
    return _increment_codex_state(
        filename,
        counter="sub2_uploaded_count",
        timestamp="sub2_uploaded_at",
        extra=_sub2_upload_fields(sub2api_account_id, backend_identity),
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
