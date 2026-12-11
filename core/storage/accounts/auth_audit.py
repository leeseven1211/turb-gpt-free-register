"""私有认证上下文的访问审计和过期记录清理。"""
from __future__ import annotations

from core.storage import postgres as postgres_store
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

    with postgres_store.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(
            f"SELECT operation_run_id, expires_at FROM {postgres_store.qualified(_CONTEXT_TABLE)} WHERE id=%s",
            (int(context_id),),
        )
        context = cur.fetchone()
        if not context:
            return None
        cur.execute(
            f"""
            INSERT INTO {postgres_store.qualified(_AUDIT_TABLE)}
                (context_id, operation_run_id, actor, purpose, scope, expires_at)
            VALUES (%s,%s,%s,%s,%s,%s)
            RETURNING id
            """,
            (
                int(context_id), int(context["operation_run_id"]),
                actor_value, purpose_value, scope_value, context["expires_at"],
            ),
        )
        row = cur.fetchone()
    return int(row["id"]) if row else None


def cleanup_expired_auth_contexts(*, limit: int = 500) -> int:
    """Delete expired private contexts in bounded batches."""
    if not _raw_context_enabled():
        return 0
    init_context()
    limit = max(1, min(int(limit), 5000))
    with postgres_store.connect() as conn, conn.cursor() as cur:
        remaining = limit
        cur.execute(
            f"""
            DELETE FROM {postgres_store.qualified(_CONTEXT_TABLE)}
            WHERE id IN (
                SELECT id FROM {postgres_store.qualified(_CONTEXT_TABLE)}
                WHERE expires_at IS NOT NULL AND expires_at < now()
                ORDER BY expires_at, id LIMIT %s
            )
            """,
            (limit,),
        )
        removed = int(cur.rowcount)
        remaining = max(0, remaining - removed)
        if remaining:
            cur.execute(
                f"""
                DELETE FROM {postgres_store.qualified(_AUDIT_TABLE)}
                WHERE id IN (
                    SELECT id FROM {postgres_store.qualified(_AUDIT_TABLE)}
                    WHERE expires_at IS NOT NULL AND expires_at < now()
                    ORDER BY expires_at, id LIMIT %s
                )
                """,
                (remaining,),
            )
            removed += int(cur.rowcount)
        return removed
