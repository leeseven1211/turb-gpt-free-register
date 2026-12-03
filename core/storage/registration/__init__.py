# -*- coding: utf-8 -*-
"""RegistrationAttempt/RegistrationRun durable facts.

This module deliberately lives below the browser/registration drivers.  It records
the registration intent, every execution, and the one-way checkpoints needed to
resume safely after a process or network failure.  The legacy registration_jobs
table remains the execution compatibility table and is linked by ``attempt_id``.
"""
from __future__ import annotations

import json
import hashlib
import logging
import math
import uuid
from contextlib import nullcontext
from datetime import datetime, timezone
from ipaddress import ip_address
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlsplit

from core.storage import postgres as postgres_store, records as record_store
from core.storage.task_query_context import readonly_task_query


CHECKPOINTS = (
    "created",
    "email_claimed",
    "auth_started",
    "password_request_started",
    "password_confirmed",
    "otp_started",
    "otp_confirmed",
    "account_request_started",
    "account_confirmed",
    "token_obtained",
    "core_persisted",
    "postprocessing",
    "completed",
    "manual_reconcile",
    "failed",
)
CHECKPOINT_RANK = {value: index for index, value in enumerate(CHECKPOINTS)}
# Values emitted by the pre-B operation projection.  These are data migrations,
# not aliases accepted by runtime state transitions: after init() every Attempt
# has a value from CHECKPOINTS and the original value is retained in data.
LEGACY_CHECKPOINT_MAP = {
    "registered": "core_persisted",
    "email_verification_pending": "account_request_started",
}
REMOTE_STATES = {"not_started", "request_unknown", "confirmed", "rejected"}
LOCAL_ACCOUNT_STATES = {"none", "token_obtained", "persisted"}
RUN_STATUSES = {
    "queued", "running", "success", "partial_success", "failed", "stopped",
    "cancelled", "interrupted", "request_unknown", "manual_reconcile",
}
TERMINAL_RUN_STATUSES = RUN_STATUSES - {"queued", "running"}
ACTIVE_RUN_STATUSES = ("queued", "running")

_READY_KEY = ""
_LAST_LEGACY_CHECKPOINT_MIGRATED = 0
_SCHEMA_VERSION = 2
_SCHEMA_MIGRATIONS = "registration_schema_migrations"
_SENSITIVE_PARTS = ("password", "otp", "secret", "authorization", "cookie", "token")


def _table(name: str) -> str:
    return postgres_store.qualified(name)


def _connect():
    from psycopg.rows import dict_row

    return postgres_store.connect(row_factory=dict_row)


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _json_value(value: Any, depth: int = 0) -> Any:
    """Keep event details useful without persisting credentials or OTP material."""
    if depth > 5:
        return "[truncated]"
    if isinstance(value, dict):
        result: dict[str, Any] = {}
        for raw_key, raw_value in list(value.items())[:120]:
            key = str(raw_key)[:100]
            if any(part in key.lower() for part in _SENSITIVE_PARTS):
                continue
            result[key] = _json_value(raw_value, depth + 1)
        return result
    if isinstance(value, (list, tuple)):
        return [_json_value(item, depth + 1) for item in list(value)[:120]]
    if isinstance(value, (str, bytes)):
        return str(value)[:2000]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return str(value)[:500]


def _json(value: Any) -> str:
    return json.dumps(_json_value(value), ensure_ascii=False, separators=(",", ":"))


def _decode(value: Any) -> Any:
    if isinstance(value, (dict, list)) or value is None:
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return value


def _row(row: dict | None) -> dict | None:
    if row is None:
        return None
    result = dict(row)
    for key in ("data", "detail", "result_summary"):
        if key in result:
            result[key] = _decode(result[key])
    private_context = _decode(result.get("private_context"))
    if "private_context" in result and isinstance(result.get("data"), dict):
        data = dict(result["data"])
        password = private_context.get("password") if isinstance(private_context, dict) else None
        data["has_password"] = isinstance(password, str) and bool(password.strip())
        result["data"] = data
    # 私有恢复凭据只能通过专用入口读取，不能进入任务列表或详情投影。
    result.pop("private_context", None)
    for key, value in list(result.items()):
        if isinstance(value, datetime):
            result[key] = value.isoformat()
    return result


def reset_ready() -> None:
    global _READY_KEY, _LAST_LEGACY_CHECKPOINT_MIGRATED
    _READY_KEY = ""
    _LAST_LEGACY_CHECKPOINT_MIGRATED = 0


def _migrate_legacy_checkpoints(cur) -> int:
    """Normalize old projection defaults and append one deterministic audit event."""
    attempts = _table("registration_attempts")
    cur.execute(
        f"""
        WITH candidates AS (
            SELECT id, checkpoint AS old_checkpoint,
                   remote_identity_state AS old_remote_identity_state,
                   remote_account_state AS old_remote_account_state,
                   local_account_state AS old_local_account_state,
                   target_status AS old_target_status
            FROM {attempts}
            WHERE checkpoint IS NULL OR checkpoint='' OR checkpoint NOT IN (
                'created','email_claimed','auth_started','password_request_started',
                'password_confirmed','otp_started','otp_confirmed','account_request_started',
                'account_confirmed','token_obtained','core_persisted','postprocessing',
                'completed','manual_reconcile','failed'
            ) OR remote_identity_state IS NULL OR remote_identity_state='' OR remote_identity_state NOT IN (
                'not_started','request_unknown','confirmed','rejected'
            ) OR remote_account_state IS NULL OR remote_account_state='' OR remote_account_state NOT IN (
                'not_started','request_unknown','confirmed','rejected'
            ) OR local_account_state IS NULL OR local_account_state='' OR local_account_state NOT IN (
                'none','token_obtained','persisted'
            )
        )
        UPDATE {attempts} AS current
        SET checkpoint=CASE
                WHEN candidates.old_checkpoint='registered' THEN 'core_persisted'
                WHEN candidates.old_checkpoint='email_verification_pending' THEN 'account_request_started'
                WHEN candidates.old_checkpoint IS NULL OR candidates.old_checkpoint IN ('','unknown') THEN
                    CASE candidates.old_target_status
                        WHEN 'email_verification_pending' THEN 'account_request_started'
                        WHEN 'account_available' THEN 'core_persisted'
                        ELSE 'created'
                    END
                WHEN candidates.old_checkpoint IN (
                    'created','email_claimed','auth_started','password_request_started',
                    'password_confirmed','otp_started','otp_confirmed','account_request_started',
                    'account_confirmed','token_obtained','core_persisted','postprocessing',
                    'completed','manual_reconcile','failed'
                ) THEN candidates.old_checkpoint
                ELSE 'created'
            END,
            remote_identity_state=CASE
                WHEN candidates.old_checkpoint IN ('registered','email_verification_pending') THEN 'confirmed'
                WHEN candidates.old_remote_identity_state IN ('verified','created','created_unverified') THEN 'confirmed'
                WHEN candidates.old_remote_identity_state IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_identity_state
                ELSE CASE WHEN candidates.old_target_status='email_verification_pending' THEN 'confirmed' ELSE 'not_started' END
            END,
            remote_account_state=CASE
                WHEN candidates.old_checkpoint='registered' THEN 'confirmed'
                WHEN candidates.old_checkpoint='email_verification_pending' THEN 'request_unknown'
                WHEN candidates.old_remote_account_state IN ('created','pending_profile') THEN 'confirmed'
                WHEN candidates.old_remote_account_state IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_account_state
                ELSE CASE
                    WHEN candidates.old_target_status='email_verification_pending' THEN 'request_unknown'
                    WHEN candidates.old_target_status='account_available' THEN 'confirmed'
                    ELSE 'not_started'
                END
            END,
            local_account_state=CASE
                WHEN candidates.old_checkpoint='registered' THEN 'persisted'
                WHEN candidates.old_checkpoint='email_verification_pending' THEN 'none'
                WHEN candidates.old_local_account_state IN ('saved','checkpoint_saved') THEN
                    CASE WHEN candidates.old_target_status='account_available' THEN 'persisted' ELSE 'none' END
                WHEN candidates.old_local_account_state IN ('none','token_obtained','persisted') THEN candidates.old_local_account_state
                ELSE CASE WHEN candidates.old_target_status='account_available' THEN 'persisted' ELSE 'none' END
            END,
            data=COALESCE(current.data, '{{}}'::jsonb) || jsonb_strip_nulls(jsonb_build_object(
                'legacy_checkpoint', CASE WHEN candidates.old_checkpoint IS NULL OR candidates.old_checkpoint='' OR candidates.old_checkpoint NOT IN (
                    'created','email_claimed','auth_started','password_request_started','password_confirmed',
                    'otp_started','otp_confirmed','account_request_started','account_confirmed','token_obtained',
                    'core_persisted','postprocessing','completed','manual_reconcile','failed'
                ) THEN candidates.old_checkpoint END,
                'legacy_registration_checkpoint', CASE WHEN candidates.old_checkpoint IS NULL OR candidates.old_checkpoint='' OR candidates.old_checkpoint NOT IN (
                    'created','email_claimed','auth_started','password_request_started','password_confirmed',
                    'otp_started','otp_confirmed','account_request_started','account_confirmed','token_obtained',
                    'core_persisted','postprocessing','completed','manual_reconcile','failed'
                ) THEN candidates.old_checkpoint END,
                'legacy_remote_identity_state', CASE WHEN candidates.old_remote_identity_state NOT IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_identity_state END,
                'legacy_remote_account_state', CASE WHEN candidates.old_remote_account_state NOT IN ('not_started','request_unknown','confirmed','rejected') THEN candidates.old_remote_account_state END,
                'legacy_local_account_state', CASE WHEN candidates.old_local_account_state NOT IN ('none','token_obtained','persisted') THEN candidates.old_local_account_state END,
                'checkpoint_migration', jsonb_build_object(
                    'from', candidates.old_checkpoint,
                    'to', CASE candidates.old_checkpoint
                        WHEN 'registered' THEN 'core_persisted'
                        WHEN 'email_verification_pending' THEN 'account_request_started'
                        WHEN 'unknown' THEN CASE candidates.old_target_status
                            WHEN 'email_verification_pending' THEN 'account_request_started'
                            WHEN 'account_available' THEN 'core_persisted'
                            ELSE 'created'
                        END
                        ELSE CASE
                            WHEN candidates.old_checkpoint IN (
                                'created','email_claimed','auth_started','password_request_started',
                                'password_confirmed','otp_started','otp_confirmed','account_request_started',
                                'account_confirmed','token_obtained','core_persisted','postprocessing',
                                'completed','manual_reconcile','failed'
                            ) THEN candidates.old_checkpoint
                            ELSE 'created'
                        END
                    END,
                    'migrated_at', now()
                )
            )),
            updated_at=now()
        FROM candidates
        WHERE current.id=candidates.id
        RETURNING current.id, candidates.old_checkpoint, current.checkpoint, current.data
        """
    )
    migrated = cur.fetchall()
    for item in migrated:
        migrated_data = _decode(item["data"])
        migrated_data = migrated_data if isinstance(migrated_data, dict) else {}
        old_value = item.get("old_checkpoint")
        if old_value is None:
            old_value = migrated_data.get("legacy_checkpoint", "")
        new_value = str(item["checkpoint"])
        _insert_event(
            cur,
            attempt_id=int(item["id"]),
            run_id=None,
            job_id=None,
            checkpoint=new_value,
            event_type="checkpoint_migrated",
            level="INFO",
            message=f"兼容检查点已映射: {old_value} -> {new_value}",
            detail={"legacy_checkpoint": old_value, "mapped_checkpoint": new_value},
            execution_id=None,
            event_uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, f"turb-registration-checkpoint-migration:{item['id']}:{old_value}")),
        )
    return len(migrated)


def _table_exists(cur, name: str) -> bool:
    cur.execute("SELECT to_regclass(%s) AS relation", (_table(name),))
    return cur.fetchone()["relation"] is not None


def _migration_completed(cur) -> bool:
    if not _table_exists(cur, _SCHEMA_MIGRATIONS):
        return False
    cur.execute(f"SELECT 1 FROM {_table(_SCHEMA_MIGRATIONS)} WHERE version=%s", (_SCHEMA_VERSION,))
    return cur.fetchone() is not None


