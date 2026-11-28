# -*- coding: utf-8 -*-
"""Immutable, encrypted device observations bound to an account and its email.

Registration evidence is independent of the mutable latest-profile store.
Only explicitly captured device fields belong here; login credentials remain
in the private session repository.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import threading
from contextlib import nullcontext
from datetime import datetime

from psycopg.rows import dict_row

from core.storage import postgres as postgres_store, records as record_store
from core.storage.runtime_config import decrypt_private_text, encrypt_private_text

_TABLE = "account_device_snapshots"
_READY_KEY = None
_LOCK = threading.RLock()
_FIELDS = (
    "capture_kind", "operation", "registration_driver", "profile_driver",
    "profile_source", "kernel_build", "generator_version", "device_id",
    "emulation", "raw_payload", "captured_fields", "http_observation",
    "vm_observation", "captured_at", "observation_status",
)
_CREDENTIAL_KEYS = frozenset({
    "authorization", "proxy_authorization", "cookie", "cookies", "set_cookie",
    "token", "tokens", "access_token", "refresh_token", "id_token",
    "session", "sessions", "session_token", "session_cookie", "session_id",
    "otp", "otp_code", "verification_code", "password", "passwords",
    "current_password", "new_password", "client_secret", "api_key",
    "code_verifier", "code_challenge", "csrf_token", "auth_code",
})
_DEVICE_HEADERS = frozenset({
    "user-agent", "accept-language", "sec-ch-ua", "sec-ch-ua-mobile",
    "sec-ch-ua-platform", "sec-ch-ua-platform-version", "sec-ch-ua-arch",
    "sec-ch-ua-bitness", "sec-ch-ua-model", "sec-ch-ua-full-version",
    "sec-ch-ua-full-version-list", "sec-ch-ua-wow64", "sec-ch-ua-form-factors",
})
_HTTP_CONTAINERS = frozenset({"headers", "request_headers", "sent_headers", "observed_headers"})
_HTTP_SCOPES = frozenset({
    "scope", "site", "origin", "request_kind", "request_category", "status",
    "observation_scope", "observation_status", "observed_at", "captured_at",
    "host", "method", "emulation", "native_defaults_not_observed",
    "wire_verified",
})


class DeviceSnapshotError(ValueError):
    """A sanitized snapshot contract error; never includes supplied values."""


class DeviceSnapshotConflict(DeviceSnapshotError):
    """A different registration snapshot already exists for this identity."""


def _credential_key(key: str) -> bool:
    normalized = key.lower().replace("-", "_")
    return (normalized in _CREDENTIAL_KEYS or normalized.startswith("react_")
            or normalized.startswith("__react"))


def _device_tree(value):
    """Copy JSON without coercion, removing only explicitly named credentials."""
    if isinstance(value, dict):
        if any(not isinstance(key, str) for key in value):
            raise DeviceSnapshotError("device_snapshot_invalid_json_key")
        return {key: _device_tree(item) for key, item in value.items()
                if not _credential_key(key)}
    if isinstance(value, list):
        return [_device_tree(item) for item in value]
    if value is None or isinstance(value, (str, bool, int)):
        return value
    if isinstance(value, float) and math.isfinite(value):
        return value
    raise DeviceSnapshotError("device_snapshot_invalid_json_value")


def _http_scope(value):
    if isinstance(value, dict):
        return {key: _http_scope(item) for key, item in value.items()
                if key in _HTTP_SCOPES}
    if isinstance(value, list):
        return [_http_scope(item) for item in value]
    return _device_tree(value)


def _http_observation(value):
    """Keep scope and actual device-header states, never arbitrary HTTP data."""
    if value is None:
        return None
    if isinstance(value, list):
        return [_http_observation(item) for item in value]
    if not isinstance(value, dict):
        raise DeviceSnapshotError("device_snapshot_invalid_http_observation")
    result = {}
    for key, item in value.items():
        if key.lower() in _DEVICE_HEADERS:
            result[key] = _device_tree(item)
        elif key in _HTTP_CONTAINERS and isinstance(item, dict):
            result[key] = {
                header: _device_tree(state) for header, state in item.items()
                if header.lower() in _DEVICE_HEADERS
            }
        elif key in {"requests", "observations"}:
            result[key] = _http_observation(item)
        elif key == "diagnostics" and isinstance(item, list):
            result[key] = [{
                name: text for name, text in entry.items()
                if name in {"code", "error_type", "type"} and isinstance(text, str)
                and re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", text)
            } for entry in item if isinstance(entry, dict)]
        elif key in {"host", "method", "emulation"}:
            if isinstance(item, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{0,255}", item):
                result[key] = item
        elif key in _HTTP_SCOPES:
            result[key] = _http_scope(item)
    return result


def _canonical(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def _digest(value: dict) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _capture_time(value):
    if value is None or value == "":
        return None
    if not isinstance(value, str):
        raise DeviceSnapshotError("device_snapshot_invalid_captured_at")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError()
        return parsed
    except ValueError:
        raise DeviceSnapshotError("device_snapshot_invalid_captured_at") from None


def _snapshot(source: dict) -> dict:
    if not isinstance(source, dict):
        raise DeviceSnapshotError("device_snapshot_invalid_envelope")
    payload = {key: _device_tree(source.get(key)) for key in _FIELDS}
    if payload["capture_kind"] not in {"registration", "operation"}:
        raise DeviceSnapshotError("device_snapshot_invalid_capture_kind")
    for field in ("operation", "profile_driver", "profile_source", "observation_status"):
        if not isinstance(payload[field], str) or not payload[field].strip():
            raise DeviceSnapshotError("device_snapshot_missing_" + field)
    if not isinstance(payload["raw_payload"], dict) or not payload["raw_payload"]:
        raise DeviceSnapshotError("device_snapshot_missing_raw_payload")
    fields = payload["captured_fields"]
    if not isinstance(fields, list) or not fields or any(not isinstance(item, str) for item in fields):
        raise DeviceSnapshotError("device_snapshot_missing_captured_fields")
    payload["captured_fields"] = [
        field for field in fields if not _credential_key(field.rsplit(".", 1)[-1])
    ]
    if not payload["captured_fields"]:
        raise DeviceSnapshotError("device_snapshot_missing_captured_fields")
    for field in ("registration_driver", "device_id", "emulation"):
        if payload[field] is not None and not isinstance(payload[field], str):
            raise DeviceSnapshotError("device_snapshot_invalid_" + field)
    if payload["vm_observation"] is not None and not isinstance(payload["vm_observation"], dict):
        raise DeviceSnapshotError("device_snapshot_invalid_vm_observation")
    payload["http_observation"] = _http_observation(payload["http_observation"])
    if "provenance" in source:
        if not isinstance(source["provenance"], dict):
            raise DeviceSnapshotError("device_snapshot_invalid_provenance")
        payload["provenance"] = _device_tree(source["provenance"])
    _capture_time(payload["captured_at"])
    return payload


def _create_table(conn, *, schema=None) -> None:
    schema = schema or postgres_store.schema_name()
    qualified = lambda table: f"{postgres_store.quote_identifier(schema)}.{postgres_store.quote_identifier(table)}"
    record_store.advisory_xact_lock(conn, f"account-device-snapshots:{schema}")
    with conn.cursor() as cur:
        cur.execute(f"""
            CREATE TABLE IF NOT EXISTS {qualified(_TABLE)} (
                id BIGSERIAL PRIMARY KEY,
                account_id BIGINT NOT NULL REFERENCES
                    {qualified('registered_accounts')}(id) ON DELETE CASCADE,
                normalized_email TEXT NOT NULL,
                capture_kind TEXT NOT NULL CHECK (capture_kind IN ('registration', 'operation')),
                registration_driver TEXT,
                profile_driver TEXT NOT NULL,
                snapshot_digest TEXT NOT NULL,
                encrypted_payload TEXT NOT NULL,
                captured_at TIMESTAMPTZ,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                UNIQUE (account_id, normalized_email, capture_kind, snapshot_digest)
            )
        """)
        cur.execute(f"""
            CREATE UNIQUE INDEX IF NOT EXISTS account_device_snapshots_registration_idx
            ON {qualified(_TABLE)} (account_id, normalized_email)
            WHERE capture_kind='registration'
        """)
        cur.execute(f"""
            CREATE INDEX IF NOT EXISTS account_device_snapshots_operation_idx
            ON {qualified(_TABLE)} (account_id, normalized_email, id DESC)
            WHERE capture_kind='operation'
        """)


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


def _metadata(row: dict, snapshot: dict) -> dict:
    metadata = {
        key: snapshot[key] for key in (
            "capture_kind", "operation", "registration_driver", "profile_driver",
            "profile_source", "kernel_build", "generator_version", "emulation",
            "captured_at", "observation_status", "captured_fields",
        )
    }
    metadata.update(
        id=int(row["id"]), digest=row["snapshot_digest"],
        missing_fields=[key for key in _FIELDS if snapshot[key] in (None, "", {}, [])],
        device_id_sha256=(hashlib.sha256(snapshot["device_id"].encode("utf-8")).hexdigest()
                          if snapshot["device_id"] is not None else None),
    )
    return metadata


def _decode(row: dict, account_id: int, email: str) -> dict | None:
    try:
        wrapper = json.loads(decrypt_private_text(row["encrypted_payload"]))
        snapshot = wrapper["snapshot"]
        if (wrapper.get("version") != 1 or wrapper.get("account_id") != account_id
                or wrapper.get("email") != email or not isinstance(snapshot, dict)
                or wrapper.get("digest") != row["snapshot_digest"]
                or _digest(snapshot) != row["snapshot_digest"]
                or snapshot.get("capture_kind") != row["capture_kind"]
                or snapshot.get("registration_driver") != row["registration_driver"]
                or snapshot.get("profile_driver") != row["profile_driver"]):
            return None
        return snapshot
    except Exception:
        # Corruption or a wrong key cannot reveal ciphertext or private values.
        return None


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
