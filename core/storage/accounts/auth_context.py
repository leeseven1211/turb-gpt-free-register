"""操作 Run 的私有认证上下文、会话和历史 Roxy Profile 读取。"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any
from sqlalchemy import case, func, select, update
from sqlalchemy.dialects.postgresql import insert

from core.storage import postgres as postgres_store
from core.storage.accounts.entities import AccountAuthContext
from core.storage.orm.domain_entities import entity_dict
from core.storage.orm.operation_entities import OperationRun
from core.storage.orm.session import orm_session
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

    statement = select(OperationRun.id).where(OperationRun.source_system == 'account_action_tasks',
        OperationRun.source_id == str(int(task_id))).order_by(OperationRun.id.desc()).limit(1)
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        row_id = session.scalar(statement)
        return int(row_id) if row_id is not None else None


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
    model = AccountAuthContext
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        run = select(OperationRun.id).where(OperationRun.id == operation_run_id)
        if context_no is None:
            run = run.with_for_update()
        if session.scalar(run) is None:
            raise AccountAuthStorageError("operation_run_not_found")
        if context_no is None:
            context_no = int(session.scalar(select(func.coalesce(func.max(model.context_no), 0) + 1).where(
                model.operation_run_id == operation_run_id)))
        context_no = max(1, int(context_no))
        statement = insert(model).values(operation_run_id=operation_run_id, context_no=context_no,
            parent_context_id=parent_context_id, account_id=int(account_id) if account_id is not None else None,
            action=str(action or 'unknown')[:80], driver=str(driver or 'unknown')[:80],
            auth_method=str(auth_method)[:80] if auth_method else None,
            route_attempt_no=int(route_attempt_no) if route_attempt_no is not None else None, session_no=session_no,
            protocol_identity_id=int(protocol_identity_id) if protocol_identity_id is not None else None,
            protocol_profile_ref=str(protocol_profile_ref)[:80] if protocol_profile_ref else None,
            device_id=str(device_id)[:200] if device_id else None, session_identifiers=identifiers,
            proxy_lease_id=str(proxy_lease_id)[:160] if proxy_lease_id else None,
            proxy_url=str(proxy_url)[:2048] if proxy_url else None, proxy_context=route_context,
            roxy_profile_id=str(roxy_profile_id)[:200] if roxy_profile_id else None, expires_at=expires_at,
        ).on_conflict_do_nothing(index_elements=[model.operation_run_id, model.context_no]).returning(model.id)
        inserted = session.scalar(statement)
        if inserted is not None:
            return int(inserted)
        existing = session.scalar(select(model.id).where(model.operation_run_id == operation_run_id,
            model.context_no == context_no))
        return int(existing) if existing is not None else None


def get_auth_run_context(context_id: int) -> dict[str, Any] | None:
    """Private diagnostic read used by storage tests and future secret tooling."""
    if not _raw_context_enabled():
        return None
    init_context()
    from psycopg.rows import dict_row

    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        row = session.scalar(select(AccountAuthContext).where(AccountAuthContext.id == int(context_id)))
        return entity_dict(row) if row is not None else None


def latest_roxy_profile_id(account_id: int | None) -> str:
    """Return the latest Roxy Profile ID recorded in private auth contexts."""
    if not account_id or not _raw_context_enabled():
        return ""
    try:
        init_context()
        from psycopg.rows import dict_row

        model = AccountAuthContext
        statement = select(model.roxy_profile_id).where(model.account_id == int(account_id),
            func.nullif(func.btrim(func.coalesce(model.roxy_profile_id, '')), '').is_not(None)).order_by(
                func.coalesce(model.completed_at, model.created_at).desc(), model.id.desc()).limit(1)
        with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
            profile_id = session.scalar(statement)
        return str(profile_id or '').strip()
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
    model = AccountAuthContext
    statement = update(model).where(model.id == int(context_id)).values(status=final_status,
        result_code=str(result_code)[:160] if result_code else None, cleanup_status=str(cleanup_status or 'done')[:40],
        cleanup_error_code=str(cleanup_error_code)[:120] if cleanup_error_code else None,
        completed_at=case((final_status == 'active', model.completed_at), else_=func.coalesce(model.completed_at, func.now())),
    ).execution_options(synchronize_session=False)
    with postgres_store.connect() as conn, orm_session(conn) as session:
        return session.execute(statement).rowcount > 0
