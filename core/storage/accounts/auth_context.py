"""操作 Run 的私有认证上下文、会话和历史 Roxy Profile 读取。"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from core.storage import postgres as postgres_store
from core.storage.accounts.auth_schema import (
    AccountAuthStorageError,
    _CONTEXT_TABLE,
    _raw_context_enabled,
    init_context,
)

logger = logging.getLogger('core.storage.account_auth')
_SESSION_IDENTIFIER_FIELDS = frozenset({
    "sentinel_sid",
    "oai_session_id",
    "auth_session_logging_id",
    "datadog_trace_id",
    "datadog_parent_id",
    "react_listening_key",
    "react_container_key",
    "react_resources_key",
    "roxy_debugger_address",
    "roxy_webdriver_url",
    "roxy_ws_endpoint",
    "roxy_browser_instance_id",
})
_PROXY_CONTEXT_FIELDS = frozenset({
    "provider", "mode", "region", "endpoint", "exit_ip", "acquired_at",
    "expires_at", "recent_until", "rotation_no",
})


def _clean_allowlist(values: dict | None, allowed: frozenset[str]) -> dict[str, Any]:
    """Keep only explicitly classified JSON values; unknown keys are discarded."""
    if not isinstance(values, dict):
        return {}
    clean: dict[str, Any] = {}
    for key, value in values.items():
        name = str(key)
        if name not in allowed or value is None:
            continue
        if isinstance(value, (str, int, float, bool)):
            clean[name] = str(value)[:500] if isinstance(value, str) else value
    return clean


def operation_run_id_for_account_action_task(task_id: int | None) -> int | None:
    """Resolve the projected operation run for one legacy account task."""
    if not task_id or not _raw_context_enabled():
        return None
    init_context()
    from psycopg.rows import dict_row

    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id FROM {postgres_store.qualified('operation_runs')} "
            "WHERE source_system = 'account_action_tasks' AND source_id = %s "
            "ORDER BY id DESC LIMIT 1",
            (str(int(task_id)),),
        )
        row = cur.fetchone()
    return int(row["id"]) if row else None


def create_auth_run_context(
    *,
    operation_run_id: int,
    context_no: int | None = None,
    parent_context_id: int | None = None,
    account_id: int | None = None,
    action: str,
    driver: str,
    auth_method: str | None = None,
    route_attempt_no: int | None = None,
    session_no: int = 1,
    protocol_identity_id: int | None = None,
    protocol_profile_ref: str | None = None,
    device_id: str | None = None,
    session_identifiers: dict | None = None,
    proxy_lease_id: str | None = None,
    proxy_url: str | None = None,
    proxy_context: dict | None = None,
    roxy_profile_id: str | None = None,
) -> int | None:
    """Create one private context row; disabled mode is a strict no-op.

    When ``context_no`` is omitted, the operation run row is locked before the
    sequence is allocated.  This keeps allocation safe for a resumed run without
    relying on an unprotected ``MAX(context_no)`` race.
    """
    if not _raw_context_enabled():
        return None
    init_context()
    from psycopg.rows import dict_row

    from config import account as account_config

    retention_days = int(getattr(account_config, "ACCOUNT_AUTH_RAW_CONTEXT_RETENTION_DAYS", 30) or 0)
    expires_at = (
        datetime.now(timezone.utc) + timedelta(days=retention_days)
        if retention_days > 0 else None
    )
    identifiers = _clean_allowlist(session_identifiers, _SESSION_IDENTIFIER_FIELDS)
    route_context = _clean_allowlist(proxy_context, _PROXY_CONTEXT_FIELDS)
    operation_run_id = int(operation_run_id)
    session_no = max(1, int(session_no))
    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT id FROM {postgres_store.qualified('operation_runs')} "
            f"WHERE id=%s{' FOR UPDATE' if context_no is None else ''}",
            (operation_run_id,),
        )
        if not cur.fetchone():
            raise AccountAuthStorageError("operation_run_not_found")
        if context_no is None:
            cur.execute(
                f"SELECT COALESCE(MAX(context_no), 0) + 1 AS next_no "
                f"FROM {postgres_store.qualified(_CONTEXT_TABLE)} WHERE operation_run_id=%s",
                (operation_run_id,),
            )
            context_no = int(cur.fetchone()["next_no"])
        context_no = max(1, int(context_no))
        cur.execute(
            f"""
            INSERT INTO {postgres_store.qualified(_CONTEXT_TABLE)} (
                operation_run_id, context_no, parent_context_id, account_id, action, driver,
                auth_method, route_attempt_no, session_no, protocol_identity_id,
                protocol_profile_ref, device_id, session_identifiers, proxy_lease_id,
                proxy_url, proxy_context, roxy_profile_id, expires_at
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s::jsonb,%s,%s,%s::jsonb,%s,%s)
            ON CONFLICT (operation_run_id, context_no) DO NOTHING
            RETURNING id
            """,
            (
                operation_run_id, context_no, parent_context_id,
                int(account_id) if account_id is not None else None,
                str(action or "unknown")[:80], str(driver or "unknown")[:80],
                str(auth_method)[:80] if auth_method else None,
                int(route_attempt_no) if route_attempt_no is not None else None,
                session_no, int(protocol_identity_id) if protocol_identity_id is not None else None,
                str(protocol_profile_ref)[:80] if protocol_profile_ref else None,
                str(device_id)[:200] if device_id else None,
                json.dumps(identifiers, ensure_ascii=False),
                str(proxy_lease_id)[:160] if proxy_lease_id else None,
                str(proxy_url)[:2048] if proxy_url else None,
                json.dumps(route_context, ensure_ascii=False),
                str(roxy_profile_id)[:200] if roxy_profile_id else None,
                expires_at,
            ),
        )
        inserted = cur.fetchone()
        if inserted:
            return int(inserted["id"])
        cur.execute(
            f"SELECT id FROM {postgres_store.qualified(_CONTEXT_TABLE)} "
            "WHERE operation_run_id=%s AND context_no=%s",
            (operation_run_id, context_no),
        )
        existing = cur.fetchone()
    return int(existing["id"]) if existing else None


def get_auth_run_context(context_id: int) -> dict[str, Any] | None:
    """Private diagnostic read used by storage tests and future secret tooling."""
    if not _raw_context_enabled():
        return None
    init_context()
    from psycopg.rows import dict_row

    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {postgres_store.qualified(_CONTEXT_TABLE)} WHERE id=%s",
            (int(context_id),),
        )
        row = cur.fetchone()
    return dict(row) if row else None


def latest_roxy_profile_id(account_id: int | None) -> str:
    """Return the latest Roxy Profile ID recorded in private auth contexts."""
    if not account_id or not _raw_context_enabled():
        return ""
    try:
        init_context()
        from psycopg.rows import dict_row

        with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            cur.execute(
                f"""
                SELECT roxy_profile_id
                  FROM {postgres_store.qualified(_CONTEXT_TABLE)}
                 WHERE account_id=%s
                   AND NULLIF(BTRIM(COALESCE(roxy_profile_id, '')), '') IS NOT NULL
                 ORDER BY COALESCE(completed_at, created_at) DESC, id DESC
                 LIMIT 1
                """,
                (int(account_id),),
            )
            row = cur.fetchone()
        return str(row["roxy_profile_id"] or "").strip() if row else ""
    except Exception as exc:
        logger.warning("[认证上下文] 读取历史 Roxy Profile ID 失败：%s", type(exc).__name__)
        return ""


def finish_auth_run_context(
    context_id: int | None,
    *,
    status: str,
    result_code: str | None = None,
    cleanup_status: str = "done",
    cleanup_error_code: str | None = None,
) -> bool:
    """Close one context without touching account assets or task projection."""
    if not context_id or not _raw_context_enabled():
        return False
    init_context()
    final_status = str(status or "failed").strip().lower()
    if final_status not in {"active", "rotated", "success", "failed", "interrupted", "released"}:
        final_status = "failed"
    with postgres_store.connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""
            UPDATE {postgres_store.qualified(_CONTEXT_TABLE)}
            SET status=%s, result_code=%s, cleanup_status=%s,
                cleanup_error_code=%s,
                completed_at=CASE WHEN %s IN ('active') THEN completed_at ELSE COALESCE(completed_at, now()) END
            WHERE id=%s
            """,
            (
                final_status,
                str(result_code)[:160] if result_code else None,
                str(cleanup_status or "done")[:40],
                str(cleanup_error_code)[:120] if cleanup_error_code else None,
                final_status,
                int(context_id),
            ),
        )
        return cur.rowcount > 0