def _ensure_registration_schema() -> int:
    with _connect() as conn, conn.cursor() as cur:
        cur.execute("SET LOCAL lock_timeout = '2s'")
        if _migration_completed(cur):
            return 0
        record_store.lock_task_schema(conn, postgres_store.schema_name())
        if _migration_completed(cur):
            return 0
        # registration_jobs belongs to the record store. On a fresh installation
        # its DDL must share the same lock timeout and transaction as its foreign keys.
        record_store.ensure_record_schema(conn)
        attempts = _table("registration_attempts")
        jobs = _table(record_store.JOBS.name)
        cur.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {attempts} (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                attempt_uuid TEXT NOT NULL UNIQUE,
                source_root_job_id BIGINT UNIQUE,
                email_snapshot TEXT NOT NULL DEFAULT '',
                account_id BIGINT,
                root_task_id BIGINT,
                checkpoint TEXT NOT NULL DEFAULT 'created',
                remote_identity_state TEXT NOT NULL DEFAULT 'not_started',
                remote_account_state TEXT NOT NULL DEFAULT 'not_started',
                local_account_state TEXT NOT NULL DEFAULT 'none',
                target_status TEXT NOT NULL DEFAULT 'pending',
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                completed_at TIMESTAMPTZ,
                data JSONB NOT NULL DEFAULT '{{}}'::jsonb
            )
            """
        )
        # operation.py already creates this table in current deployments.  These
        # additions make that existing table a compatible Attempt fact record.
        columns = (
            ("root_job_id", "BIGINT"),
            ("email", "TEXT"),
            ("email_source", "TEXT"),
            ("email_lease_id", "TEXT"),
            ("driver", "TEXT"),
            ("resume_policy", "TEXT"),
            ("active_execution_id", "TEXT"),
            ("heartbeat_at", "TIMESTAMPTZ"),
            ("terminal_at", "TIMESTAMPTZ"),
            ("private_context", "JSONB NOT NULL DEFAULT '{}'::jsonb"),
        )
        for name, sql_type in columns:
            cur.execute(f'ALTER TABLE {attempts} ADD COLUMN IF NOT EXISTS "{name}" {sql_type}')
        cur.execute(
            f"""
            UPDATE {attempts}
            SET root_job_id=COALESCE(root_job_id, source_root_job_id),
                email=COALESCE(NULLIF(email, ''), email_snapshot)
            WHERE root_job_id IS NULL OR email IS NULL OR email=''
            """
        )
        for name, sql_type in (
            ("attempt_id", "BIGINT"),
            ("execution_id", "TEXT"),
            ("action_type", "TEXT"),
            ("worker_pid", "INTEGER"),
            ("heartbeat_at", "TIMESTAMPTZ"),
            ("interrupted_at", "TIMESTAMPTZ"),
        ):
            cur.execute(f'ALTER TABLE {jobs} ADD COLUMN IF NOT EXISTS "{name}" {sql_type}')
        cur.execute(
            "SELECT 1 FROM pg_constraint WHERE conrelid=%s::regclass AND conname=%s",
            (f"{postgres_store.schema_name()}.registration_jobs", "registration_jobs_attempt_fk"),
        )
        if cur.fetchone() is None:
            cur.execute(
                f'ALTER TABLE {jobs} ADD CONSTRAINT "registration_jobs_attempt_fk" '
                f"FOREIGN KEY (attempt_id) REFERENCES {attempts}(id) NOT VALID"
            )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "registration_attempts_checkpoint_idx" '
            f"ON {attempts} (checkpoint, updated_at)"
        )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "registration_attempts_remote_account_idx" '
            f"ON {attempts} (remote_account_state, updated_at)"
        )
        cur.execute(
            f'CREATE UNIQUE INDEX IF NOT EXISTS "registration_attempts_root_job_idx" '
            f"ON {attempts} (root_job_id) WHERE root_job_id IS NOT NULL"
        )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "idx_registration_attempts_normalized_email" '
            f"ON {attempts} (LOWER(BTRIM(email))) WHERE email IS NOT NULL AND email <> ''"
        )
        cur.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {_table('registration_runs')} (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                run_uuid TEXT NOT NULL UNIQUE,
                attempt_id BIGINT NOT NULL REFERENCES {attempts}(id),
                job_id BIGINT,
                run_no INTEGER NOT NULL,
                action_type TEXT NOT NULL DEFAULT 'registration',
                status TEXT NOT NULL DEFAULT 'queued',
                execution_id TEXT,
                worker_pid INTEGER,
                heartbeat_at TIMESTAMPTZ,
                started_at TIMESTAMPTZ,
                completed_at TIMESTAMPTZ,
                duration_ms BIGINT,
                error_code TEXT,
                error_message TEXT,
                result_summary JSONB,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                data JSONB NOT NULL DEFAULT '{{}}'::jsonb,
                UNIQUE(attempt_id, run_no)
            )
            """
        )
        cur.execute(
            "SELECT 1 FROM pg_constraint WHERE conrelid=%s::regclass AND conname=%s",
            (f"{postgres_store.schema_name()}.registration_runs", "registration_runs_job_fk"),
        )
        if cur.fetchone() is None:
            cur.execute(
                f'ALTER TABLE {_table("registration_runs")} ADD CONSTRAINT "registration_runs_job_fk" '
                f"FOREIGN KEY (job_id) REFERENCES {jobs}(id) NOT VALID"
            )
        cur.execute(
            f"""
            CREATE UNIQUE INDEX IF NOT EXISTS "registration_runs_job_idx"
            ON {_table('registration_runs')} (job_id) WHERE job_id IS NOT NULL
            """
        )
        cur.execute(
            f"""
            CREATE UNIQUE INDEX IF NOT EXISTS "registration_runs_active_idx"
            ON {_table('registration_runs')} (attempt_id)
            WHERE status IN ('queued', 'running')
            """
        )
        cur.execute(
            f"""
            CREATE TABLE IF NOT EXISTS {_table('registration_events')} (
                id BIGINT GENERATED BY DEFAULT AS IDENTITY PRIMARY KEY,
                event_uuid TEXT NOT NULL UNIQUE,
                attempt_id BIGINT NOT NULL REFERENCES {attempts}(id),
                run_id BIGINT REFERENCES {_table('registration_runs')}(id),
                job_id BIGINT,
                created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                execution_id TEXT,
                checkpoint TEXT NOT NULL,
                event_type TEXT NOT NULL,
                level TEXT NOT NULL DEFAULT 'INFO',
                message TEXT,
                detail JSONB NOT NULL DEFAULT '{{}}'::jsonb
            )
            """
        )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "registration_events_attempt_idx" '
            f"ON {_table('registration_events')} (attempt_id, id)"
        )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "registration_events_core_persisted_attempt_idx" '
            f"ON {_table('registration_events')} (attempt_id) WHERE event_type = 'core_persisted'"
        )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "registration_events_core_persisted_job_idx" '
            f"ON {_table('registration_events')} (job_id) WHERE event_type = 'core_persisted' AND job_id IS NOT NULL"
        )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "registration_events_core_persisted_email_idx" '
            f"ON {_table('registration_events')} (LOWER(BTRIM(detail->>'email'))) "
            f"WHERE event_type = 'core_persisted' AND COALESCE(detail->>'email', '') <> ''"
        )
        cur.execute(
            f'CREATE INDEX IF NOT EXISTS "registration_runs_attempt_idx" '
            f"ON {_table('registration_runs')} (attempt_id, run_no)"
        )
        migrated = _migrate_legacy_checkpoints(cur)
        versions = _table(_SCHEMA_MIGRATIONS)
        cur.execute(f"CREATE TABLE IF NOT EXISTS {versions} (version INTEGER PRIMARY KEY)")
        cur.execute(f"INSERT INTO {versions} (version) VALUES (%s) ON CONFLICT DO NOTHING", (_SCHEMA_VERSION,))
        return migrated


def init() -> None:
    """Install registration facts once per business schema, on startup or the first write."""
    global _READY_KEY, _LAST_LEGACY_CHECKPOINT_MIGRATED
    url = postgres_store.database_url()
    if not url:
        raise RuntimeError("注册事实存储需要配置可用的 DATABASE_URL")
    ready_key = f"{url}::{postgres_store.schema_name()}"
    if _READY_KEY == ready_key:
        return
    _LAST_LEGACY_CHECKPOINT_MIGRATED = _ensure_registration_schema()
    _READY_KEY = ready_key


def _validate_checkpoint(checkpoint: str) -> str:
    value = str(checkpoint or "").strip().lower()
    if value not in CHECKPOINT_RANK:
        raise ValueError(f"未知注册检查点: {checkpoint!r}")
    return value


def _validate_remote(value: str | None, current: str) -> str:
    if value is None:
        return current
    normalized = str(value).strip().lower()
    if normalized not in REMOTE_STATES:
        raise ValueError(f"未知远端状态: {value!r}")
    return normalized


def _attempt_from_cursor(cur, attempt_id: int) -> dict | None:
    cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s", (int(attempt_id),))
    return _row(cur.fetchone())


def get_attempt(attempt_id: int) -> dict | None:
    init()
    with _connect() as conn, conn.cursor() as cur:
        return _attempt_from_cursor(cur, int(attempt_id))


def get_attempts_by_ids(attempt_ids: list[int]) -> dict[int, dict]:
    if not attempt_ids:
        return {}
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=ANY(%s)", (attempt_ids,))
        return {row["id"]: _row(row) for row in cur.fetchall()}


def get_attempt_by_job(job_id: int) -> dict | None:
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT a.* FROM {_table('registration_attempts')} a "
            f"JOIN {_table('registration_jobs')} j ON j.attempt_id=a.id WHERE j.id=%s",
            (int(job_id),),
        )
        return _row(cur.fetchone())


def get_attempts_for_root_jobs(root_job_ids: list[int], *, projection: str = "retry") -> dict[int, dict]:
    """按根任务批量读取 Attempt，供注册列表投影避免逐行查询。"""
    roots = sorted({int(value) for value in root_job_ids if value is not None})
    if not roots:
        return {}
    if not readonly_task_query():
        init()
    table = _table("registration_attempts")
    with _connect() as conn, conn.cursor() as cur:
        if projection == "retry":
            # 列表重试投影仅读取判定所需的窄字段，避免整批解码 data/private_context 大 JSON。
            cols = (
                "id, root_job_id, source_root_job_id, account_id, email, email_snapshot, email_source, "
                "checkpoint, remote_identity_state, remote_account_state, local_account_state, target_status, "
                "jsonb_build_object('has_password', NULLIF(BTRIM(COALESCE(private_context->>'password', '')), '') IS NOT NULL) AS data"
            )
            cur.execute(
                f"SELECT {cols} FROM {table} WHERE root_job_id = ANY(%s) "
                f"UNION "
                f"SELECT {cols} FROM {table} WHERE source_root_job_id = ANY(%s) "
                "ORDER BY id DESC",
                (roots, roots),
            )
            attempts = [
                {
                    **item,
                    "data": _decode(item.get("data")),
                }
                for item in cur.fetchall()
            ]
        else:
            cur.execute(
                f"SELECT * FROM {table} "
                "WHERE root_job_id = ANY(%s) OR source_root_job_id = ANY(%s) "
                "ORDER BY id DESC",
                (roots, roots),
            )
            attempts = [_row(item) for item in cur.fetchall()]
    by_root: dict[int, dict] = {}
    for attempt in attempts:
        for raw_root_id in (attempt.get("root_job_id"), attempt.get("source_root_job_id")):
            if raw_root_id is None:
                continue
            try:
                root_id = int(raw_root_id)
            except (TypeError, ValueError):
                continue
            if root_id in roots:
                by_root.setdefault(root_id, attempt)
    return by_root


def get_latest_attempt_by_account(account_id: int) -> dict | None:
    """Return the newest durable registration attempt for one account."""
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {_table('registration_attempts')} "
            "WHERE account_id=%s ORDER BY updated_at DESC, id DESC LIMIT 1",
            (int(account_id),),
        )
        return _row(cur.fetchone())


def get_latest_attempts_by_accounts(account_ids: list[int]) -> dict[int, dict]:
    if not account_ids:
        return {}
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT DISTINCT ON (account_id) * FROM {_table('registration_attempts')} "
            "WHERE account_id=ANY(%s) ORDER BY account_id,updated_at DESC,id DESC",
            (account_ids,),
        )
        return {row["account_id"]: _row(row) for row in cur.fetchall()}


def list_attempts(*, limit: int = 100, checkpoint: str | None = None) -> list[dict]:
    init()
    params: list[Any] = []
    where = ""
    if checkpoint is not None:
        where = " WHERE checkpoint=%s"
        params.append(_validate_checkpoint(checkpoint))
    params.append(max(1, int(limit)))
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {_table('registration_attempts')}{where} "
            "ORDER BY id DESC LIMIT %s",
            params,
        )
        return [_row(item) for item in cur.fetchall()]


def create_attempt(
    email: str,
    *,
    email_source: str | None = None,
    root_job_id: int | None = None,
    attempt_uuid: str | None = None,
    driver: str | None = None,
    resume_policy: str | None = None,
    data: dict | None = None,
) -> dict:
    """Create an intent once; repeated calls for one root job return that intent."""
    init()
    address = str(email or "").strip()
    if not address:
        raise ValueError("注册 Attempt 必须有 email")
    identifier = str(attempt_uuid or uuid.uuid4())
    now = _now()
    with _connect() as conn, conn.cursor() as cur:
        if root_job_id is not None:
            cur.execute(
                f"""
                INSERT INTO {_table('registration_attempts')} (
                    attempt_uuid, source_root_job_id, root_job_id, email_snapshot, email,
                    email_source, driver, resume_policy, checkpoint,
                    remote_identity_state, remote_account_state, local_account_state,
                    target_status, created_at, updated_at, data
                ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'created','not_started','not_started','none','pending',%s,%s,%s::jsonb)
                ON CONFLICT (source_root_job_id) DO UPDATE SET
                    email_snapshot=CASE WHEN EXCLUDED.email_snapshot<>'' THEN EXCLUDED.email_snapshot ELSE {_table('registration_attempts')}.email_snapshot END,
                    email=COALESCE(NULLIF(EXCLUDED.email,''), {_table('registration_attempts')}.email),
                    email_source=COALESCE(EXCLUDED.email_source, {_table('registration_attempts')}.email_source),
                    driver=COALESCE(EXCLUDED.driver, {_table('registration_attempts')}.driver),
                    resume_policy=COALESCE(EXCLUDED.resume_policy, {_table('registration_attempts')}.resume_policy),
                    data={_table('registration_attempts')}.data || EXCLUDED.data,
                    updated_at=EXCLUDED.updated_at,
                    checkpoint=CASE WHEN {_table('registration_attempts')}.checkpoint IN ('unknown','') THEN 'created' ELSE {_table('registration_attempts')}.checkpoint END,
                    remote_identity_state=CASE WHEN {_table('registration_attempts')}.remote_identity_state IN ('unknown','') THEN 'not_started' ELSE {_table('registration_attempts')}.remote_identity_state END,
                    remote_account_state=CASE WHEN {_table('registration_attempts')}.remote_account_state IN ('unknown','') THEN 'not_started' ELSE {_table('registration_attempts')}.remote_account_state END,
                    local_account_state=CASE WHEN {_table('registration_attempts')}.local_account_state IN ('unknown','missing','') THEN 'none' ELSE {_table('registration_attempts')}.local_account_state END,
                    target_status=CASE WHEN {_table('registration_attempts')}.target_status IN ('unknown','') THEN 'pending' ELSE {_table('registration_attempts')}.target_status END
                RETURNING id
                """,
                (identifier, int(root_job_id), int(root_job_id), address, address,
                 str(email_source or "").strip() or None, str(driver or "").strip() or None,
                 str(resume_policy or "").strip() or None, now, now, _json(data or {})),
            )
        else:
            cur.execute(
                f"""
                INSERT INTO {_table('registration_attempts')} (
                    attempt_uuid, email_snapshot, email, email_source, driver, resume_policy,
                    checkpoint, remote_identity_state, remote_account_state, local_account_state,
                    target_status, created_at, updated_at, data
                ) VALUES (%s,%s,%s,%s,%s,%s,'created','not_started','not_started','none','pending',%s,%s,%s::jsonb)
                ON CONFLICT (attempt_uuid) DO UPDATE SET updated_at=EXCLUDED.updated_at
                RETURNING id
                """,
                (identifier, address, address, str(email_source or "").strip() or None,
                 str(driver or "").strip() or None, str(resume_policy or "").strip() or None,
                 now, now, _json(data or {})),
            )
        attempt_id = int(cur.fetchone()["id"])
        return _attempt_from_cursor(cur, attempt_id) or {}


