"""读取 iCloud HME 本地列表与按账号状态汇总。"""
from __future__ import annotations

from typing import Any
from sqlalchemy import func, select
from core.storage.orm.array_predicates import array_member
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session

from core.storage import (
    postgres as postgres_store,
)
from core.storage import (
    records as record_store,
)
from core.storage._common import _LOCK
from core.storage.email.pool_lifecycle import (
    _delete_pool_email,
    _pool_row_by_email,
    _pool_summary,
)


def _find_icloud_hide_email(rows: list[dict], email: str) -> dict | None:
    target = (email or "").strip().lower()
    return next((r for r in rows if (r.get("email") or "").strip().lower() == target), None)


def get_icloud_hide_email_by_email(email: str) -> dict | None:
    """按邮箱读取 iCloud Hide My Email 别名池记录。"""
    return _pool_row_by_email(record_store.ICLOUD_HIDE_POOL, email)


def list_icloud_hide_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出 iCloud Hide My Email 别名池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        rows = sorted(db_legacy._load_icloud_hide_pool(), key=lambda x: int(x.get("id") or 0), reverse=True)
        if status:
            rows = [row for row in rows if row.get("status") == status]
        return [dict(row) for row in rows[:limit]]


def icloud_hide_email_pool_summary() -> dict:
    """汇总 iCloud Hide My Email 别名池各状态数量。"""
    return _pool_summary(record_store.ICLOUD_HIDE_POOL, ("available", "used", "failed", "disabled"))


def icloud_hide_email_pool_summary_by_account(account_ids: list[str] | None = None) -> list[dict]:
    """按 sidecar 账号汇总本地 HME 别名池状态。"""
    normalized_ids = None
    if account_ids is not None:
        normalized_ids = [str(value or "").strip() for value in account_ids if str(value or "").strip()]
        if not normalized_ids:
            return []

    model = record_model(record_store.ICLOUD_HIDE_POOL)
    from psycopg.rows import dict_row

    record_store.init()
    account, status = func.coalesce(model.account_id, ''), func.coalesce(model.status, 'available')
    statement = select(account.label('account_id'), status.label('status'), func.count().label('count'),
        func.count().filter(model.data['email_invalid'].astext == 'true').label('invalid_count')).group_by(
            account, status).order_by(account, status)
    if normalized_ids is not None:
        statement = statement.where(array_member(model.account_id, normalized_ids))
    with postgres_store.connect(row_factory=dict_row) as conn, orm_session(conn) as session:
        rows = session.execute(statement).mappings().all()

    statuses = ("available", "used", "failed", "disabled")
    grouped: dict[str, dict[str, Any]] = {}
    for row in rows:
        account_key = str(row["account_id"] or "")
        item = grouped.setdefault(
            account_key,
            {"account_id": account_key, **{status: 0 for status in statuses}, "total": 0, "email_invalid_count": 0},
        )
        status = str(row["status"] or "available")
        count = int(row["count"] or 0)
        if status not in item:
            item[status] = 0
        invalid_count = int(row["invalid_count"] or 0)
        item[status] += count - (invalid_count if status == "available" else 0)
        item["total"] += count
        item["email_invalid_count"] += invalid_count
    return [grouped[key] for key in sorted(grouped)]


def delete_icloud_hide_email(email: str) -> bool:
    """只删除 turb 的本地镜像；Apple 侧别名不受影响，下次同步可能重新出现。"""
    return _delete_pool_email(record_store.ICLOUD_HIDE_POOL, email)
