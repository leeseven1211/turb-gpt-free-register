"""私有认证上下文的访问审计和过期记录清理。"""
from __future__ import annotations

from core.storage import postgres as postgres_store
from sqlalchemy import delete, func, select
from core.storage.accounts.entities import AccountAuthAudit, AccountAuthContext
from core.storage.orm.session import orm_session
from core.storage.accounts.auth_schema import (
    AccountAuthStorageError,
    _AUDIT_TABLE,
    _CONTEXT_TABLE,
    _raw_context_enabled,
    init_context,
)


def audit_auth_run_context_access(
    context_id: int | None,
    *,
    actor: str,
    purpose: str = "inspect",
    scope: str = "full",
) -> int | None:
    """Record a private-context read without copying any raw context values."""
    if not context_id or not _raw_context_enabled():
        return None
    init_context()
    actor_value = str(actor or "").strip()[:120]
    purpose_value = str(purpose or "inspect").strip()[:80]
    scope_value = str(scope or "full").strip()[:80]
    if not actor_value:
        raise AccountAuthStorageError("context_audit_actor_required")
    from psycopg.rows import dict_row

    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        context = session.execute(select(AccountAuthContext.operation_run_id, AccountAuthContext.expires_at).where(
            AccountAuthContext.id == int(context_id))).mappings().first()
        if not context:
            return None
        audit = AccountAuthAudit(context_id=int(context_id), operation_run_id=int(context['operation_run_id']),
            actor=actor_value, purpose=purpose_value, scope=scope_value, expires_at=context['expires_at'])
        session.add(audit)
        session.flush()
        return int(audit.id)


def cleanup_expired_auth_contexts(*, limit: int = 500) -> int:
    """Delete expired private contexts in bounded batches."""
    if not _raw_context_enabled():
        return 0
    init_context()
    limit = max(1, min(int(limit), 5000))
    with postgres_store.connect() as conn, orm_session(conn) as session:
        remaining = limit
        context = AccountAuthContext
        expired = select(context.id).where(context.expires_at.is_not(None), context.expires_at < func.now()).order_by(
            context.expires_at, context.id).limit(limit)
        statement = delete(context).where(context.id.in_(expired)).execution_options(synchronize_session=False)
        removed = int(session.execute(statement).rowcount)
        remaining = max(0, remaining - removed)
        if remaining:
            audit = AccountAuthAudit
            expired = select(audit.id).where(audit.expires_at.is_not(None), audit.expires_at < func.now()).order_by(
                audit.expires_at, audit.id).limit(remaining)
            statement = delete(audit).where(audit.id.in_(expired)).execution_options(synchronize_session=False)
            removed += int(session.execute(statement).rowcount)
        return removed