def ensure_attempt_for_job(job_id: int, *, conn=None, data: dict | None = None) -> dict:
    """Link a legacy job to its root Attempt, preserving the Attempt on retries."""
    init()
    own = conn is None
    with (_connect() if own else nullcontext(conn)) as active:
        with active.cursor() as cur:
            cur.execute(f"SELECT * FROM {_table('registration_jobs')} WHERE id=%s", (int(job_id),))
            job = _row(cur.fetchone())
            if not job:
                raise LookupError(f"注册任务不存在: {job_id}")
            if job.get("attempt_id"):
                attempt_id = int(job["attempt_id"])
                if data:
                    cur.execute(
                        f"UPDATE {_table('registration_attempts')} SET data=data || %s::jsonb, updated_at=%s WHERE id=%s",
                        (_json(data), _now(), attempt_id),
                    )
                attempt = _attempt_from_cursor(cur, attempt_id)
            else:
                root_id = int(job.get("root_job_id") or job_id)
                cur.execute(
                    f"SELECT id FROM {_table('registration_attempts')} WHERE root_job_id=%s OR source_root_job_id=%s LIMIT 1",
                    (root_id, root_id),
                )
                existing = cur.fetchone()
                if existing:
                    attempt_id = int(existing["id"])
                    # operation.py may have created a compatibility projection
                    # before this storage contract was installed.  Fill the new
                    # additive columns, but never rewind an advanced checkpoint.
                    cur.execute(
                        f"""
                    UPDATE {_table('registration_attempts')}
                        SET root_job_id=COALESCE(root_job_id,%s),
                            email_snapshot=CASE WHEN email_snapshot='' THEN %s ELSE email_snapshot END,
                            email=COALESCE(NULLIF(email,''),%s),
                            email_source=COALESCE(email_source,%s),
                            checkpoint=CASE WHEN checkpoint IN ('unknown','') THEN 'created' ELSE checkpoint END,
                            remote_identity_state=CASE WHEN remote_identity_state IN ('unknown','') THEN 'not_started' ELSE remote_identity_state END,
                            remote_account_state=CASE WHEN remote_account_state IN ('unknown','') THEN 'not_started' ELSE remote_account_state END,
                            local_account_state=CASE WHEN local_account_state IN ('unknown','missing','') THEN 'none' ELSE local_account_state END,
                            target_status=CASE WHEN target_status IN ('unknown','') THEN 'pending' ELSE target_status END,
                            data={_table('registration_attempts')}.data || %s::jsonb,
                            updated_at=%s
                        WHERE id=%s
                        """,
                        (root_id, str(job.get("email") or ""), str(job.get("email") or ""),
                         str(job.get("email_source") or "").strip() or None, _json(data or {}), _now(), attempt_id),
                    )
                else:
                    now = _now()
                    cur.execute(
                        f"""
                        INSERT INTO {_table('registration_attempts')} (
                            attempt_uuid, source_root_job_id, root_job_id, email_snapshot, email,
                            email_source, checkpoint, remote_identity_state, remote_account_state,
                            local_account_state, target_status, created_at, updated_at, data
                        ) VALUES (%s,%s,%s,%s,%s,%s,'created','not_started','not_started','none','pending',%s,%s,%s::jsonb)
                        ON CONFLICT (source_root_job_id) DO UPDATE SET updated_at=EXCLUDED.updated_at
                        RETURNING id
                        """,
                        (str(uuid.uuid5(uuid.NAMESPACE_URL, f"turb-registration-attempt:{root_id}")),
                         root_id, root_id, str(job.get("email") or ""), str(job.get("email") or ""),
                         str(job.get("email_source") or "").strip() or None, now, now,
                         _json({"legacy_root_job_id": root_id, **dict(data or {})})),
                    )
                    attempt_id = int(cur.fetchone()["id"])
                cur.execute(
                    f"UPDATE {_table('registration_jobs')} SET attempt_id=%s, updated_at=COALESCE(updated_at, %s) WHERE id=%s",
                    (attempt_id, _now().isoformat(timespec="seconds"), int(job_id)),
                )
                attempt = _attempt_from_cursor(cur, attempt_id)
            return attempt or {}


def _insert_event(
    cur,
    *,
    attempt_id: int,
    run_id: int | None,
    job_id: int | None,
    checkpoint: str,
    event_type: str,
    level: str,
    message: str | None,
    detail: dict | None,
    execution_id: str | None,
    event_uuid: str | None,
) -> None:
    event_key = str(event_uuid or uuid.uuid5(
        uuid.NAMESPACE_URL,
        f"turb-registration-event:{attempt_id}:{run_id or 0}:{checkpoint}:{event_type}:{execution_id or ''}",
    ))
    cur.execute(
        f"""
        INSERT INTO {_table('registration_events')} (
            event_uuid, attempt_id, run_id, job_id, created_at, execution_id,
            checkpoint, event_type, level, message, detail
        ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
        ON CONFLICT (event_uuid) DO NOTHING
        """,
        (event_key, int(attempt_id), int(run_id) if run_id is not None else None,
         int(job_id) if job_id is not None else None, _now(), str(execution_id or "").strip() or None,
         checkpoint, str(event_type or "checkpoint"), str(level or "INFO").upper(),
         str(message or "")[:2000] or None, _json(detail or {})),
    )


def advance_checkpoint(
    attempt_id: int,
    checkpoint: str,
    *,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
    event_type: str = "checkpoint",
    level: str = "INFO",
    message: str | None = None,
    detail: dict | None = None,
    remote_identity_state: str | None = None,
    remote_account_state: str | None = None,
    local_account_state: str | None = None,
    target_status: str | None = None,
    event_uuid: str | None = None,
) -> dict:
    """Advance one-way and append the audit event in one database transaction."""
    target = _validate_checkpoint(checkpoint)
    if local_account_state is not None and local_account_state not in LOCAL_ACCOUNT_STATES:
        raise ValueError(f"未知本地账号状态: {local_account_state!r}")
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        current = _row(cur.fetchone())
        if current is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        current_checkpoint = str(current.get("checkpoint") or "created").lower()
        if current_checkpoint not in CHECKPOINT_RANK:
            current_checkpoint = "created"
        if CHECKPOINT_RANK[target] < CHECKPOINT_RANK[current_checkpoint]:
            preserved_detail = dict(detail or {})
            preserved_detail.update({
                "attempt_checkpoint_preserved": current_checkpoint,
                "run_checkpoint": target,
            })
            cur.execute(
                f"""
                UPDATE {_table('registration_attempts')}
                   SET updated_at=%s, active_execution_id=COALESCE(%s, active_execution_id), heartbeat_at=%s
                 WHERE id=%s
                """,
                (_now(), str(execution_id or "").strip() or None, _now(), int(attempt_id)),
            )
            _insert_event(
                cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=target,
                event_type=event_type, level=level, message=message, detail=preserved_detail,
                execution_id=execution_id, event_uuid=event_uuid,
            )
            return _attempt_from_cursor(cur, int(attempt_id)) or {}
        current_identity = str(current.get("remote_identity_state") or "not_started")
        current_identity = current_identity if current_identity in REMOTE_STATES else "not_started"
        current_account = str(current.get("remote_account_state") or "not_started")
        current_account = current_account if current_account in REMOTE_STATES else "not_started"
        current_local = str(current.get("local_account_state") or "none")
        current_local = current_local if current_local in LOCAL_ACCOUNT_STATES else "none"
        remote_identity = _validate_remote(remote_identity_state, current_identity)
        remote_account = _validate_remote(remote_account_state, current_account)
        local_state = local_account_state or current_local
        status = target_status
        if status is None:
            status = "completed" if target == "completed" else ("manual_reconcile" if target == "manual_reconcile" else str(current.get("target_status") or "pending"))
        completed_at = _now() if target in {"completed", "failed", "manual_reconcile"} else current.get("completed_at")
        cur.execute(
            f"""
            UPDATE {_table('registration_attempts')}
            SET checkpoint=%s, remote_identity_state=%s, remote_account_state=%s,
                local_account_state=%s, target_status=%s, updated_at=%s,
                completed_at=%s, terminal_at=%s,
                active_execution_id=COALESCE(%s, active_execution_id), heartbeat_at=%s
            WHERE id=%s
            """,
            (target, remote_identity, remote_account, local_state, status, _now(), completed_at,
             completed_at, str(execution_id or "").strip() or None, _now(), int(attempt_id)),
        )
        _insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=target,
            event_type=event_type, level=level, message=message, detail=detail,
            execution_id=execution_id, event_uuid=event_uuid,
        )
        return _attempt_from_cursor(cur, int(attempt_id)) or {}


def mark_request_unknown(
    attempt_id: int,
    *,
    target: str,
    identity_response_confirmed: bool = False,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
    message: str | None = None,
    detail: dict | None = None,
) -> dict:
    """Record an ambiguous remote result without rewinding a checkpoint."""
    field = {"identity": "remote_identity_state", "account": "remote_account_state"}.get(str(target).strip().lower())
    if field is None:
        raise ValueError("target 必须是 identity 或 account")
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT checkpoint FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        row = cur.fetchone()
        if row is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        checkpoint = str(row["checkpoint"] or "created")
        required_checkpoint = "password_request_started" if field == "remote_identity_state" else "account_request_started"
        if CHECKPOINT_RANK.get(checkpoint, 0) < CHECKPOINT_RANK[required_checkpoint]:
            raise ValueError(f"{target} 请求未知前必须先写入 {required_checkpoint} checkpoint")
        if field == "remote_identity_state":
            # user/register 的明确成功响应是不可逆事实；后续邮箱验证未知
            # 只影响账号完成状态，不能把已确认的身份重新写成未知。
            cur.execute(
                f"""
                UPDATE {_table('registration_attempts')}
                   SET remote_identity_state=CASE
                           WHEN remote_identity_state='confirmed' OR %s THEN 'confirmed'
                           ELSE 'request_unknown' END,
                       remote_account_state=CASE
                           WHEN %s AND remote_account_state<>'confirmed' THEN 'request_unknown'
                           ELSE remote_account_state END,
                       target_status='request_unknown', updated_at=%s
                 WHERE id=%s
                """,
                (identity_response_confirmed is True, identity_response_confirmed is True, _now(), int(attempt_id)),
            )
        else:
            cur.execute(
                f"UPDATE {_table('registration_attempts')} SET {field}='request_unknown', target_status='request_unknown', updated_at=%s WHERE id=%s",
                (_now(), int(attempt_id)),
            )
        _insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=checkpoint,
            event_type="request_unknown", level="WARNING", message=message or "远端请求结果未知",
            detail={**(detail or {}), "target": target}, execution_id=execution_id, event_uuid=None,
        )
        return _attempt_from_cursor(cur, int(attempt_id)) or {}


def mark_manual_reconcile(
    attempt_id: int,
    *,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
    message: str | None = None,
    detail: dict | None = None,
) -> dict:
    return advance_checkpoint(
        attempt_id, "manual_reconcile", run_id=run_id, job_id=job_id,
        execution_id=execution_id, event_type="manual_reconcile", level="WARNING",
        message=message or "需要人工对账", detail=detail, target_status="manual_reconcile",
    )


