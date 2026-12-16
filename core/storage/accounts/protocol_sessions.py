# -*- coding: utf-8 -*-
"""Encrypted, account-bound protocol login sessions, never public account data."""
from __future__ import annotations

import json
import threading
from contextlib import nullcontext
from datetime import datetime, timedelta, timezone

from psycopg.rows import dict_row
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

from core.storage import postgres as postgres_store, records as record_store
from core.storage.runtime_config import decrypt_private_text, encrypt_private_text
from core.storage.accounts.entities import AccountProtocolSession
from core.storage.orm.record_entities import AccountIdentity
from core.storage.orm.session import orm_session

_TABLE = "account_protocol_sessions"
_READY_KEY = ""
_LOCK = threading.RLock()
_MAX_TTL_SECONDS = 7 * 86400


def _now(value=None):
    value = value or datetime.now(timezone.utc)
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


def init() -> None:
    global _READY_KEY
    key = (postgres_store.database_url(), postgres_store.schema_name())
    with _LOCK:
        if _READY_KEY == key:
            return
        record_store.init()
        with postgres_store.connect() as conn, conn.cursor() as cur:
            cur.execute(f"""
                CREATE TABLE IF NOT EXISTS {postgres_store.qualified(_TABLE)} (
                    account_id BIGINT PRIMARY KEY REFERENCES {postgres_store.qualified('registered_accounts')}(id) ON DELETE CASCADE,
                    normalized_email TEXT NOT NULL,
                    encrypted_payload TEXT NOT NULL,
                    expires_at TIMESTAMPTZ NOT NULL,
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
                )
            """)
        _READY_KEY = key


def save_session(account_id: int, email: str, payload: dict, *, now=None, ttl_seconds: int = 86400,
                 conn=None) -> bool:
    """Bind the ciphertext internally as well as in SQL to prevent row swapping."""
    if conn is None:
        init()
    normalized = str(email or "").strip().lower()
    if not normalized or not isinstance(payload, dict):
        raise ValueError("invalid_protocol_session")
    expires = _now(now) + timedelta(seconds=max(1, min(int(ttl_seconds), _MAX_TTL_SECONDS)))
    encrypted = encrypt_private_text(json.dumps({
        "version": 1, "account_id": int(account_id), "email": normalized,
        "expires_at": expires.isoformat(), "payload": payload,
    }, ensure_ascii=False))
    connection_context = nullcontext(conn) if conn is not None else postgres_store.connect()
    with connection_context as connection, orm_session(connection) as session:
        # 账号锁归调用方事务，防止换绑与加密会话写入并发。
        account = select(AccountIdentity.id).where(AccountIdentity.id == int(account_id),
            func.lower(func.trim(AccountIdentity.email)) == normalized).with_for_update()
        if session.scalar(account) is None:
            return False
        statement = insert(AccountProtocolSession).values(account_id=int(account_id), normalized_email=normalized,
            encrypted_payload=encrypted, expires_at=expires)
        statement = statement.on_conflict_do_update(index_elements=[AccountProtocolSession.account_id], set_={
            'normalized_email': statement.excluded.normalized_email, 'encrypted_payload': statement.excluded.encrypted_payload,
            'expires_at': statement.excluded.expires_at, 'updated_at': func.now(),
        })
        session.execute(statement)
    return True


def load_session(account_id: int, email: str, *, now=None, conn=None) -> dict | None:
    """Return only unexpired, decryptable data for the account's current email."""
    if conn is None:
        init()
    normalized = str(email or "").strip().lower()
    current = _now(now)
    connection_context = nullcontext(conn) if conn is not None else postgres_store.connect(row_factory=dict_row)
    with connection_context as connection, orm_session(connection) as session:
        stored = AccountProtocolSession
        statement = select(stored.encrypted_payload).join(AccountIdentity, AccountIdentity.id == stored.account_id).where(
            stored.account_id == int(account_id), stored.normalized_email == normalized,
            func.lower(func.trim(AccountIdentity.email)) == normalized, stored.expires_at > current)
        row = session.execute(statement).mappings().first()
    if not row:
        return None
    try:
        value = json.loads(decrypt_private_text(row["encrypted_payload"]))
        if (value.get("version") != 1 or value.get("account_id") != int(account_id)
                or value.get("email") != normalized
                or _now(datetime.fromisoformat(value["expires_at"])) <= current
                or not isinstance(value.get("payload"), dict)):
            return None
        return value["payload"]
    except Exception:
        # No raw ciphertext or decryption exception escapes to diagnostics.
        return None


def invalidate_session(account_id: int, email: str) -> None:
    init()
    statement = delete(AccountProtocolSession).where(AccountProtocolSession.account_id == int(account_id),
        AccountProtocolSession.normalized_email == str(email or '').strip().lower()).execution_options(synchronize_session=False)
    with postgres_store.connect() as conn, orm_session(conn) as session:
        session.execute(statement)


def invalidate_for_email_change_in_transaction(account_id: int, *, conn) -> None:
    """仅在已锁定账号且确认真实换绑时清除缓存，包含早期遗留的异邮箱行。"""
    statement = delete(AccountProtocolSession).where(
        AccountProtocolSession.account_id == int(account_id),
    ).execution_options(synchronize_session=False)
    with orm_session(conn) as session:
        session.execute(statement)
