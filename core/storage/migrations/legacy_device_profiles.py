"""旧账号字段到设备画像的固定清单数据库事务。"""
from __future__ import annotations

import json
from collections import Counter
from datetime import datetime, timezone

from psycopg import sql

from . import device_support as shared
from .legacy_device_payload import _POLICY, _SOURCE, _candidate, _extract, _object

Config = shared.Config
BackfillError = shared.BackfillError


def _require_tables(conn, config: Config) -> None:
    for name in ("registered_accounts", "account_device_profiles"):
        identifier = sql.Identifier(config.schema, name).as_string(conn)
        if not conn.execute("SELECT to_regclass(%s) relation", (identifier,)).fetchone()["relation"]:
            raise BackfillError("required_table_missing")

def _scan(config: Config) -> dict:
    shared._cipher(config)
    candidates, skipped, sources = [], Counter(), Counter()
    observed_at = shared._utc(datetime.now(timezone.utc))
    with shared._connect(config, read_only=True) as conn:
        _require_tables(conn, config)
        scope = shared._scope(conn, config)
        rows = conn.execute(sql.SQL("""
            SELECT a.id,a.email,a.updated_at,a.data,d.account_id device_account_id
            FROM {} a LEFT JOIN {} d ON d.account_id=a.id ORDER BY a.id
        """).format(
            sql.Identifier(config.schema, "registered_accounts"),
            sql.Identifier(config.schema, "account_device_profiles"),
        )).fetchall()
        for row in rows:
            if row["device_account_id"] is not None:
                skipped["existing_device"] += 1
                continue
            candidate, reason = _candidate(row, observed_at)
            if reason:
                skipped[reason] += 1
            else:
                candidates.append(candidate)
                sources[candidate["source_kind"]] += 1
    manifest = {
        "version": 1, "source": _SOURCE, "scope_sha256": scope, "policy_sha256": _POLICY,
        "created_at": observed_at, "candidates": candidates,
    }
    manifest["manifest_sha256"] = shared._digest(manifest)
    return {"manifest": manifest, "source_count": len(rows), "skipped": dict(skipped),
            "candidate_sources": dict(sources)}

def _apply_one(conn, config: Config, candidate: dict, cipher, observed_at: str) -> str:
    row = conn.execute(sql.SQL(
        "SELECT id,email,updated_at,data FROM {} WHERE id=%s FOR UPDATE"
    ).format(sql.Identifier(config.schema, "registered_accounts")), (candidate["account_id"],)).fetchone()
    email = str((row or {}).get("email") or "").strip().lower()
    if not row or shared._digest(email) != candidate["email_sha256"]:
        return "account_changed"
    exists = conn.execute(sql.SQL("SELECT account_id FROM {} WHERE account_id=%s").format(
        sql.Identifier(config.schema, "account_device_profiles")), (candidate["account_id"],)).fetchone()
    if exists:
        return "existing_device"
    fresh, reason = _candidate(row, observed_at)
    if reason or fresh != candidate:
        return "source_changed"
    payload, kind, reason = _extract(_object(row["data"]))
    if reason:
        return "source_changed"
    encrypted = cipher.encrypt(json.dumps({
        "version": 1, "account_id": row["id"], "email": email,
        "updated_at": candidate["source_last_used_at"], "payload": payload,
        "provenance": {"source_kind": kind, "time_basis": candidate["time_basis"],
                       "source_row_updated_raw": candidate["row_updated_at"], "observed_at": observed_at},
    }, ensure_ascii=False, allow_nan=False).encode("utf-8")).decode("ascii")
    inserted = conn.execute(sql.SQL("""
        INSERT INTO {} (account_id,normalized_email,encrypted_payload,source,last_used_at)
        VALUES (%s,%s,%s,%s,%s) ON CONFLICT (account_id) DO NOTHING RETURNING account_id
    """).format(sql.Identifier(config.schema, "account_device_profiles")), (
        row["id"], email, encrypted, kind, datetime.fromisoformat(candidate["source_last_used_at"]),
    )).fetchone()
    return "inserted" if inserted else "existing_device"


def validate_manifest_scope(config, manifest):
    with shared._connect(config, read_only=True) as conn:
        _require_tables(conn, config)
        if shared._scope(conn, config) != manifest.get("scope_sha256"):
            raise BackfillError("manifest_scope_mismatch")


def apply_candidates(config, manifest, cipher):
    items = []
    with shared._connect(config, read_only=False) as conn:
        _require_tables(conn, config)
        if shared._scope(conn, config) != manifest.get("scope_sha256"):
            raise BackfillError("manifest_scope_mismatch")
        for candidate in manifest["candidates"]:
            outcome = _apply_one(conn, config, candidate, cipher, manifest["created_at"])
            items.append({"account_id": candidate["account_id"], "outcome": outcome})
    return items


def scan_manifest(config: Config):
    return _scan(config)
