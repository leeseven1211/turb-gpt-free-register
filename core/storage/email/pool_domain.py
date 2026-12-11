"""Cloudflare 域名邮箱的领取、回收与本地清单。"""
from __future__ import annotations

from typing import Any

from core.storage import (
    compat_export,
)
from core.storage import (
    postgres as postgres_store,
)
from core.storage import (
    records as record_store,
)
from core.storage._common import (
    _LOCK,
    _locked_row_by_email,
    _now,
)
from core.storage.email.pool_lifecycle import (
    _delete_pool_email,
    _pool_row_by_email,
    _pool_summary,
    _release_pool_email,
)


def _find_domain_email(rows: list[dict], email: str) -> dict | None:
    target = (email or "").lower()
    return next((r for r in rows if (r.get("email") or "").lower() == target), None)


def claim_next_domain_email(email: str) -> dict:
    """记录一个新生成的域名邮箱地址，并立即标记为当前任务已领取。"""
    target = str(email or "").strip()
    with record_store.transaction() as conn:
        from core.storage.email.validity import lock_email_validity

        lock_email_validity(conn, shared=True)
        existing = _locked_row_by_email(conn, record_store.DOMAIN_POOL, target)
        if existing:
            if existing.get("email_invalid") is True:
                raise ValueError("邮箱已标记失效，不能作为新任务的领取地址")
            return existing
        row_id = record_store.upsert_row_by(record_store.DOMAIN_POOL, "email", {
            "email": target,
            "status": "used",
            "used_at": _now(),
            "note": None,
            "created_at": _now(),
        }, conn=conn)
        row = record_store.get_row(record_store.DOMAIN_POOL, row_id, conn=conn) or {}
    compat_export.schedule("domain_emails")
    return row


def release_domain_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """更新域名邮箱状态。"""
    return _release_pool_email(record_store.DOMAIN_POOL, email, status=status, note=note)


def release_unconsumed_domain_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的域名邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.DOMAIN_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    if rows:
        compat_export.schedule("domain_emails")
    return bool(rows)


def get_domain_email_by_email(email: str) -> dict | None:
    """按邮箱读取域名邮箱池记录。"""
    return _pool_row_by_email(record_store.DOMAIN_POOL, email)


def list_domain_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出域名邮箱池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        rows = sorted(db_legacy._load_domain_pool(), key=lambda x: int(x.get("id") or 0), reverse=True)
        if status:
            rows = [r for r in rows if r.get("status") == status]
        return [dict(r) for r in rows[:limit]]


def domain_email_pool_summary() -> dict:
    """汇总域名邮箱池各状态数量。"""
    return _pool_summary(record_store.DOMAIN_POOL, ("available", "used", "failed"))


def delete_domain_email(email: str) -> bool:
    """从域名邮箱池删除一个邮箱。"""
    return _delete_pool_email(record_store.DOMAIN_POOL, email)
