# -*- coding: utf-8 -*-
"""账号及邮箱绑定的不可变加密设备快照仓储。"""
from __future__ import annotations

import threading
from contextlib import nullcontext

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store, records as record_store
from core.storage.runtime_config import encrypt_private_text
from core.storage.orm.device_snapshots import registration_rows
from core.storage.accounts.device_snapshot_codec import (
    DeviceSnapshotError, DeviceSnapshotConflict, _canonical, _capture_time,
    _decode, _digest, _metadata, _snapshot,
)
from core.storage.accounts.device_snapshot_schema import (
    TABLE as _TABLE, create_table as _create_table,
)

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
        with connection.cursor(row_factory=dict_row) as cur:
            cur.execute(
                f"SELECT id FROM {postgres_store.qualified('registered_accounts')} "
                "WHERE id=%s AND lower(trim(email))=%s FOR UPDATE", (account_id, normalized),
            )
            if not cur.fetchone():
                raise DeviceSnapshotError("device_snapshot_account_email_mismatch")
            cur.execute(
                f"SELECT * FROM {postgres_store.qualified(_TABLE)} "
                "WHERE account_id=%s AND normalized_email=%s AND capture_kind=%s "
                "AND (snapshot_digest=%s OR capture_kind='registration')",
                (account_id, normalized, payload["capture_kind"], digest),
            )
            row = cur.fetchone()
            if row:
                if row["snapshot_digest"] != digest:
                    raise DeviceSnapshotConflict("device_snapshot_registration_conflict")
                if _decode(row, account_id, normalized) is None:
                    raise DeviceSnapshotError("device_snapshot_existing_evidence_unreadable")
                return {**_metadata(row, payload), "created": False}
            cur.execute(f"""
                INSERT INTO {postgres_store.qualified(_TABLE)}
                    (account_id, normalized_email, capture_kind, registration_driver,
                     profile_driver, snapshot_digest, encrypted_payload, captured_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s) RETURNING *
            """, (account_id, normalized, payload["capture_kind"], payload["registration_driver"],
                  payload["profile_driver"], digest, encrypted, _capture_time(payload["captured_at"])))
            row = cur.fetchone()
            return {**_metadata(row, payload), "created": True}


def _rows(account_id: int, email: str, *, capture_kind=None, driver=None, conn=None) -> list[dict]:
    normalized = str(email or "").strip().lower()
    if not normalized:
        return []
    if conn is None:
        init()
    conditions = ["d.account_id=%s", "d.normalized_email=%s", "lower(trim(a.email))=%s"]
    params = [int(account_id), normalized, normalized]
    if capture_kind is not None:
        conditions.append("d.capture_kind=%s")
        params.append(capture_kind)
    if driver is not None:
        field = "registration_driver" if capture_kind == "registration" else "profile_driver"
        conditions.append(f"d.{field}=%s")
        params.append(driver)
    context = nullcontext(conn) if conn is not None else postgres_store.connect(row_factory=dict_row)
    with context as connection:
        cursor = connection.cursor(row_factory=dict_row) if conn is not None else connection.cursor()
        with cursor as cur:
            cur.execute(f"""
                SELECT d.* FROM {postgres_store.qualified(_TABLE)} d
                JOIN {postgres_store.qualified('registered_accounts')} a ON a.id=d.account_id
                WHERE {" AND ".join(conditions)}
                ORDER BY COALESCE(d.captured_at, d.created_at) DESC, d.id DESC
            """, params)
            return cur.fetchall()


def load_registration_snapshot(account_id: int, email: str, *, registration_driver=None, conn=None) -> dict | None:
    """Return the immutable registration evidence for the current email."""
    normalized = str(email or "").strip().lower()
    if not normalized:
        return None
    if conn is None:
        init()
    context = nullcontext(conn) if conn is not None else postgres_store.connect()
    with context as connection:
        rows = registration_rows(connection, int(account_id), normalized, registration_driver)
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
