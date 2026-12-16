# -*- coding: utf-8 -*-
"""账号及邮箱绑定的不可变加密设备快照仓储。"""
from __future__ import annotations
from sqlalchemy import func, select
from core.storage.orm.record_entities import AccountIdentity

import threading
from contextlib import nullcontext

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store, records as record_store
from core.storage.runtime_config import encrypt_private_text
from core.storage.orm.device_snapshots import find_existing, insert_snapshot, snapshot_rows
from core.storage.orm.session import orm_session
from core.storage.accounts.device_snapshot_codec import (
    DeviceSnapshotError, DeviceSnapshotConflict, _canonical, _capture_time,
    _decode, _digest, _metadata, _snapshot,
)
from core.storage.accounts.device_snapshot_schema import (
    create_table as _create_table,
)
from core.storage.accounts.rust_profile_sources import list_rust_profile_sources

_READY_KEY = None
_LOCK = threading.RLock()


def init() -> None:
    """Initialize independently of mutable profiles and private login sessions."""
    global _READY_KEY
    key = (postgres_store.database_url(), postgres_store.schema_name())
    with _LOCK:
        if _READY_KEY == key:
            return
        record_store.init()
        with postgres_store.connect() as conn:
            _create_table(conn)
        _READY_KEY = key


def save_snapshot(account_id: int, email: str, snapshot: dict, *, conn=None) -> dict:
    """Append evidence or return its existing ID; never replace registration."""
    normalized = str(email or "").strip().lower()
    if not normalized or isinstance(account_id, bool) or not isinstance(account_id, int) or account_id <= 0:
        raise DeviceSnapshotError("device_snapshot_invalid_account_identity")
    payload = _snapshot(snapshot)
    digest = _digest(payload)
    encrypted = encrypt_private_text(_canonical({
        "version": 1, "account_id": account_id, "email": normalized,
        "digest": digest, "snapshot": payload,
    }))
    if conn is None:
        init()
    context = nullcontext(conn) if conn is not None else postgres_store.connect()
    with context as connection:
        if conn is not None and _READY_KEY != (postgres_store.database_url(), postgres_store.schema_name()):
            # DDL participates in the caller transaction; no independent commit.
            _create_table(connection)
        with orm_session(connection) as session:
            statement = select(AccountIdentity.id).where(AccountIdentity.id == account_id,
                func.lower(func.trim(AccountIdentity.email)) == normalized).with_for_update()
            if session.scalar(statement) is None:
                raise DeviceSnapshotError("device_snapshot_account_email_mismatch")
        with orm_session(connection) as session:
            row = find_existing(session, account_id, normalized, payload["capture_kind"], digest)
            if row:
                if row["snapshot_digest"] != digest:
                    raise DeviceSnapshotConflict("device_snapshot_registration_conflict")
                if _decode(row, account_id, normalized) is None:
                    raise DeviceSnapshotError("device_snapshot_existing_evidence_unreadable")
                return {**_metadata(row, payload), "created": False}
            row = insert_snapshot(session, {
                "account_id": account_id, "normalized_email": normalized,
                "capture_kind": payload["capture_kind"],
                "registration_driver": payload["registration_driver"],
                "profile_driver": payload["profile_driver"], "snapshot_digest": digest,
                "encrypted_payload": encrypted, "captured_at": _capture_time(payload["captured_at"]),
            })
            return {**_metadata(row, payload), "created": True}


def _rows(account_id: int, email: str, *, capture_kind=None, driver=None, conn=None) -> list[dict]:
    normalized = str(email or "").strip().lower()
    if not normalized:
        return []
    if conn is None:
        init()
    context = nullcontext(conn) if conn is not None else postgres_store.connect()
    with context as connection:
        return snapshot_rows(connection, int(account_id), normalized,
                             capture_kind=capture_kind, driver=driver)



def load_registration_snapshot(account_id: int, email: str, *, registration_driver=None, conn=None) -> dict | None:
    """Return the immutable registration evidence for the current email."""
    rows = _rows(account_id, email, capture_kind="registration", driver=registration_driver, conn=conn)
    if not rows:
        return None
    snapshot = _decode(rows[0], int(account_id), str(email or "").strip().lower())
    return {**snapshot, "id": int(rows[0]["id"]), "digest": rows[0]["snapshot_digest"], "binding": {
        "account_id": int(account_id), "normalized_email": str(email or "").strip().lower(),
    }} if snapshot is not None else None


def load_latest_operation_snapshot(account_id: int, email: str, *, profile_driver=None, conn=None) -> dict | None:
    """Prefer actual operations; legacy imports are fallback evidence only."""
    rows = _rows(account_id, email, capture_kind="operation", driver=profile_driver, conn=conn)
    if not rows:
        return None
    normalized = str(email or "").strip().lower()
    fallback = None
    for row in rows:
        snapshot = _decode(row, int(account_id), normalized)
        if snapshot is None:
            return None
        result = {**snapshot, "id": int(row["id"]), "digest": row["snapshot_digest"], "binding": {
            "account_id": int(account_id), "normalized_email": normalized,
        }}
        if snapshot.get("operation") != "legacy_import":
            return result
        if fallback is None:
            fallback = result
    return fallback


def list_snapshot_metadata(account_id: int, email: str, *, conn=None) -> list[dict]:
    """Project provenance and hashes without exposing raw device observations."""
    normalized = str(email or "").strip().lower()
    result = []
    for row in _rows(account_id, normalized, conn=conn):
        snapshot = _decode(row, int(account_id), normalized)
        if snapshot is not None:
            result.append(_metadata(row, snapshot))
    return result


def save_captured_snapshot(account_id: int, email: str, snapshot: dict, *, conn=None) -> dict:
    """保存尽力而为的设备证据；失败只回滚调用方事务内的保存点。"""
    with conn.transaction() if conn is not None else nullcontext():
        return save_snapshot(account_id, email, snapshot, conn=conn)