def start_run(
    attempt_id: int,
    *,
    job_id: int | None = None,
    action_type: str = "registration",
    execution_id: str | None = None,
    worker_pid: int | None = None,
    data: dict | None = None,
    initial_status: str = "queued",
    started_at: Any = None,
    completed_at: Any = None,
    error_code: str | None = None,
    error_message: str | None = None,
    result_summary: dict | None = None,
    historical: bool = False,
) -> dict:
    """Start one execution for an existing Attempt; retries add a Run only."""
    status_value = str(initial_status or "queued").strip().lower()
    if status_value not in RUN_STATUSES:
        raise ValueError(f"未知 RegistrationRun 初始状态: {initial_status!r}")
    if status_value in TERMINAL_RUN_STATUSES and completed_at is None:
        completed_at = _now()
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,email,email_snapshot FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        identity = cur.fetchone()
        if identity is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        if not historical and status_value in ACTIVE_RUN_STATUSES:
            address = str((identity or {}).get('email') or (identity or {}).get('email_snapshot') or '').strip().lower()
            if address:
                # 与删除/退租串行，只阻止恢复已明确删除的素材，不改变认证步骤。
                record_store.advisory_xact_lock(conn, 'registered-account:' + address)
                from core.storage.email.deletion import pool_deleted
                if pool_deleted(address, conn=conn):
                    raise ValueError('local_email_deleted: 原邮箱已删除，不能继续注册')
        if job_id is not None:
            cur.execute(f"SELECT id, attempt_id FROM {_table('registration_jobs')} WHERE id=%s", (int(job_id),))
            job = cur.fetchone()
            if job is None:
                raise LookupError(f"注册任务不存在: {job_id}")
            if job["attempt_id"] is not None and int(job["attempt_id"]) != int(attempt_id):
                raise ValueError("registration_job 已关联其他 Attempt")
            cur.execute(f"UPDATE {_table('registration_jobs')} SET attempt_id=%s WHERE id=%s", (int(attempt_id), int(job_id)))
            cur.execute(f"SELECT * FROM {_table('registration_runs')} WHERE job_id=%s", (int(job_id),))
            existing_job_run = cur.fetchone()
            if existing_job_run:
                if historical and status_value in TERMINAL_RUN_STATUSES:
                    # A previous backfill may have created a queued Run for a
                    # job that was already terminal.  Reconcile that one row
                    # in place so repeated --apply remains idempotent.
                    cur.execute(
                        f"""
                        UPDATE {_table('registration_runs')}
                        SET status=%s, started_at=COALESCE(started_at,%s), completed_at=COALESCE(%s,completed_at),
                            heartbeat_at=NULL, error_code=COALESCE(%s,error_code),
                            error_message=COALESCE(%s,error_message),
                            data=data || %s::jsonb
                        WHERE id=%s
                        RETURNING *
                        """,
                        (
                            status_value, started_at, completed_at, error_code, error_message,
                            _json({"legacy_job_status": str(initial_status or "")}), int(existing_job_run["id"]),
                        ),
                    )
                    return _row(cur.fetchone()) or {}
                if not historical and str(existing_job_run.get("status") or "") == "queued":
                    now = _now()
                    cur.execute(
                        f"""
                        UPDATE {_table('registration_runs')}
                           SET status='running', started_at=COALESCE(started_at,%s),
                               execution_id=COALESCE(%s,execution_id), worker_pid=COALESCE(%s,worker_pid),
                               heartbeat_at=%s
                         WHERE id=%s
                         RETURNING *
                        """,
                        (started_at or now, str(execution_id or "").strip() or None,
                         int(worker_pid) if worker_pid is not None else None, now, int(existing_job_run["id"])),
                    )
                    return _row(cur.fetchone()) or {}
                return _row(existing_job_run) or {}
        cur.execute(
            f"SELECT * FROM {_table('registration_runs')} WHERE attempt_id=%s AND status IN ('queued','running') ORDER BY run_no DESC LIMIT 1",
            (int(attempt_id),),
        )
        active = cur.fetchone()
        if active:
            if not historical:
                return _row(active) or {}
            if status_value in ACTIVE_RUN_STATUSES:
                # Historical rows must each have a unique Run.  If two legacy
                # rows claim to be active under one Attempt, preserve both
                # histories and make the later one explicitly interrupted
                # rather than violating the one-active-Run invariant.
                status_value = "interrupted"
                completed_at = completed_at or _now()
                error_code = error_code or "legacy_active_run_conflict"
                error_message = error_message or "历史任务与同一 Attempt 的活动 Run 冲突"
            # A historical terminal row is a distinct execution.  Preserve its
            # terminal state and insert a new Run for this job.
        cur.execute(f"SELECT COALESCE(MAX(run_no),0)+1 AS n FROM {_table('registration_runs')} WHERE attempt_id=%s", (int(attempt_id),))
        run_no = int(cur.fetchone()["n"])
        now = _now()
        cur.execute(
            f"""
            INSERT INTO {_table('registration_runs')} (
                run_uuid, attempt_id, job_id, run_no, action_type, status,
                execution_id, worker_pid, heartbeat_at, started_at, completed_at,
                error_code, error_message, result_summary, created_at, data
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb)
            RETURNING *
            """,
            (str(uuid.uuid4()), int(attempt_id), int(job_id) if job_id is not None else None, run_no,
             str(action_type or "registration"), status_value, str(execution_id or "").strip() or None,
             int(worker_pid) if worker_pid is not None else None,
             now if status_value in ACTIVE_RUN_STATUSES else None, started_at, completed_at,
             error_code, str(error_message or "")[:2000] or None, _json(result_summary or {}), now,
             _json(data or {})),
        )
        return _row(cur.fetchone()) or {}


def retry_run(attempt_id: int, **kwargs: Any) -> dict:
    return start_run(attempt_id, **kwargs)


def list_runs(attempt_id: int, *, limit: int = 100) -> list[dict]:
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {_table('registration_runs')} WHERE attempt_id=%s ORDER BY run_no DESC LIMIT %s",
            (int(attempt_id), max(1, int(limit))),
        )
        return [_row(item) for item in cur.fetchall()]


def get_run(run_id: int) -> dict | None:
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_runs')} WHERE id=%s", (int(run_id),))
        return _row(cur.fetchone())


def finish_run(
    run_id: int,
    *,
    status: str,
    error_code: str | None = None,
    error_message: str | None = None,
    result_summary: dict | None = None,
    standalone_diagnostic: dict | None = None,
) -> dict:
    value = str(status or "").strip().lower()
    if value not in RUN_STATUSES:
        raise ValueError(f"未知 RegistrationRun 状态: {status!r}")
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_runs')} WHERE id=%s FOR UPDATE", (int(run_id),))
        run = cur.fetchone()
        if run is None:
            raise LookupError(f"RegistrationRun 不存在: {run_id}")
        completed = _now() if value in TERMINAL_RUN_STATUSES else None
        diagnostic_data = "{}"
        if standalone_diagnostic is not None and run.get("job_id") is None and completed is not None:
            from core.operations.diagnostics import normalize_diagnostic, validate_observation

            try:
                source = (result_summary or {}).get("registration_diagnostic_source") or {}
                diagnostic = normalize_diagnostic(
                    context={"task_type": run["action_type"], "attempt_id": run["attempt_id"],
                             "execution_id": run.get("execution_id"), "status": value,
                             "completed_at": completed, "source_token": source.get("digest")},
                    observation=standalone_diagnostic, evidence=[], legacy={},
                )
                diagnostic_data = json.dumps(
                    {"standalone_diagnostic": validate_observation(diagnostic)}, ensure_ascii=False, allow_nan=False,
                )
            except Exception as exc:
                logging.getLogger(__name__).warning("独立注册终态诊断格式化失败：%s", type(exc).__name__)
        cur.execute(
            f"""
            UPDATE {_table('registration_runs')}
            SET status=%s, error_code=%s, error_message=%s, result_summary=%s::jsonb,
                completed_at=%s, duration_ms=CASE WHEN started_at IS NULL OR %s IS NULL THEN duration_ms
                    ELSE GREATEST(0, EXTRACT(EPOCH FROM (%s-started_at))*1000)::BIGINT END,
                heartbeat_at=%s, data=data || %s::jsonb
            WHERE id=%s
            RETURNING *
            """,
            (value, error_code, str(error_message or "")[:2000] or None, _json(result_summary or {}),
             completed, completed, completed, _now(), diagnostic_data, int(run_id)),
        )
        updated = _row(cur.fetchone()) or {}
        if value in TERMINAL_RUN_STATUSES:
            execution_id = str(run.get("execution_id") or "").strip()
            if execution_id:
                cur.execute(
                    f"""
                    UPDATE {_table('registration_attempts')}
                       SET active_execution_id=NULL, updated_at=%s, heartbeat_at=%s
                     WHERE id=%s AND active_execution_id=%s
                    """,
                    (completed, completed, int(run["attempt_id"]), execution_id),
                )
        if value in {"request_unknown", "manual_reconcile"}:
            _insert_event(
                cur, attempt_id=int(run["attempt_id"]), run_id=int(run_id), job_id=run.get("job_id"),
                checkpoint="manual_reconcile", event_type=value, level="WARNING",
                message=error_message or value, detail=result_summary, execution_id=run.get("execution_id"), event_uuid=None,
            )
        return updated


def correct_run_failure_diagnostics(
    run_id: int, *, registration_diagnostics: dict, evidence: dict,
) -> dict:
    """凭已核验的超时证据更正历史主原因，不改执行、恢复或邮箱状态。"""
    from core.operations.errors import registration_diagnostic_cause_code, safe_registration_diagnostics

    if (not isinstance(evidence, dict)
            or set(evidence) != {"source", "event_type", "wait_seconds"}
            or evidence.get("source") != "verified_task_log"
            or evidence.get("event_type") != "mailbox_timeout"
            or type(evidence.get("wait_seconds")) is not int
            or not 1 <= evidence["wait_seconds"] <= 86400):
        raise ValueError("历史诊断更正需要已核验任务日志中的明确收码超时证据")
    diagnostics = safe_registration_diagnostics(registration_diagnostics)
    if (diagnostics.get("operation") != "mailbox_wait"
            or diagnostics.get("failure_kind") != "no_mail"
            or diagnostics.get("failure_stage") != "email_otp"
            or diagnostics.get("otp_received") is not False
            or diagnostics.get("profile_confirmed") is not False
            or diagnostics.get("last_confirmed_stage") in {"email_otp", "profile", "token"}
            or diagnostics.get("http_status") is not None
            or diagnostics.get("auth_error")
            or registration_diagnostic_cause_code(diagnostics) != "email_otp_no_mail"):
        raise ValueError("只能用明确的未收码诊断更正历史原因，不能从未知错误推断")
    generic_causes = {"", "registration_failed", "user_register_result_unknown", "protocol_failure_evidence_missing"}
    job_id = None
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_runs')} WHERE id=%s FOR UPDATE", (int(run_id),))
        run = cur.fetchone()
        if run is None:
            raise LookupError(f"RegistrationRun 不存在: {run_id}")
        if run["status"] not in {"failed", "request_unknown", "manual_reconcile"}:
            raise ValueError("只能更正终态失败或结果待确认 Run 的诊断")
        summary = _decode(run.get("result_summary")) or {}
        if not isinstance(summary, dict) or str(summary.get("cause_code") or "") not in generic_causes:
            raise ValueError("已有明确主原因，不能用历史更正覆盖")
        previous = safe_registration_diagnostics(summary.get("registration_diagnostics"))
        if (previous.get("otp_received") is True or previous.get("profile_confirmed") is True
                or previous.get("failure_stage") not in {None, "email_otp"}
                or previous.get("operation") not in {None, "other", "mailbox_wait"}
                or previous.get("failure_kind") not in {None, "unknown", "no_mail"}
                or previous.get("last_confirmed_stage") in {"email_otp", "profile", "token"}
                or previous.get("http_status") is not None or previous.get("auth_error")):
            raise ValueError("原 Run 已有与未收码矛盾的诊断证据")
        message = "email_otp_no_mail: 等待窗口内未收到验证码邮件"
        if str(run.get("error_message") or "").lstrip().startswith("request_unknown:"):
            message = "request_unknown: " + message
        job_id = run.get("job_id")
        if job_id is not None:
            cur.execute(f"SELECT * FROM {_table('registration_jobs')} WHERE id=%s FOR UPDATE", (int(job_id),))
            job = cur.fetchone()
            data = _decode(job.get("data")) if job else None
            data = data if isinstance(data, dict) else {}
            steps = data.get("progress_steps")
            step = steps.get("email_otp") if isinstance(steps, dict) else None
            if (not job or job.get("status") not in {"failed", "request_unknown", "manual_reconcile"}
                    or job.get("attempt_id") != run["attempt_id"]
                    or data.get("progress_stage") not in {"email_otp", "complete"}
                    or not isinstance(step, dict) or step.get("state") != "failed"):
                raise ValueError("关联任务必须仍是同一 Attempt 的邮箱验证终态失败")
            # 只替换当前步骤文案；transitions、原日志和其他 JSON 字段全部保留。
            cur.execute(
                f"UPDATE {_table('registration_jobs')} "
                "SET data=jsonb_set(data || %s::jsonb, '{progress_steps,email_otp,detail}', %s::jsonb) WHERE id=%s",
                (json.dumps({"error_message": message}, ensure_ascii=False),
                 json.dumps(message, ensure_ascii=False), int(job_id)),
            )
        patch = {"cause_code": "email_otp_no_mail", "registration_diagnostics": diagnostics}
        # 新字段已逐项清洗；JSONB 合并不重新清洗、截断原 Run 的恢复事实。
        cur.execute(
            f"UPDATE {_table('registration_runs')} "
            "SET error_message=%s, result_summary=COALESCE(result_summary,'{}'::jsonb) || %s::jsonb "
            "WHERE id=%s RETURNING *",
            (message, json.dumps(patch, ensure_ascii=False), int(run_id)),
        )
        updated = _row(cur.fetchone()) or {}
        cur.execute(f"SELECT checkpoint FROM {_table('registration_attempts')} WHERE id=%s", (run["attempt_id"],))
        attempt = cur.fetchone()
        _insert_event(
            cur, attempt_id=run["attempt_id"], run_id=run["id"], job_id=job_id,
            checkpoint=attempt["checkpoint"], event_type="diagnostic.corrected", level="INFO",
            message="已核验原任务收码超时，仅更正失败原因",
            detail={"previous_cause_code": str(summary.get("cause_code") or ""),
                    "cause_code": "email_otp_no_mail", "evidence": dict(evidence)},
            execution_id=run.get("execution_id"), event_uuid=None,
        )
        if job_id is not None:
            from core.storage.operations.store import _correct_registration_failure_projection

            _correct_registration_failure_projection(
                cur, job_id=int(job_id), error_message=message, diagnostic_summary=patch,
            )
    return updated


