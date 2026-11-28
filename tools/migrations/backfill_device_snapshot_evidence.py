#!/usr/bin/env python3
"""Import provable legacy device fields as partial operation evidence.

Default dry-run is read-only. This tool never constructs registration evidence,
changes a latest profile, fills historical versions from current code, or sets
the process production authorization environment variable.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from cryptography.fernet import InvalidToken
from dotenv import dotenv_values
from psycopg import sql

from core.storage.accounts import device_snapshots as snapshots
from tools.migrations import backfill_account_device_profiles as shared

Config = shared.Config
BackfillError = shared.BackfillError
_SOURCE = "legacy_account_device_profiles"
# Exact origins written by the actual protocol/Rust session cache paths.
# Legacy field backfills and ambiguous generic origins remain unknown.
# "protocol" identifies the Python operation engine, not protocol_oss_2
# registration provenance or a recoverable historical generator/build.
_SOURCE_DRIVERS = {"refresh_at_rust": "rust", "refresh_at": "protocol", "password_setup": "protocol"}
_MISSING_FIELDS = (
    "registration_driver", "profile_driver", "kernel_build", "generator_version",
    "device_id", "emulation", "raw_payload", "captured_at", "http_observation", "vm_observation",
)


def _table(config, name):
    return sql.Identifier(config.schema, name)


def _exists(conn, config, name):
    return bool(conn.execute("SELECT to_regclass(%s) relation", (
        _table(config, name).as_string(conn),
    )).fetchone()["relation"])


def _missing(snapshot):
    return [name for name in _MISSING_FIELDS
            if snapshot.get(name) in (None, "", {}, [], "unknown")]


def _decode_source(row, cipher):
    email = str(row["email"] or "").strip().lower()
    if not email or row["normalized_email"] != email:
        return None, "account_binding_changed"
    try:
        value = json.loads(cipher.decrypt(row["encrypted_payload"].encode("ascii")).decode("utf-8"))
    except (InvalidToken, ValueError, UnicodeError, AttributeError):
        return None, "source_decryption_failed"
    if (not isinstance(value, dict) or type(value.get("version")) is not int
            or value["version"] != 1 or value.get("account_id") != row["id"]
            or value.get("email") != email or not isinstance(value.get("payload"), dict)):
        return None, "source_envelope_binding_invalid"
    payload = value["payload"]
    raw = payload.get("browser_profile")
    if not isinstance(raw, dict) or not raw:
        return None, "source_raw_payload_missing"
    updated = row["source_updated_at"]
    source_updated_at = updated.isoformat() if isinstance(updated, datetime) else None
    source_origin = row["source_origin"] if isinstance(row["source_origin"], str) else ""
    snapshot = {
        "capture_kind": "operation", "operation": "legacy_import",
        "registration_driver": row["registration_driver"] or None,
        "profile_driver": _SOURCE_DRIVERS.get(source_origin, "unknown"),
        "profile_source": _SOURCE, "kernel_build": None, "generator_version": None,
        "device_id": payload.get("device_id"), "emulation": payload.get("impersonate"),
        "raw_payload": raw, "captured_fields": sorted(raw),
        "http_observation": None, "vm_observation": None, "captured_at": None,
        "observation_status": "partial",
        "provenance": {
            "source_table": "account_device_profiles", "source_origin": source_origin,
            "source_updated_at": source_updated_at,
            "time_basis": "source_row_updated_not_capture",
            "field_sources": {
                "raw_payload": "account_device_profiles.payload.browser_profile",
                "device_id": "account_device_profiles.payload.device_id",
                "emulation": "account_device_profiles.payload.impersonate",
                "registration_driver": "registered_accounts.account_registration_driver",
                "profile_driver": "account_device_profiles.source_exact_origin",
            },
        },
    }
    try:
        return snapshots._snapshot(snapshot), None
    except snapshots.DeviceSnapshotError:
        return None, "source_device_fields_invalid"


def _source_query(config, *, legacy_exists):
    columns = sql.SQL("""
        a.id,a.email,a.account_registration_driver registration_driver,
        d.account_id device_account_id,d.normalized_email,d.encrypted_payload,
        d.source source_origin,d.updated_at source_updated_at
    """) if legacy_exists else sql.SQL("""
        a.id,a.email,a.account_registration_driver registration_driver,
        NULL::bigint device_account_id,NULL::text normalized_email,
        NULL::text encrypted_payload,NULL::text source_origin,
        NULL::timestamptz source_updated_at
    """)
    join = sql.SQL(" LEFT JOIN {} d ON d.account_id=a.id").format(
        _table(config, "account_device_profiles")) if legacy_exists else sql.SQL("")
    return sql.SQL("SELECT {} FROM {} a{}").format(
        columns, _table(config, "registered_accounts"), join)


def _page(conn, config, after, maximum, batch_size, *, legacy_exists):
    return conn.execute(
        _source_query(config, legacy_exists=legacy_exists)
        + sql.SQL(" WHERE a.id>%s AND a.id<=%s ORDER BY a.id LIMIT %s"),
        (after, maximum, batch_size),
    ).fetchall()


def _safe_item(row, snapshot, status):
    return {
        "account_id": int(row["id"]), "source": _SOURCE,
        "registration_driver": snapshot["registration_driver"] if snapshot else row["registration_driver"],
        "profile_driver": snapshot["profile_driver"] if snapshot else "unknown",
        "missing_fields": _missing(snapshot or {}), "status": status,
        "digest": snapshots._digest(snapshot) if snapshot else None,
    }


def _existing(conn, config, account_id, email, digest):
    return conn.execute(sql.SQL("""
        SELECT id,snapshot_digest,encrypted_payload FROM {}
        WHERE account_id=%s AND normalized_email=%s AND capture_kind='operation' AND snapshot_digest=%s
    """).format(_table(config, "account_device_snapshots")), (account_id, email, digest)).fetchone()


def _apply_one(conn, config, account_id, cipher, *, legacy_exists):
    account = conn.execute(sql.SQL("SELECT id FROM {} WHERE id=%s FOR UPDATE").format(
        _table(config, "registered_accounts")), (account_id,)).fetchone()
    if not account:
        return {"account_id": account_id, "source": _SOURCE, "registration_driver": None,
                "profile_driver": "unknown", "missing_fields": list(_MISSING_FIELDS),
                "status": "account_missing", "digest": None}
    if legacy_exists:
        conn.execute(sql.SQL("SELECT account_id FROM {} WHERE account_id=%s FOR UPDATE").format(
            _table(config, "account_device_profiles")), (account_id,)).fetchone()
    row = conn.execute(
        _source_query(config, legacy_exists=legacy_exists) + sql.SQL(" WHERE a.id=%s"), (account_id,),
    ).fetchone()
    if row["device_account_id"] is None:
        return _safe_item(row, None, "no_legacy_device_profile")
    snapshot, reason = _decode_source(row, cipher)
    if reason:
        return _safe_item(row, None, reason)
    email, digest = str(row["email"] or "").strip().lower(), snapshots._digest(snapshot)
    exists = _existing(conn, config, account_id, email, digest)
    if exists:
        # Never repair/overwrite an unreadable immutable evidence row in place.
        try:
            value = json.loads(cipher.decrypt(exists["encrypted_payload"].encode("ascii")).decode("utf-8"))
            valid = (value.get("account_id") == account_id and value.get("email") == email
                     and value.get("digest") == digest and snapshots._digest(value["snapshot"]) == digest)
        except Exception:
            valid = False
        return _safe_item(row, snapshot, "existing" if valid else "existing_evidence_unreadable")
    encrypted = cipher.encrypt(snapshots._canonical({
        "version": 1, "account_id": account_id, "email": email,
        "digest": digest, "snapshot": snapshot,
    }).encode("utf-8")).decode("ascii")
    inserted = conn.execute(sql.SQL("""
        INSERT INTO {} (account_id,normalized_email,capture_kind,registration_driver,profile_driver,
                        snapshot_digest,encrypted_payload,captured_at)
        VALUES (%s,%s,'operation',%s,%s,%s,%s,NULL)
        ON CONFLICT (account_id,normalized_email,capture_kind,snapshot_digest) DO NOTHING RETURNING id
    """).format(_table(config, "account_device_snapshots")), (
        account_id, email, snapshot["registration_driver"], snapshot["profile_driver"], digest, encrypted,
    )).fetchone()
    return _safe_item(row, snapshot, "inserted" if inserted else "existing")


def _decode_snapshot(row, account, cipher):
    email = str(account["email"] or "").strip().lower()
    if row["normalized_email"] != email:
        return None
    try:
        value = json.loads(cipher.decrypt(row["encrypted_payload"].encode("ascii")).decode("utf-8"))
        snapshot = value["snapshot"]
        if (value.get("version") != 1 or value.get("account_id") != account["id"]
                or value.get("email") != email or value.get("digest") != row["snapshot_digest"]
                or snapshots._digest(snapshot) != row["snapshot_digest"]
                or snapshot.get("capture_kind") != row["capture_kind"]
                or snapshot.get("profile_driver") != row["profile_driver"]
                or snapshot.get("registration_driver") != row["registration_driver"]):
            return None
        return snapshot
    except Exception:
        return None


def _coverage(conn, config, cipher, batch_size):
    coverage = {
        "accounts": 0, "with_registration": 0, "without_registration": 0,
        "with_operation": 0, "without_operation": 0, "raw_usable_accounts": 0,
        "raw_usable_profile_drivers": Counter(), "registration_drivers": Counter(),
        "missing_fields": Counter(), "unreadable_snapshot_rows": 0,
    }
    with conn.transaction():
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        exists = _exists(conn, config, "account_device_snapshots")
        after = 0
        while True:
            accounts = conn.execute(sql.SQL("""
                SELECT id,email,account_registration_driver registration_driver
                FROM {} WHERE id>%s ORDER BY id LIMIT %s
            """).format(_table(config, "registered_accounts")), (after, batch_size)).fetchall()
            if not accounts:
                break
            by_account = defaultdict(list)
            if exists:
                for row in conn.execute(sql.SQL("SELECT * FROM {} WHERE account_id=ANY(%s)").format(
                        _table(config, "account_device_snapshots")), ([a["id"] for a in accounts],)).fetchall():
                    by_account[row["account_id"]].append(row)
            for account in accounts:
                coverage["accounts"] += 1
                coverage["registration_drivers"][account["registration_driver"] or "unknown"] += 1
                evidence = []
                for row in by_account[account["id"]]:
                    snapshot = _decode_snapshot(row, account, cipher)
                    if snapshot is None:
                        coverage["unreadable_snapshot_rows"] += 1
                    else:
                        evidence.append(snapshot)
                kinds = {snapshot["capture_kind"] for snapshot in evidence}
                for kind in ("registration", "operation"):
                    coverage[("with_" if kind in kinds else "without_") + kind] += 1
                raw = [snapshot for snapshot in evidence if isinstance(snapshot.get("raw_payload"), dict)
                       and snapshot["raw_payload"]]
                coverage["raw_usable_accounts"] += bool(raw)
                for driver in {snapshot.get("profile_driver") or "unknown" for snapshot in raw}:
                    coverage["raw_usable_profile_drivers"][driver] += 1
                for field in _MISSING_FIELDS:
                    if not any(field not in _missing(snapshot) for snapshot in evidence):
                        coverage["missing_fields"][field] += 1
            after = accounts[-1]["id"]
    for name in ("raw_usable_profile_drivers", "registration_drivers", "missing_fields"):
        coverage[name] = dict(sorted(coverage[name].items()))
    return coverage


def run(config: Config, receipt_path: Path, *, apply=False, batch_size=200) -> dict:
    """Read all accounts in bounded pages; commit each imported account separately."""
    if type(batch_size) is not int or not 1 <= batch_size <= 2000:
        raise BackfillError("batch_size_invalid")
    cipher = shared._cipher(config)
    receipt_path = Path(receipt_path)
    result = {"version": 1, "mode": "apply" if apply else "dry_run", "completed": False,
              "source": _SOURCE, "results": {}, "items": [], "coverage": {}}
    counts = Counter()
    with shared._connect(config, read_only=not apply) as conn:
        conn.autocommit = True
        if not _exists(conn, config, "registered_accounts"):
            raise BackfillError("required_accounts_table_missing")
        legacy_exists = _exists(conn, config, "account_device_profiles")
        maximum = conn.execute(sql.SQL("SELECT COALESCE(MAX(id),0) maximum FROM {}").format(
            _table(config, "registered_accounts"))).fetchone()["maximum"]
        shared._private_new(receipt_path, result)
        try:
            if apply:
                with conn.transaction():
                    snapshots._create_table(conn, schema=config.schema)
            after = 0
            while True:
                rows = _page(conn, config, after, maximum, batch_size, legacy_exists=legacy_exists)
                if not rows:
                    break
                for row in rows:
                    if apply:
                        try:
                            with conn.transaction():
                                item = _apply_one(conn, config, row["id"], cipher,
                                                  legacy_exists=legacy_exists)
                        except Exception:
                            item = _safe_item(row, None, "database_account_failed")
                    elif row["device_account_id"] is None:
                        item = _safe_item(row, None, "no_legacy_device_profile")
                    else:
                        snapshot, reason = _decode_source(row, cipher)
                        item = _safe_item(row, snapshot, reason or "candidate")
                    counts[item["status"]] += 1
                    result["items"].append(item)
                after = rows[-1]["id"]
                result["results"] = dict(counts)
                shared._receipt_replace(receipt_path, result)
            result["coverage"] = _coverage(conn, config, cipher, batch_size)
            result.update(completed=True, as_of=datetime.now(timezone.utc).isoformat())
            shared._receipt_replace(receipt_path, result)
        except Exception:
            result["error_code"] = "evidence_scan_failed"
            shared._receipt_replace(receipt_path, result)
            raise BackfillError("evidence_scan_failed") from None
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path, help="已授权实例配置目录")
    parser.add_argument("--source-instance", required=True, help="实例名称；本地与 Oracle 分开")
    parser.add_argument("--receipt", required=True, type=Path, help="安全覆盖报告的新文件路径")
    parser.add_argument("--batch-size", type=int, default=200)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--apply", action="store_true")
    modes.add_argument("--dry-run", action="store_true", help="默认：严格只读")
    args = parser.parse_args()
    try:
        values = dotenv_values(args.source_root / ".env", interpolate=False)
        config = Config(
            str(values.get("DATABASE_URL") or ""), str(values.get("TURB_DB_SCHEMA") or "public"),
            str(values.get("TURB_CONFIG_ENCRYPTION_KEY") or ""), args.source_instance,
            str(values.get("TURB_ALLOW_PRODUCTION_DB") or "") == "1",
        )
        if not config.database_url:
            raise BackfillError("database_configuration_missing")
        result = run(config, args.receipt, apply=args.apply, batch_size=args.batch_size)
    except Exception as exc:
        print(json.dumps({"ok": False, "error_code": (
            str(exc) if isinstance(exc, BackfillError) else "evidence_backfill_failed")}))
        return 1
    print(json.dumps({key: value for key, value in result.items() if key != "items"}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
