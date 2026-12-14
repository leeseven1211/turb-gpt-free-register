"""历史设备证据的分页读取、逐账号事务与覆盖盘点。"""
from __future__ import annotations

import json
from collections import Counter, defaultdict
from datetime import datetime, timezone

from psycopg import sql

from core.storage.accounts import device_snapshots as snapshots

from . import device_support as shared
from .snapshot_payload import _MISSING_FIELDS, _SOURCE, _decode_snapshot, _decode_source, _missing, _safe_item

Config = shared.Config
BackfillError = shared.BackfillError


def _table(config, name):
    return sql.Identifier(config.schema, name)

def _exists(conn, config, name):
    return bool(conn.execute("SELECT to_regclass(%s) relation", (
        _table(config, name).as_string(conn),
    )).fetchone()["relation"])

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

def scan(config: Config, *, apply=False, batch_size=200, new_receipt, update_receipt) -> dict:
    """Read all accounts in bounded pages; commit each imported account separately."""
    if type(batch_size) is not int or not 1 <= batch_size <= 2000:
        raise BackfillError("batch_size_invalid")
    cipher = shared._cipher(config)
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
        new_receipt(result)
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
                update_receipt(result)
            result["coverage"] = _coverage(conn, config, cipher, batch_size)
            result.update(completed=True, as_of=datetime.now(timezone.utc).isoformat())
            update_receipt(result)
        except Exception:
            result["error_code"] = "evidence_scan_failed"
            update_receipt(result)
            raise BackfillError("evidence_scan_failed") from None
    return result