def recover_interrupted_runs(
    *,
    excluded_account_ids: Iterable[int] | None = None,
    excluded_source_ids: Iterable[str | int] | None = None,
) -> int:
    """Close queued/running registration runs left by a crashed worker.

    Recovery only changes statuses and appends facts; it never deletes attempts,
    runs, events, or legacy jobs.  During the operation migration the caller may
    provide row-level fences for durable runs that are still active.  An account
    fence is resolved through the owning RegistrationAttempt, while a source
    fence covers both the compatibility job id and the RegistrationRun id.
    """
    init()
    recovered = 0
    excluded_accounts = sorted({int(item) for item in (excluded_account_ids or ())})
    excluded_sources = sorted({str(item).strip() for item in (excluded_source_ids or ()) if str(item).strip()})
    where_parts = ["rr.status IN ('queued','running')"]
    where_params: list[Any] = []
    if excluded_accounts:
        where_parts.append("(a.account_id IS NULL OR a.account_id <> ALL(%s))")
        where_params.append(excluded_accounts)
    if excluded_sources:
        where_parts.extend(("rr.id::text <> ALL(%s)", "COALESCE(rr.job_id::text, '') <> ALL(%s)"))
        where_params.extend((excluded_sources, excluded_sources))
    from core.operations.concurrency import active_execution_ids, admission_transaction

    with admission_transaction() as conn, conn.cursor() as cur:
        active_executions = sorted(active_execution_ids(conn=conn))
        if active_executions:
            where_parts.append("COALESCE(rr.execution_id, '') <> ALL(%s)")
            where_params.append(active_executions)
        cur.execute(
            f"""
            SELECT rr.*
            FROM {_table('registration_runs')} rr
            JOIN {_table('registration_attempts')} a ON a.id=rr.attempt_id
            WHERE {' AND '.join(where_parts)}
            ORDER BY rr.id
            FOR UPDATE OF rr
            """,
            tuple(where_params),
        )
        rows = cur.fetchall()
        for run in rows:
            completed = _now()
            cur.execute(
                f"""
                UPDATE {_table('registration_runs')}
                SET status='interrupted', completed_at=%s,
                    error_code='worker_interrupted',
                    error_message='执行进程中断，等待同一 Attempt 恢复', heartbeat_at=%s
                WHERE id=%s
                """,
                (completed, completed, int(run["id"])),
            )
            cur.execute(
                f"UPDATE {_table('registration_attempts')} SET active_execution_id=NULL, updated_at=%s WHERE id=%s",
                (completed, int(run["attempt_id"])),
            )
            _insert_event(
                cur, attempt_id=int(run["attempt_id"]), run_id=int(run["id"]),
                job_id=run.get("job_id"), checkpoint="manual_reconcile", event_type="run_interrupted",
                level="WARNING", message="执行进程中断，等待同一 Attempt 恢复",
                detail={"run_id": int(run["id"])}, execution_id=run.get("execution_id"),
                event_uuid=str(uuid.uuid5(uuid.NAMESPACE_URL, f"turb-registration-interrupted:{run['id']}")),
            )
            recovered += 1
    return recovered


def recover_stale_runs(*, stale_seconds: int = 180) -> int:
    """收口心跳超时的 running Run：进程被杀后不会自行写终态。"""
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {_table('registration_runs')} rr
            SET status='interrupted', completed_at=%s,
                error_code='worker_interrupted',
                error_message='执行进程中断，等待同一 Attempt 恢复'
            WHERE rr.status='running'
              AND COALESCE(rr.heartbeat_at, rr.started_at, rr.created_at) < now() - make_interval(secs => %s)
            RETURNING rr.id, rr.attempt_id
            """,
            (_now(), int(max(30, stale_seconds))),
        )
        rows = cur.fetchall()
        try:
            items = [(int(row[0]), int(row[1])) for row in rows]
        except (KeyError, TypeError, IndexError):
            items = [(int(row["id"]), int(row["attempt_id"])) for row in rows]
        for _run_id, attempt_id in items:
            cur.execute(
                f"UPDATE {_table('registration_attempts')} SET active_execution_id=NULL, updated_at=%s WHERE id=%s",
                (_now(), attempt_id),
            )
    return len(items)


def close_stuck_running_jobs(*, stale_seconds: int = 900, limit: int = 50) -> int:
    """收口长时间没有任何进展的 running 任务（HTTP 卡死等）。

    阈值远高于正常等码窗口（300s），避免误杀；只是最后的安全网。
    """
    init()
    from core.storage.registration import jobs_repository

    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT j.id
            FROM {_table('registration_jobs')} j
            WHERE j.status = 'running'
              AND COALESCE(
                    (j.data->>'progress_updated_at')::timestamptz,
                    (j.data->>'started_at')::timestamptz,
                    (j.data->>'created_at')::timestamptz
                  ) < now() - make_interval(secs => %s)
            ORDER BY j.id
            LIMIT %s
            """,
            (int(max(300, stale_seconds)), max(1, int(limit))),
        )
        rows = cur.fetchall()
        try:
            job_ids = [int(row[0]) for row in rows]
        except (KeyError, TypeError):
            job_ids = [int(row["id"]) for row in rows]
    closed = 0
    for job_id in job_ids:
        if jobs_repository.transition_job_status(
            job_id, ("running",), "failed",
            error="worker_stuck: 执行超过 15 分钟无进展，已终止",
            completed_at=_now().isoformat(timespec="seconds"),
        ):
            jobs_repository.update_job(job_id, error="worker_stuck: 执行超过 15 分钟无进展，已终止")
            closed += 1
    return closed


