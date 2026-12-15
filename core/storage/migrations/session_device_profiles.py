"""从协议会话回填设备画像的固定清单读写。"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone

from cryptography.fernet import Fernet, InvalidToken
from psycopg import sql

from .legacy_device_payload import _clean_profile
from .device_support import (
    _REQUIRED_PROFILE_FIELDS,
    _SOURCE,
    BackfillError,
    Config,
    _cipher,
    _connect,
    _digest,
    _require_tables,
    _scope,
    _utc,
)


def _device_payload(row: dict, email: str, cipher: Fernet) -> tuple[dict | None, str | None]:
    if not email or row["normalized_email"] != email:
        return None, "account_binding_changed"
    try:
        envelope = json.loads(cipher.decrypt(row["encrypted_payload"].encode("ascii")).decode("utf-8"))
    except (InvalidToken, ValueError, UnicodeError, AttributeError):
        return None, "source_decryption_failed"
    if (
        not isinstance(envelope, dict) or type(envelope.get("version")) is not int
        or envelope["version"] != 1 or type(envelope.get("account_id")) is not int
        or envelope["account_id"] != row["account_id"] or envelope.get("email") != email
        or not isinstance(envelope.get("payload"), dict)
    ):
        return None, "envelope_binding_invalid"
    source = envelope["payload"]
    device_id, profile = source.get("device_id"), source.get("browser_profile")
    if not isinstance(device_id, str) or not device_id.strip():
        return None, "device_id_missing"
    if not isinstance(profile, dict) or not _REQUIRED_PROFILE_FIELDS.issubset(profile):
        return None, "incomplete_profile"
    # 离线迁移和显式回填共用白名单，禁止把未知对象转成包含私密材料的字符串。
    clean = _clean_profile(profile)
    if not _REQUIRED_PROFILE_FIELDS.issubset(clean):
        return None, "incomplete_profile"
    payload = {"device_id": device_id, "browser_profile": clean}
    impersonate = source.get("impersonate") or profile.get("impersonate")
    if isinstance(impersonate, str) and impersonate.strip():
        payload["impersonate"] = impersonate
    return payload, None

def _scan(config: Config) -> dict:
    cipher = _cipher(config)
    with _connect(config, read_only=True) as conn:
        _require_tables(conn, config)
        scope = _scope(conn, config)
        rows = conn.execute(sql.SQL("""
            SELECT s.account_id,s.normalized_email,s.encrypted_payload,s.updated_at,
                   a.email AS current_email,d.account_id AS device_account_id
            FROM {} s LEFT JOIN {} a ON a.id=s.account_id
            LEFT JOIN {} d ON d.account_id=s.account_id ORDER BY s.account_id
        """).format(
            sql.Identifier(config.schema, _SOURCE),
            sql.Identifier(config.schema, "registered_accounts"),
            sql.Identifier(config.schema, "account_device_profiles"),
        )).fetchall()
        candidates, skipped = [], Counter()
        for row in rows:
            if row["device_account_id"] is not None:
                skipped["existing_device"] += 1
                continue
            email = str(row["current_email"] or "").strip().lower()
            payload, reason = _device_payload(row, email, cipher)
            if reason:
                skipped[reason] += 1
                continue
            candidates.append({
                "account_id": row["account_id"], "email_sha256": _digest(email),
                "source_cipher_sha256": _digest(row["encrypted_payload"]),
                "source_updated_at": _utc(row["updated_at"]),
            })
    manifest = {
        "version": 1, "source": _SOURCE, "scope_sha256": scope,
        "created_at": _utc(datetime.now(timezone.utc)), "candidates": candidates,
    }
    manifest["manifest_sha256"] = _digest(manifest)
    return {"manifest": manifest, "skipped": dict(skipped), "source_count": len(rows)}

def _apply_one(conn, config: Config, candidate: dict, cipher: Fernet) -> str:
    account_id = candidate["account_id"]
    account = conn.execute(
        sql.SQL("SELECT email FROM {} WHERE id=%s FOR UPDATE").format(
            sql.Identifier(config.schema, "registered_accounts")), (account_id,),
    ).fetchone()
    email = str((account or {}).get("email") or "").strip().lower()
    if not email or _digest(email) != candidate["email_sha256"]:
        return "account_changed"
    exists = conn.execute(
        sql.SQL("SELECT account_id FROM {} WHERE account_id=%s").format(
            sql.Identifier(config.schema, "account_device_profiles")), (account_id,),
    ).fetchone()
    if exists:
        return "existing_device"
    source = conn.execute(
        sql.SQL("SELECT account_id,normalized_email,encrypted_payload,updated_at FROM {} "
                "WHERE account_id=%s FOR UPDATE").format(
                    sql.Identifier(config.schema, _SOURCE)), (account_id,),
    ).fetchone()
    if not source or _utc(source["updated_at"]) != candidate["source_updated_at"] or (
        _digest(source["encrypted_payload"]) != candidate["source_cipher_sha256"]
    ):
        return "source_changed"
    payload, reason = _device_payload(source, email, cipher)
    if reason:
        return reason
    encrypted = cipher.encrypt(json.dumps({
        "version": 1, "account_id": account_id, "email": email,
        "updated_at": candidate["source_updated_at"], "payload": payload,
    }, ensure_ascii=False, allow_nan=False).encode("utf-8")).decode("ascii")
    inserted = conn.execute(sql.SQL("""
        INSERT INTO {} (account_id,normalized_email,encrypted_payload,source,last_used_at)
        VALUES (%s,%s,%s,%s,%s) ON CONFLICT (account_id) DO NOTHING RETURNING account_id
    """).format(sql.Identifier(config.schema, "account_device_profiles")), (
        account_id, email, encrypted, "session_backfill",
        datetime.fromisoformat(candidate["source_updated_at"]),
    )).fetchone()
    return "inserted" if inserted else "existing_device"


def validate_manifest_scope(config, manifest):
    with _connect(config, read_only=True) as conn:
        _require_tables(conn, config)
        if _scope(conn, config) != manifest.get("scope_sha256"):
            raise BackfillError("manifest_scope_mismatch")


def apply_candidates(config, manifest, cipher):
    items = []
    with _connect(config, read_only=False) as conn:
        _require_tables(conn, config)
        if _scope(conn, config) != manifest.get("scope_sha256"):
            raise BackfillError("manifest_scope_mismatch")
        for candidate in manifest["candidates"]:
            outcome = _apply_one(conn, config, candidate, cipher)
            items.append({"account_id": candidate["account_id"], "outcome": outcome})
    return items


def scan_manifest(config: Config):
    return _scan(config)