def close_jobs_for_interrupted_runs(*, limit: int = 200) -> int:
    """把仍有 interrupted Run 但旧任务行仍 running 的记录收口为失败。

    崩溃恢复只关闭 Run/Attempt；旧任务行若不一起收口，前端会永远显示“运行中”。
    """
    init()
    from core.storage.registration import jobs_repository

    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            SELECT DISTINCT rr.job_id
            FROM {_table('registration_runs')} rr
            JOIN {_table('registration_jobs')} j ON j.id = rr.job_id
            WHERE rr.status = 'interrupted'
              AND rr.job_id IS NOT NULL
              AND j.status IN ('queued', 'running')
            ORDER BY rr.job_id
            LIMIT %s
            """,
            (max(1, int(limit)),),
        )
        rows = cur.fetchall()
        try:
            job_ids = [int(row[0]) for row in rows]
        except (KeyError, TypeError):
            job_ids = [int(row["job_id"]) for row in rows]
    closed = 0
    for job_id in job_ids:
        if jobs_repository.transition_job_status(
            job_id, ("queued", "running"), "failed",
            error="worker_interrupted: 执行进程中断，未写入终态",
            completed_at=_now().isoformat(timespec="seconds"),
        ):
            jobs_repository.update_job(
                job_id, error="worker_interrupted: 执行进程中断，未写入终态",
            )
            closed += 1
    return closed


def _require_current_execution(cur, attempt: dict, *, run_id, execution_id, email: str) -> None:
    """凭据写入必须来自持有原身份的当前执行实例。"""
    execution = str(execution_id or "").strip()
    expected = str(attempt.get("email_snapshot") or attempt.get("email") or "").strip()
    if not execution or run_id is None or not expected or expected.casefold() != email.casefold():
        raise ValueError("注册凭据写入缺少原邮箱或当前执行实例")
    cur.execute(f"SELECT * FROM {_table('registration_runs')} WHERE id=%s", (int(run_id),))
    run = _row(cur.fetchone()) or {}
    if (run.get("attempt_id") != int(attempt["id"]) or run.get("status") != "running"
            or run.get("execution_id") != execution
            or (attempt.get("active_execution_id") and attempt["active_execution_id"] != execution)):
        raise ValueError("注册执行实例已变化，拒绝写入凭据")


def get_private_resume_context(attempt_id: int, *, email: str) -> dict:
    """只向内部恢复入口返回同一邮箱的私有上下文。"""
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT email_snapshot, email, private_context FROM {_table('registration_attempts')} WHERE id=%s", (int(attempt_id),))
        row = cur.fetchone() or {}
        expected = str(row.get("email_snapshot") or row.get("email") or "").strip()
        if not expected or expected.casefold() != str(email).strip().casefold():
            raise ValueError("恢复凭据的原邮箱不匹配")
        return dict(_decode(row.get("private_context")) or {})


def _browser_resume_connection(*, profile_id, debugger_address, driver_path, otp_after_ts) -> dict:
    """只接受本机连接元数据，不保留浏览器服务的完整返回内容。"""
    profile = str(profile_id or "").strip()
    address = str(debugger_address or "").strip()
    path = str(driver_path or "").strip()
    if not profile or any(ord(char) < 32 for char in profile):
        raise ValueError("保留浏览器缺少有效的环境标识")
    if (not address or any(char in address for char in "/@?#\\")
            or any(char.isspace() for char in address)):
        raise ValueError("保留浏览器调试地址必须是本机 host:port")
    try:
        parsed = urlsplit(f"//{address}")
        host = parsed.hostname or ""
        port = parsed.port
        local = host.casefold() == "localhost" or ip_address(host).is_loopback
        if not local or not port or not 1 <= port <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError("保留浏览器调试地址必须是本机 host:port") from None
    if path and (not Path(path).is_absolute() or any(ord(char) < 32 for char in path)):
        raise ValueError("保留浏览器驱动地址必须是本机绝对路径")
    timestamp = None
    if otp_after_ts is not None:
        try:
            timestamp = float(otp_after_ts)
        except (TypeError, ValueError, OverflowError):
            raise ValueError("保留浏览器验证码时间必须是有限的非负时间") from None
        if isinstance(otp_after_ts, bool) or not math.isfinite(timestamp) or timestamp < 0:
            raise ValueError("保留浏览器验证码时间必须是有限的非负时间")
    return {
        "profile_id": profile, "debugger_address": address,
        "driver_path": path, "otp_after_ts": timestamp,
    }


def save_browser_resume_context(
    attempt_id: int, *, email: str, run_id: int, execution_id: str, job_id: int,
    profile_id: str, debugger_address: str, driver_path: str = "", otp_after_ts=None,
) -> dict:
    """在原 Attempt 内保存窗口连接，使无账号的失败任务也能跨进程续跑。"""
    connection = _browser_resume_connection(
        profile_id=profile_id, debugger_address=debugger_address,
        driver_path=driver_path, otp_after_ts=otp_after_ts,
    )
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = _row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        address = str(email or "").strip()
        _require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=address)
        cur.execute(f"SELECT job_id FROM {_table('registration_runs')} WHERE id=%s", (int(run_id),))
        run = cur.fetchone() or {}
        if run.get("job_id") != int(job_id):
            raise ValueError("保留浏览器连接的执行任务不匹配")
        root_id = int(attempt.get("root_job_id") or attempt.get("source_root_job_id") or 0)
        if not root_id or any(
            value is not None and int(value) != root_id
            for value in (attempt.get("root_job_id"), attempt.get("source_root_job_id"))
        ):
            raise ValueError("保留浏览器连接的原任务链不匹配")
        current_id = int(job_id)
        visited = set()
        while current_id not in visited:
            visited.add(current_id)
            cur.execute(
                f"SELECT id, attempt_id, email, root_job_id, parent_job_id, job_type "
                f"FROM {_table('registration_jobs')} WHERE id=%s", (current_id,),
            )
            job = cur.fetchone() or {}
            if (job.get("attempt_id") != int(attempt_id)
                    or str(job.get("email") or "").strip().casefold() != address.casefold()
                    or str(job.get("job_type") or "") not in {"registration", "registration_resume"}
                    or int(job.get("root_job_id") or current_id) != root_id):
                raise ValueError("保留浏览器连接的原任务身份不匹配")
            if current_id == root_id:
                if job.get("parent_job_id") is not None:
                    raise ValueError("保留浏览器连接的原任务链不匹配")
                break
            if not job.get("parent_job_id"):
                raise ValueError("保留浏览器连接的原任务链不匹配")
            current_id = int(job["parent_job_id"])
        else:
            raise ValueError("保留浏览器连接的原任务链不匹配")
        connection.update({"job_id": int(job_id), "root_job_id": root_id, "run_id": int(run_id)})
        private = dict(_decode(raw.get("private_context")) or {})
        private["retained_browser"] = connection
        cur.execute(
            f"UPDATE {_table('registration_attempts')} SET private_context=%s::jsonb, updated_at=%s WHERE id=%s",
            (json.dumps(private, ensure_ascii=False), _now(), int(attempt_id)),
        )
        return connection


def has_unresolved_submission_facts(attempt_id: int) -> bool:
    """只返回提交围栏是否仍未收口，不向任务投影暴露私有事实。"""
    from core.auth.browser.browser_submission import unresolved_submission_ids

    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT private_context FROM {_table('registration_attempts')} WHERE id=%s",
            (int(attempt_id),),
        )
        row = cur.fetchone() or {}
    private = dict(_decode(row.get("private_context")) or {})
    return bool(unresolved_submission_ids(private.get("submission_facts") or []))


def save_password_checkpoint(attempt_id: int, *, email: str, password: str, state: str,
                             run_id: int, execution_id: str, job_id=None, account: dict | None = None) -> dict:
    """原密码在远端请求前保存；确认后才建立待验证账号。"""
    if state not in {"prepared", "started", "confirmed"} or not str(password or "").strip():
        raise ValueError("密码检查点状态或凭据不完整")
    init()
    record_store.init()
    with _connect() as conn, conn.cursor() as cur:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = _row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        _require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        private = dict(_decode(raw.get("private_context")) or {})
        if private.get("password") and private["password"] != password:
            raise ValueError("原 Attempt 已有保存密码，拒绝替换")
        order = {"prepared": 0, "started": 1, "confirmed": 2}
        prior = str(private.get("password_state") or "prepared")
        if order.get(prior, 0) > order[state]:
            state = prior
        private.update({"password": password, "password_state": state})
        account_id = attempt.get("account_id")
        if state == "confirmed" and account is not None:
            record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
            existing = record_store.get_row_by(record_store.ACCOUNTS, "email", email, conn=conn, lower=True, for_update=True)
            if existing and str(existing.get("access_token") or "").strip():
                raise ValueError("同邮箱账号已有 Token，拒绝降级为待验证状态")
            extra = _decode((existing or {}).get("extra_json")) or {}
            extra.update({"account_password": password, "account_password_state": "candidate",
                          "registration_checkpoint": "email_verification_pending",
                          "registration_pending_reason": "email_otp_pending"})
            payload = {**dict(account), "email": email, "access_token": "", "extra_json": json.dumps(extra, ensure_ascii=False)}
            for key in list(payload):
                if key == "email_invalid" or key.startswith("email_invalid_"):
                    payload.pop(key)
            if existing:
                account_id = int(existing["id"])
                record_store.patch_row(record_store.ACCOUNTS, account_id, payload, conn=conn)
            else:
                payload.update(facts_for_address(email, source=str(payload.get("email_source") or ""), conn=conn))
                account_id = record_store.upsert_row_by(record_store.ACCOUNTS, "email", payload, conn=conn)
        checkpoint = {"prepared": "auth_started", "started": "password_request_started", "confirmed": "password_confirmed"}[state]
        current = str(attempt.get("checkpoint") or "created")
        if CHECKPOINT_RANK.get(current, 0) > CHECKPOINT_RANK[checkpoint]:
            checkpoint = current
        data = dict(attempt.get("data") or {})
        data.update({"has_password": True, "password_state": state})
        # confirmed 兼容旧的请求回执名；没有 Token 时密码仍然只是恢复候选。
        data["account_password_state"] = "candidate"
        cur.execute(f"UPDATE {_table('registration_attempts')} SET private_context=%s::jsonb, data=%s::jsonb, checkpoint=%s, account_id=%s, updated_at=%s WHERE id=%s",
                    (json.dumps(private), json.dumps(data), checkpoint, account_id, _now(), int(attempt_id)))
        if state == "confirmed":
            cur.execute(f"UPDATE {_table('registration_attempts')} SET remote_identity_state='confirmed' WHERE id=%s", (int(attempt_id),))
        _insert_event(cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint=checkpoint,
                      event_type=f"credential_{state}", level="INFO", message="原密码恢复检查点已保存",
                      detail={"phase": state}, execution_id=execution_id, event_uuid=None)
        return {"account_id": account_id, "state": state}


def _route_resume_authorized(private: dict, *, run_id: int | None, execution_id: str | None) -> bool:
    authorization = private.get("route_resume_authorization")
    password = private.get("password")
    return bool(
        isinstance(authorization, dict) and run_id is not None and execution_id
        and authorization.get("run_id") == int(run_id)
        and authorization.get("execution_id") == str(execution_id)
        and authorization.get("mode") == "identity_login"
        and isinstance(password, str) and password
        and authorization.get("candidate_digest") == hashlib.sha256(password.encode()).hexdigest()
    )


def _route_preauth_authorized(private: dict, *, run_id: int | None, execution_id: str | None) -> bool:
    authorization = private.get("route_resume_authorization")
    password = private.get("password")
    digest = hashlib.sha256(password.encode()).hexdigest() if isinstance(password, str) and password else ""
    return bool(
        isinstance(authorization, dict) and run_id is not None and execution_id
        and authorization.get("run_id") == int(run_id)
        and authorization.get("execution_id") == str(execution_id)
        and authorization.get("mode") == "preauth"
        and authorization.get("candidate_digest", "") == digest
    )


def _route_preauth_email_confirmed(authorization: dict, facts: list, *, run_id: int | None) -> bool:
    return any(
        isinstance(item, dict)
        and item.get("submission_id") == authorization.get("confirmed_email_submission_id")
        and item.get("phase") == "confirmed" and item.get("result") == "success"
        and item.get("kind") == "email" and item.get("stage") == "submit_email"
        and item.get("run_id") == run_id
        for item in facts
    )


def _route_first_profile_allowed(fact: dict, facts: list, unresolved_items: list,
                                 authorization: dict, *, run_id: int | None) -> bool:
    """新认证已成功且资料从未派发时补资料，不把旧密码/验码未知倒写成功。"""
    from core.auth.browser.browser_submission import _PHASE_PRIORITY

    if not (fact["kind"] == "profile" and fact["stage"] == "profile"
            and fact["endpoint_kind"] == "profile_submit" and fact["http_method"] == "POST"):
        return False
    prior = set(authorization.get("prior_submission_ids") or [])
    if any(item.get("submission_id") not in prior for item in unresolved_items):
        return False
    history: dict[str, list] = {}
    for item in facts:
        if isinstance(item, dict):
            history.setdefault(str(item.get("submission_id") or ""), []).append(item)
    for items in history.values():
        latest = max(items, key=lambda item: _PHASE_PRIORITY.get(item.get("phase"), 0))
        if latest.get("kind") == "profile" and latest.get("phase") not in {"prepared", "not_dispatched", "rejected"}:
            return False
    for items in history.values():
        latest = max(items, key=lambda item: _PHASE_PRIORITY.get(item.get("phase"), 0))
        if not (
            latest.get("run_id") == run_id and latest.get("kind") == "resume_login"
            and latest.get("stage") in {"login_password", "email_otp"}
            and latest.get("phase") == "confirmed" and latest.get("result") == "success"
        ):
            continue
        if (any(item.get("phase") == "request_observed" for item in items)
                and any(item.get("phase") == "response_observed"
                        and type(item.get("http_status")) is int and 200 <= item["http_status"] < 300
                        for item in items)
                and not any(type(item.get("http_status")) is int and item["http_status"] >= 300 for item in items)):
            return True
    return False


def authorize_route_resume(
    attempt_id: int, *, email: str, run_id: int, execution_id: str,
    previous_route_no: int, route_attempt_no: int,
) -> bool:
    """新线路只授权当前执行用原候选登录；旧提交事实不被替换或追认。"""
    if (type(previous_route_no) is not int or type(route_attempt_no) is not int
            or previous_route_no < 1 or route_attempt_no != previous_route_no + 1):
        raise ValueError("恢复授权必须绑定紧接原线路的新线路")
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = _row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        _require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        cur.execute(f"SELECT action_type, status FROM {_table('registration_runs')} WHERE id=%s", (int(run_id),))
        run = _row(cur.fetchone()) or {}
        if run.get("action_type") not in {"registration", "registration_resume"} or run.get("status") != "running":
            raise ValueError("换线恢复只允许当前运行的注册执行")
        private = dict(_decode(raw.get("private_context")) or {})
        password = private.get("password")
        has_candidate = isinstance(password, str) and bool(password)
        from core.auth.browser.browser_submission import _PHASE_PRIORITY, unresolved_submission_ids
        submission_facts = private.get("submission_facts") or []
        unresolved = unresolved_submission_ids(submission_facts)
        effective: dict[str, dict] = {}
        for item in submission_facts:
            if not isinstance(item, dict):
                continue
            identifier = str(item.get("submission_id") or "")
            prior_fact = effective.get(identifier, {})
            if _PHASE_PRIORITY.get(item.get("phase"), 0) >= _PHASE_PRIORITY.get(prior_fact.get("phase"), -1):
                effective[identifier] = item
        # prepared 只证明本地候选已保存；必须同时确认从未派发身份写入，
        # 避免仅凭密码字段把前置换线当作原账号登录，或把旧未知写入降级。
        prepared_preauth = bool(
            has_candidate and private.get("password_state") == "prepared"
            and attempt.get("checkpoint") in {"created", "email_claimed", "auth_started", "failed"}
            and not attempt.get("account_id")
            and not any(
                (item.get("kind") in {"password", "otp", "profile"} or item.get("endpoint_kind") in {
                    "password_submit", "profile_submit", "otp_submit", "otp_resend",
                }) and item.get("phase") not in {"prepared", "not_dispatched"}
                for item in effective.values()
            )
        )
        unresolved_items = [
            item for item in private.get("submission_facts") or []
            if item.get("submission_id") in unresolved
            and str(item.get("run_id") or "") == str(int(run_id))
        ]
        if not has_candidate and (
            not unresolved_items or any(item.get("kind") != "email" or item.get("stage") not in {
                "nextauth", "submit_email",
            } for item in unresolved_items)
        ):
            return False
        prior = private.get("route_resume_authorization") or {}
        if (prior.get("run_id") == int(run_id)
                and int(prior.get("route_attempt_no") or 0) > route_attempt_no):
            raise ValueError("旧线路不能覆盖新的恢复授权")
        private["route_resume_authorization"] = {
            "run_id": int(run_id), "execution_id": str(execution_id),
            "previous_route_no": previous_route_no, "route_attempt_no": route_attempt_no,
            "mode": "identity_login" if has_candidate and not prepared_preauth else "preauth",
            "candidate_digest": hashlib.sha256(password.encode()).hexdigest() if has_candidate else "",
            "prior_submission_ids": sorted(unresolved),
        }
        cur.execute(f"UPDATE {_table('registration_attempts')} SET private_context=%s::jsonb, updated_at=%s WHERE id=%s",
                    (json.dumps(private, ensure_ascii=False), _now(), int(attempt_id)))
        _insert_event(
            cur, attempt_id=int(attempt_id), run_id=int(run_id), job_id=attempt.get("job_id"),
            checkpoint=str(attempt.get("checkpoint") or "created"), event_type="route_resume_authorized",
            level="INFO", message="新线路已授权原身份登录，保留原始未决提交",
            detail={"previous_route_no": previous_route_no, "route_attempt_no": route_attempt_no},
            execution_id=execution_id, event_uuid=None,
        )
        return True


def record_submission_fact(
    attempt_id: int,
    *,
    submission_id: str,
    kind: str,
    stage: str,
    phase: str,
    run_id: int | None = None,
    execution_id: str | None = None,
    job_id: int | None = None,
    endpoint_kind: str = "unknown",
    http_method: str = "",
    http_status: int | None = None,
    result: str = "",
    error_type: str = "",
    duration_ms: int | None = None,
    replacement_submission_id: str = "",
) -> dict:
    """追加浏览器提交事实并建立当前 Run 的 dispatch 围栏。

    该接口只接受白名单元数据。``private_context`` 是已有的私有恢复列，因而
    不新增主存储 schema；公开事件仅携带同一白名单，绝不写入请求体、Token、
    Cookie、密码或 OTP。旧 Run 的未决事实保留作审计，但不阻止新的重试 Run 派发。
    """
    from core.auth.browser.browser_submission import _PHASE_PRIORITY, fact_from_mapping, unresolved_submission_ids

    fact = fact_from_mapping({
        "submission_id": submission_id, "kind": kind, "stage": stage, "phase": phase,
        "endpoint_kind": endpoint_kind, "http_method": http_method, "http_status": http_status,
        "result": result, "error_type": error_type, "duration_ms": duration_ms,
        "replacement_submission_id": replacement_submission_id,
    })
    if fact["phase"] == "superseded" and fact["error_type"] == "saved_password_relogin":
        raise ValueError("已保存密码重登录替代必须使用专用校验入口")
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        raw = cur.fetchone()
        attempt = _row(raw)
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        email = str(attempt.get("email_snapshot") or attempt.get("email") or "").strip()
        _require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        private = dict(_decode(raw.get("private_context")) or {})
        facts = private.get("submission_facts")
        facts = list(facts) if isinstance(facts, list) else []
        route_authorization = private.get("route_resume_authorization") or {}
        password = private.get("password")
        if (
            route_authorization.get("mode") == "preauth"
            and route_authorization.get("run_id") == run_id
            and route_authorization.get("execution_id") == execution_id
            and not route_authorization.get("candidate_digest")
            and isinstance(password, str) and password
            and _route_preauth_email_confirmed(route_authorization, facts, run_id=run_id)
        ):
            # 原来无候选的认证链确认后可首次生成候选；在本次事务绑定摘要，
            # 后续派发仍核对同一候选，不能把有候选时的摘要保护变成通配许可。
            route_authorization = {**route_authorization,
                                   "candidate_digest": hashlib.sha256(password.encode()).hexdigest()}
            private["route_resume_authorization"] = route_authorization
        key = (fact["submission_id"], fact["phase"])
        # 每个 Run 内的未决动作仍阻止本 Run 重复派发；旧 Run 的未知结果保留记录，
        # 但显式重试会创建新 Run，因此不作为新 Run 的派发门槛。
        if fact["phase"] == "dispatch_intent":
            unresolved = unresolved_submission_ids(facts)
            unresolved_items = [
                item for item in facts
                if isinstance(item, dict)
                and item.get("submission_id") in unresolved
                and item.get("submission_id") != fact["submission_id"]
                and (
                    (run_id is None and item.get("run_id") is None)
                    or (
                        run_id is not None
                        and str(item.get("run_id") or "") == str(int(run_id))
                    )
                )
            ]
            explicit_resume_run = False
            if run_id is not None:
                cur.execute(
                    f"SELECT attempt_id, status, action_type, execution_id FROM {_table('registration_runs')} WHERE id=%s",
                    (int(run_id),),
                )
                run_row = _row(cur.fetchone()) or {}
                explicit_resume_run = bool(
                    run_row.get("attempt_id") == int(attempt_id)
                    and str(run_row.get("action_type") or "") == "registration_resume"
                    and str(run_row.get("status") or "") in {"queued", "running"}
                    and (execution_id is None or str(run_row.get("execution_id") or "") == str(execution_id))
                )
            route_resume = _route_resume_authorized(private, run_id=run_id, execution_id=execution_id)
            preauth_authorized = _route_preauth_authorized(private, run_id=run_id, execution_id=execution_id)
            route_preauth = private.get("route_resume_authorization") or {}
            same_route_authorization = (
                route_preauth.get("run_id") == run_id
                and route_preauth.get("execution_id") == execution_id
            )
            prior_ids = set(route_preauth.get("prior_submission_ids") or []) if same_route_authorization else set()
            # 新认证链确认之后只豁免已绑定的旧前置请求；旧 unknown 仍留在历史。
            preauth_continued = (
                preauth_authorized
                and _route_preauth_email_confirmed(route_preauth, facts, run_id=run_id)
            )
            if preauth_continued:
                unresolved_items = [item for item in unresolved_items if item.get("submission_id") not in prior_ids]
            preauth_allowed = bool(
                preauth_authorized
                and fact["kind"] == "email" and fact["stage"] in {"nextauth", "submit_email"}
                and fact["endpoint_kind"] in {"email_submit", "nextauth_csrf", "nextauth_signin"}
                and all(item.get("kind") == "email" and item.get("stage") in {"nextauth", "submit_email"}
                        and item.get("submission_id") in prior_ids for item in unresolved_items)
            )
            resume_login = (
                fact["kind"] == "resume_login"
                and (explicit_resume_run or route_resume)
                and fact["stage"] in {
                    "submit_email", "nextauth", "login_password", "password_create", "email_otp", "otp_resend",
                }
                and (explicit_resume_run or fact["stage"] != "password_create")
                and (explicit_resume_run or all(item.get("submission_id") in prior_ids for item in unresolved_items))
                and bool((attempt.get("data") or {}).get("has_password"))
                and bool(private.get("password"))
                and str(attempt.get("checkpoint") or "") in {
                    "password_request_started", "password_confirmed", "otp_started",
                    "otp_confirmed", "account_request_started", "account_confirmed",
                    "token_obtained", "postprocessing", "manual_reconcile", "failed",
                }
            )
            profile_completion = route_resume and _route_first_profile_allowed(
                fact, facts, unresolved_items, route_preauth, run_id=run_id,
            )
            # 只有 registration_resume Run 可以用 resume_login 标记登录请求。
            # 普通注册重跑使用自己的初始注册流程，不能伪装成登录续跑。
            if fact["kind"] == "resume_login" and not (explicit_resume_run or route_resume):
                raise ValueError("resume_login 提交必须使用显式 registration_resume Run")
            # 同一 Run 中 OTP 重发结果未知时，不允许再次点击重发。
            if resume_login and fact["stage"] == "otp_resend" and any(
                str(item.get("stage") or "") == "otp_resend" for item in unresolved_items
            ):
                resume_login = False
            if unresolved_items and not (resume_login or preauth_allowed or profile_completion):
                raise ValueError("当前 Run 仍有未决浏览器提交，拒绝重复派发请求")
        if not any((item.get("submission_id"), item.get("phase")) == key for item in facts if isinstance(item, dict)):
            stored_fact = dict(fact)
            if run_id is not None:
                stored_fact["run_id"] = int(run_id)
            facts.append(stored_fact)
        route_authorization = private.get("route_resume_authorization") or {}
        if (fact["phase"] == "confirmed" and fact["kind"] == "email"
                and fact["stage"] == "submit_email" and fact["result"] == "success"
                and route_authorization.get("mode") == "preauth"
                and route_authorization.get("run_id") == run_id
                and route_authorization.get("execution_id") == execution_id
                and fact["submission_id"] not in set(route_authorization.get("prior_submission_ids") or [])
                and any(item.get("submission_id") == fact["submission_id"]
                        and item.get("phase") == "dispatch_intent" for item in facts)):
            route_authorization["confirmed_email_submission_id"] = fact["submission_id"]
            private["route_resume_authorization"] = route_authorization
        # 只保留最近事实，避免一个 Attempt 的浏览器恢复历史无限增长；每个仍未收口的
        # submission 继续保留最高阶段，方便后续核对其跨 Run 的完整历史。
        recent_facts = facts[-128:]
        unresolved = unresolved_submission_ids(facts)
        required: dict[tuple[str, str], dict] = {}
        for index, item in enumerate(facts):
            if not isinstance(item, dict) or item.get("submission_id") not in unresolved:
                continue
            item_key = (str(item.get("submission_id") or ""), str(item.get("phase") or ""))
            rank = (_PHASE_PRIORITY.get(item_key[1], 0), index)
            previous = required.get((item_key[0], ""))
            previous_rank = previous.get("_rank", (-1, -1)) if previous else (-1, -1)
            if rank >= previous_rank:
                required[(item_key[0], "")] = {"_fact": item, "_rank": rank}
        preserved = [entry["_fact"] for entry in required.values()]
        preserved_keys = {(item.get("submission_id"), item.get("phase")) for item in preserved}
        private["submission_facts"] = preserved + [
            item for item in recent_facts
            if isinstance(item, dict) and (item.get("submission_id"), item.get("phase")) not in preserved_keys
        ]
        data = dict(attempt.get("data") or {})
        # CDP response/request 事件可能晚于页面 confirmed 抵达；同一提交只能
        # 向更高阶段推进，不能让 UI 投影回退到 request_observed。
        same_submission = [
            item for item in facts
            if isinstance(item, dict) and item.get("submission_id") == fact["submission_id"]
        ]
        effective = max(
            same_submission,
            key=lambda item: _PHASE_PRIORITY.get(str(item.get("phase") or ""), 0),
            default=fact,
        )
        data["last_submission_phase"] = effective["phase"]
        data["last_submission_kind"] = effective["kind"]
        cur.execute(
            f"UPDATE {_table('registration_attempts')} SET private_context=%s::jsonb, data=%s::jsonb, updated_at=%s WHERE id=%s",
            (json.dumps(private, ensure_ascii=False), json.dumps(data, ensure_ascii=False), _now(), int(attempt_id)),
        )
        _insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id,
            checkpoint=str(attempt.get("checkpoint") or "created"), event_type="auth_submission_fact",
            level="INFO" if fact["phase"] not in {"unknown", "rejected"} else "WARNING",
            message=f"浏览器认证提交事实：{fact['kind']} {fact['phase']}", detail=fact,
            execution_id=execution_id, event_uuid=str(uuid.uuid5(
                uuid.NAMESPACE_URL, f"turb-auth-submission:{attempt_id}:{fact['submission_id']}:{fact['phase']}"
            )),
        )
        return fact


def supersede_saved_password_login_submission(
    attempt_id: int, *, submission_id: str, replacement_submission_id: str,
    email: str, password: str, run_id: int, execution_id: str, job_id: int | None = None,
) -> dict:
    """已确认的同身份重登录替代受控刷新前的未知登录，保留原始未知历史。"""
    if not submission_id or not replacement_submission_id or submission_id == replacement_submission_id:
        raise ValueError("已保存密码重登录必须关联两个不同提交")
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        attempt = cur.fetchone()
        if attempt is None:
            raise LookupError("注册 Attempt 不存在")
        return _complete_saved_password_login_submission(
            cur, attempt=attempt, submission_id=submission_id, replacement_submission_id=replacement_submission_id,
            email=email, password=password, run_id=run_id, execution_id=execution_id, job_id=job_id,
        )


def _complete_saved_password_login_submission(
    cur, *, attempt: dict, submission_id: str | None, replacement_submission_id: str,
    email: str, password: str, run_id: int, execution_id: str, job_id: int | None,
    require_network: bool = False,
) -> dict:
    """复用调用者持有的 Attempt 锁与事务；候选换密不能另开收口事务。"""
    from core.auth.browser.browser_submission import _PHASE_PRIORITY, fact_from_mapping

    if not replacement_submission_id or submission_id == replacement_submission_id:
        raise ValueError("已保存密码重登录必须关联两个不同提交")
    _require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
    cur.execute(f"SELECT action_type, job_id FROM {_table('registration_runs')} WHERE id=%s", (int(run_id),))
    run = _row(cur.fetchone()) or {}
    private = dict(_decode(attempt.get("private_context")) or {})
    if (run.get("action_type") != "registration_resume"
            and not _route_resume_authorized(private, run_id=run_id, execution_id=execution_id)) or run.get("job_id") != job_id:
        raise ValueError("已保存密码重登录必须使用原任务的显式续跑")
    if not password or private.get("password") != password:
        raise ValueError("已保存密码重登录的原密码不匹配")
    facts = list(private.get("submission_facts") or [])
    pair = []
    for identifier in (submission_id, replacement_submission_id) if submission_id else (replacement_submission_id,):
        history = [item for item in facts if isinstance(item, dict) and item.get("submission_id") == identifier]
        if not history or not all(
            item.get("kind") == "resume_login" and item.get("stage") == "login_password"
            and item.get("endpoint_kind") == "password_submit" and item.get("http_method") == "POST"
            and item.get("run_id") == int(run_id) for item in history
        ) or not any(item.get("phase") == "dispatch_intent" for item in history):
            raise ValueError("已保存密码重登录的同 Run 原提交不匹配")
        pair.append(max(history, key=lambda item: _PHASE_PRIORITY.get(item.get("phase"), 0)))
        if require_network and identifier == replacement_submission_id:
            responses = [item for item in history if item.get("phase") == "response_observed"]
            # DOM confirmed 可能先于 CDP 响应落库，不能只读取最高阶段的 HTTP 状态。
            if (not any(item.get("phase") == "request_observed" for item in history)
                    or not responses or not all(type(item.get("http_status")) is int
                                               and 200 <= item["http_status"] < 300 for item in responses)
                    or any(type(item.get("http_status")) is int and not 200 <= item["http_status"] < 300
                           for item in history)):
                raise ValueError("候选登录缺少同提交成功网络事实")
    new = pair[-1]
    if new.get("phase") != "confirmed" or new.get("result") != "success":
        raise ValueError("替代登录尚未确认成功")
    if not submission_id:
        return new
    old = pair[0]
    # 已绑定的迟到响应可以先于本事务收口旧动作，保留该真实终态即可。
    if old.get("phase") in {"confirmed", "rejected", "not_dispatched"}:
        return old
    if old.get("phase") == "superseded":
        if (old.get("replacement_submission_id") == replacement_submission_id
                and old.get("error_type") == "saved_password_relogin" and old.get("result") == "unknown"):
            return old
        raise ValueError("原登录已被其他提交替代")
    if old.get("phase") != "unknown":
        raise ValueError("原登录并非未知提交")
    fact = fact_from_mapping({**old, "phase": "superseded", "result": "unknown",
                              "error_type": "saved_password_relogin",
                              "replacement_submission_id": replacement_submission_id})
    private["submission_facts"] = [*facts, {**fact, "run_id": int(run_id)}]
    attempt_id = int(attempt["id"])
    cur.execute(f"UPDATE {_table('registration_attempts')} SET private_context=%s::jsonb, updated_at=%s WHERE id=%s",
                (json.dumps(private, ensure_ascii=False), _now(), attempt_id))
    _insert_event(cur, attempt_id=attempt_id, run_id=run_id, job_id=job_id,
                  checkpoint=str(attempt.get("checkpoint") or "created"), event_type="auth_submission_fact",
                  level="INFO", message="已保存密码重登录已确认，原未知登录由新提交替代", detail=fact,
                  execution_id=execution_id, event_uuid=str(uuid.uuid5(
                      uuid.NAMESPACE_URL, f"turb-auth-submission:{attempt_id}:{submission_id}:superseded")))
    # 候选确认随后还要更新同一 Attempt 的密码，复用快照时保留刚追加的收口事实。
    attempt["private_context"] = private
    return fact


def save_totp_checkpoint(attempt_id: int, *, email: str, secret: str, confirmed: bool,
                         run_id: int, execution_id: str) -> None:
    """激活前保存待确认密钥；只有激活响应成功才更新启用凭据。"""
    if not str(secret or "").strip():
        raise ValueError("2FA 检查点缺少密钥")
    init()
    record_store.init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        attempt = _row(cur.fetchone())
        if not attempt:
            raise LookupError("注册 Attempt 不存在")
        _require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        pool = (record_store.get_row_by(record_store.OUTLOOK_POOL, "email", email, conn=conn, lower=True, for_update=True)
                if confirmed else None)
        record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
        account = record_store.get_row_by(record_store.ACCOUNTS, "email", email, conn=conn, lower=True, for_update=True)
        if not account or int(account["id"]) != int(attempt.get("account_id") or 0):
            raise ValueError("2FA 检查点原账号不匹配")
        extra = dict(_decode(account.get("extra_json")) or {})
        changes = {}
        if confirmed:
            pending = str(extra.get("totp_pending_secret") or "")
            if pending and pending != secret:
                raise ValueError("2FA 确认密钥与待确认密钥不匹配")
            extra.pop("totp_pending_secret", None)
            extra.pop("totp_setup_pending", None)
            extra["twofa"] = {"status": "success", "message": "协议 2FA 已启用"}
            changes["totp_secret"] = secret
        else:
            extra["totp_pending_secret"] = secret
            extra["totp_setup_pending"] = True
            extra["twofa"] = {"status": "pending", "message": "2FA 密钥已保存，激活结果待确认"}
        changes["extra_json"] = json.dumps(extra, ensure_ascii=False)
        record_store.patch_row(record_store.ACCOUNTS, int(account["id"]), changes, conn=conn)
        if confirmed:
            if pool:
                record_store.patch_row(record_store.OUTLOOK_POOL, int(pool["id"]), {"totp_secret": secret}, conn=conn)


def persist_core_account(
    attempt_id: int,
    *,
    access_token: str,
    account: dict | None = None,
    run_id: int | None = None,
    job_id: int | None = None,
    execution_id: str | None = None,
) -> dict:
    """Persist the core account immediately after Token acquisition, atomically."""
    token = str(access_token or "").strip()
    if not token:
        raise ValueError("核心账号落库需要 access_token")
    init()
    payload = dict(account or {})
    for key in list(payload):
        if key == "email_invalid" or key.startswith("email_invalid_"):
            payload.pop(key)
    if isinstance(payload.get("chatgpt_session"), dict):
        payload["chatgpt_session"] = json.dumps(
            payload["chatgpt_session"], ensure_ascii=False,
        )
    with _connect() as conn, conn.cursor() as cur:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        cur.execute(f"SELECT * FROM {_table('registration_attempts')} WHERE id=%s FOR UPDATE", (int(attempt_id),))
        attempt = _row(cur.fetchone())
        if attempt is None:
            raise LookupError(f"注册 Attempt 不存在: {attempt_id}")
        current_checkpoint = str(attempt.get("checkpoint") or "created")
        if current_checkpoint not in CHECKPOINT_RANK:
            current_checkpoint = "created"
        recovering_terminal = current_checkpoint in {"manual_reconcile", "failed"}
        if CHECKPOINT_RANK[current_checkpoint] > CHECKPOINT_RANK["core_persisted"] and not recovering_terminal:
            raise ValueError(f"核心账号落库不能倒退已完成的 checkpoint: {current_checkpoint}")
        email = str(payload.get("email") or attempt.get("email") or attempt.get("email_snapshot") or "").strip()
        if not email:
            raise ValueError("核心账号落库需要 email")
        if execution_id is not None or run_id is not None:
            _require_current_execution(cur, attempt, run_id=run_id, execution_id=execution_id, email=email)
        payload["email"] = email
        payload["access_token"] = token
        record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
        account_id = payload.get("id") or attempt.get("account_id")
        if recovering_terminal:
            # 失败终态不是已完成注册的证据。仅允许当前续跑以原身份拿到 Token
            # 后确认成功；普通进度上报仍不能倒退或清除历史失败断点。
            expected_email = str(attempt.get("email_snapshot") or attempt.get("email") or "").strip().casefold()
            private = get_private_resume_context(int(attempt_id), email=email)
            private_resume = bool(not attempt.get("account_id") and private.get("password"))
            if (attempt.get("target_status") == "deactivated" or not expected_email
                    or email.casefold() != expected_email
                    or (attempt.get("email") and str(attempt["email"]).strip().casefold() != expected_email)
                    or (not private_resume and (not attempt.get("account_id") or str(account_id) != str(attempt["account_id"])))):
                raise ValueError("失败续跑的原账号或邮箱不匹配，不能确认注册成功")
            current_execution = str(execution_id or "").strip()
            if not current_execution or run_id is None:
                raise ValueError("失败续跑确认成功需要当前执行实例")
            cur.execute(f"SELECT * FROM {_table('registration_runs')} WHERE id=%s", (int(run_id),))
            run = _row(cur.fetchone()) or {}
            if (run.get("attempt_id") != int(attempt_id) or run.get("status") != "running"
                    or run.get("action_type") not in ({"registration", "registration_resume"} if private_resume else {"registration_resume"})
                    or run.get("execution_id") != current_execution
                    or (job_id is not None and run.get("job_id") != int(job_id))
                    or (attempt.get("active_execution_id") and attempt["active_execution_id"] != current_execution)):
                raise ValueError("失败续跑执行实例已变化，不能覆盖注册断点")
        if account_id is not None:
            cur.execute(
                f"SELECT * FROM {postgres_store.qualified(record_store.ACCOUNTS.name)} WHERE id=%s",
                (int(account_id),),
            )
            existing = cur.fetchone()
            if recovering_terminal:
                saved_account = record_store.merge_row(record_store.ACCOUNTS, existing) or {}
                if (str(saved_account.get("email") or "").strip().casefold() != expected_email
                        or saved_account.get("deactivated") is True
                        or any(str(saved_account.get(key) or "").lower() == "deactivated"
                               for key in ("account_status", "codex_status", "codex_credential_state"))):
                    raise ValueError("原账号缺失、邮箱不匹配或已停用，不能确认注册成功")
            if existing is None:
                payload["id"] = int(account_id)
                payload.update(facts_for_address(email, source=str(payload.get("email_source") or ""), conn=conn))
                account_id = record_store.insert_row(record_store.ACCOUNTS, payload, conn=conn)
            else:
                if "extra_json" in payload:
                    current_account = record_store.merge_row(record_store.ACCOUNTS, existing) or {}
                    previous_extra = dict(_decode(current_account.get("extra_json")) or {})
                    previous_extra.update(dict(_decode(payload["extra_json"]) or {}))
                    payload["extra_json"] = json.dumps(previous_extra, ensure_ascii=False)
                record_store.patch_row(record_store.ACCOUNTS, int(account_id), payload, conn=conn)
        else:
            existing = record_store.get_row_by(record_store.ACCOUNTS, "email", email, conn=conn, lower=True, for_update=True)
            if existing is None:
                payload.update(facts_for_address(email, source=str(payload.get("email_source") or ""), conn=conn))
                account_id = record_store.upsert_row_by(record_store.ACCOUNTS, "email", payload, conn=conn)
            else:
                account_id = int(existing["id"])
                record_store.patch_row(record_store.ACCOUNTS, account_id, payload, conn=conn)
        now = _now()
        cur.execute(
            f"""
            UPDATE {_table('registration_attempts')}
            SET account_id=%s, checkpoint='core_persisted', local_account_state='persisted',
                remote_account_state='confirmed', remote_identity_state='confirmed',
                target_status='account_available', updated_at=%s, heartbeat_at=%s,
                completed_at=NULL, terminal_at=NULL,
                active_execution_id=COALESCE(%s, active_execution_id)
            WHERE id=%s
            """,
            (int(account_id), now, now, str(execution_id or "").strip() or None, int(attempt_id)),
        )
        _insert_event(
            cur, attempt_id=int(attempt_id), run_id=run_id, job_id=job_id, checkpoint="core_persisted",
            event_type="core_persisted", level="INFO", message="Token 后核心账号已落库",
            detail={"account_id": int(account_id), "email": email,
                    **({"recovered_checkpoint": current_checkpoint} if recovering_terminal else {})},
            execution_id=execution_id, event_uuid=None,
        )
        if job_id is not None:
            cur.execute(f"UPDATE {_table('registration_jobs')} SET account_id=%s, attempt_id=%s WHERE id=%s", (int(account_id), int(attempt_id), int(job_id)))
        cur.execute(
            f"SELECT * FROM {postgres_store.qualified(record_store.ACCOUNTS.name)} WHERE id=%s",
            (int(account_id),),
        )
        saved = record_store.merge_row(record_store.ACCOUNTS, cur.fetchone())
        return {"attempt": _attempt_from_cursor(cur, int(attempt_id)), "account": saved, "account_id": int(account_id)}


def events(attempt_id: int, *, limit: int = 200) -> list[dict]:
    init()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {_table('registration_events')} WHERE attempt_id=%s ORDER BY id LIMIT %s",
            (int(attempt_id), max(1, int(limit))),
        )
        return [_row(item) for item in cur.fetchall()]


list_events = events
mark_checkpoint = advance_checkpoint
record_checkpoint = advance_checkpoint
persist_account_core = persist_core_account


def _legacy_run_status(value: Any) -> str:
    status = str(value or "failed").strip().lower()
    if status == "pending":
        return "queued"
    if status == "stopping":
        return "interrupted"
    if status in RUN_STATUSES:
        return status
    return "interrupted"


def backfill(*, apply: bool = True) -> dict[str, int | bool]:
    """Backfill one Attempt and one Run per historical registration job, idempotently."""
    if not apply:
        with _connect() as conn, conn.cursor() as cur:
            jobs = attempts = 0
            if _table_exists(cur, "registration_jobs"):
                table = _table("registration_jobs")
                cur.execute(
                    "SELECT 1 FROM pg_attribute WHERE attrelid=%s::regclass "
                    "AND attname='root_job_id' AND NOT attisdropped", (table,),
                )
                root = "COALESCE(root_job_id, id)" if cur.fetchone() else "id"
                cur.execute(f"SELECT count(*) AS jobs, count(DISTINCT {root}) AS attempts FROM {table}")
                counts = cur.fetchone()
                jobs, attempts = counts["jobs"], counts["attempts"]
        return {"jobs": jobs, "attempts": attempts, "runs": jobs,
                "legacy_checkpoint_migrated": 0, "applied": False}
    init()
    migrated_checkpoints = _LAST_LEGACY_CHECKPOINT_MIGRATED
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {_table('registration_jobs')} ORDER BY id")
        jobs = [_row(item) for item in cur.fetchall()]
    created_attempts = 0
    created_runs = 0
    for job in jobs:
        job_id = int(job["id"])
        before = get_attempt_by_job(job_id)
        attempt = ensure_attempt_for_job(job_id)
        if before is None:
            created_attempts += 1
        runs_before = list_runs(int(attempt["id"]), limit=10000)
        start_run(
            int(attempt["id"]),
            job_id=job_id,
            action_type=str(job.get("job_type") or "registration"),
            execution_id=job.get("execution_id"),
            worker_pid=job.get("worker_pid"),
            initial_status=_legacy_run_status(job.get("status")),
            started_at=job.get("started_at"),
            completed_at=job.get("completed_at"),
            error_code="legacy_job_error" if job.get("error_message") else None,
            error_message=job.get("error_message"),
            data={"legacy_job_status": str(job.get("status") or "")},
            historical=True,
        )
        if len(list_runs(int(attempt["id"]), limit=10000)) > len(runs_before):
            created_runs += 1
    return {
        "jobs": len(jobs), "attempts": created_attempts, "runs": created_runs,
        "legacy_checkpoint_migrated": migrated_checkpoints, "applied": True,
    }


def verify() -> dict[str, Any]:
    """Read the installed migration version and verify its persisted facts."""
    with _connect() as conn, conn.cursor() as cur:
        if not _migration_completed(cur):
            return {"ok": False, "checks": {"schema_version_missing": 1}}
        queries = {
            "registration_jobs": f"SELECT COUNT(*) AS n FROM {_table('registration_jobs')}",
            "jobs_without_attempt": f"SELECT COUNT(*) AS n FROM {_table('registration_jobs')} WHERE attempt_id IS NULL",
            "orphan_runs": f"SELECT COUNT(*) AS n FROM {_table('registration_runs')} r LEFT JOIN {_table('registration_attempts')} a ON a.id=r.attempt_id WHERE a.id IS NULL",
            "orphan_events": f"SELECT COUNT(*) AS n FROM {_table('registration_events')} e LEFT JOIN {_table('registration_attempts')} a ON a.id=e.attempt_id WHERE a.id IS NULL",
            "invalid_checkpoints": f"SELECT COUNT(*) AS n FROM {_table('registration_attempts')} WHERE checkpoint NOT IN ({','.join(repr(item) for item in CHECKPOINTS)})",
            "legacy_registered_checkpoints": f"SELECT COUNT(*) AS n FROM {_table('registration_attempts')} WHERE checkpoint='registered'",
            "invalid_remote_identity_states": f"SELECT COUNT(*) AS n FROM {_table('registration_attempts')} WHERE remote_identity_state NOT IN ({','.join(repr(item) for item in REMOTE_STATES)})",
            "invalid_remote_account_states": f"SELECT COUNT(*) AS n FROM {_table('registration_attempts')} WHERE remote_account_state NOT IN ({','.join(repr(item) for item in REMOTE_STATES)})",
            "invalid_local_account_states": f"SELECT COUNT(*) AS n FROM {_table('registration_attempts')} WHERE local_account_state NOT IN ({','.join(repr(item) for item in LOCAL_ACCOUNT_STATES)})",
            "duplicate_active_runs": f"SELECT COUNT(*) AS n FROM (SELECT attempt_id FROM {_table('registration_runs')} WHERE status IN ('queued','running') GROUP BY attempt_id HAVING COUNT(*)>1) x",
            "terminal_jobs_with_active_run": f"SELECT COUNT(*) AS n FROM {_table('registration_jobs')} j JOIN {_table('registration_runs')} r ON r.job_id=j.id WHERE LOWER(COALESCE(j.status,'')) IN ('success','partial_success','failed','stopped','cancelled','interrupted','deactivated','unsupported','attention_required') AND r.status IN ('queued','running')",
            "jobs_without_run": f"SELECT COUNT(*) AS n FROM {_table('registration_jobs')} j LEFT JOIN {_table('registration_runs')} r ON r.job_id=j.id WHERE r.id IS NULL",
        }
        checks: dict[str, int] = {}
        for key, sql in queries.items():
            cur.execute(sql)
            checks[key] = int(cur.fetchone()["n"])
    checks["mapped_jobs"] = checks["registration_jobs"] - checks["jobs_without_run"]
    ok = all(value == 0 for key, value in checks.items() if key not in {"registration_jobs", "mapped_jobs"})
    return {"ok": ok, "checks": checks}


__all__ = [
    "CHECKPOINTS", "CHECKPOINT_RANK", "LEGACY_CHECKPOINT_MAP", "REMOTE_STATES", "LOCAL_ACCOUNT_STATES", "RUN_STATUSES",
    "init", "reset_ready", "create_attempt", "ensure_attempt_for_job", "get_attempt", "get_attempt_by_job", "get_attempts_for_root_jobs",
    "list_attempts", "advance_checkpoint", "mark_request_unknown", "mark_manual_reconcile", "start_run",
    "retry_run", "list_runs", "get_run", "finish_run", "persist_core_account", "record_submission_fact", "events", "list_events",
    "mark_checkpoint", "record_checkpoint", "persist_account_core", "recover_interrupted_runs",
    "backfill", "verify",
]
