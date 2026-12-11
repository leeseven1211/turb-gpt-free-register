"""Outlook 和通用 API 邮箱的导入、领取、退还与读投影。"""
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
    _now,
)
from core.storage.email.pool_lifecycle import (
    _delete_pool_email,
    _pool_row_by_email,
    _pool_summary,
    _release_pool_email,
)
from core.storage.email.pool_material import (
    _decorate_generic_api_email,
    _decorate_outlook,
)


def import_outlook_accounts(records: list[dict]) -> tuple[int, int]:
    """
    批量导入 Outlook 账号。
    records 元素：{email, password, client_id, refresh_token}
    返回 (新增数, 跳过数)。
    """
    from core.storage.email.local_imports import import_resources

    return import_resources(records, source="outlook")


def claim_next_outlook() -> dict | None:
    """原子领取一个可用 Outlook 账号并标记为 used。"""
    row = record_store.claim_next_row(
        record_store.OUTLOOK_POOL,
        changes={"status": "used", "used_at": _now(), "note": None},
        where="status = %s AND COALESCE(data->>'email_invalid', 'false') <> 'true'",
        params=("available",),
    )
    return _decorate_outlook(row) if row else None


def release_outlook(email: str, status: str = "available", note: str | None = None) -> bool:
    """把账号状态改回 available，或标记为 used/failed/disabled。"""
    return _release_pool_email(record_store.OUTLOOK_POOL, email, status=status, note=note)


def release_unconsumed_outlook(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的 Outlook 邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.OUTLOOK_POOL,
            changes=changes,
            where=(
                'lower("email") = lower(%s) AND "status" = %s '
                f"AND NOT EXISTS (SELECT 1 FROM {account_table} a "
                'WHERE lower(a."email") = lower(%s))'
            ),
            params=(address, "used", address),
            conn=conn,
        )
    return bool(rows)


def delete_outlook(email: str) -> bool:
    """从邮箱池彻底删除一个邮箱（按 email 匹配）。返回是否删到。"""
    return _delete_pool_email(record_store.OUTLOOK_POOL, email)


def list_outlook_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出 Outlook 邮箱池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        account_by_email = {
            (a.get("email") or "").lower(): a
            for a in db_legacy._load_accounts()
        }
        rows = db_legacy._load_outlook()
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows = sorted(rows, key=lambda x: int(x.get("id") or 0), reverse=True)
        return [_decorate_outlook(r, account_by_email) for r in rows[:limit]]


def outlook_pool_summary() -> dict:
    """汇总 Outlook 邮箱池各状态数量。"""
    return _pool_summary(record_store.OUTLOOK_POOL, ("available", "used", "failed"))


def get_outlook_by_email(email: str) -> dict | None:
    """按邮箱读取 Outlook 池装饰记录。"""
    row = _pool_row_by_email(record_store.OUTLOOK_POOL, email)
    return _decorate_outlook(row) if row else None


def import_generic_api_emails(records: list[dict]) -> tuple[int, int]:
    """
    批量导入通用 API 取码邮箱。
    records 元素：{email, code_url}
    返回 (新增数, 跳过数)。
    """
    from core.storage.email.local_imports import import_resources

    inserted, skipped = import_resources(records, source="generic_api")
    if inserted:
        compat_export.schedule("generic_api_emails")
    return inserted, skipped


def claim_next_generic_api_email() -> dict | None:
    """原子领取一个可用通用 API 邮箱并标记为 used。"""
    row = record_store.claim_next_row(
        record_store.GENERIC_API_POOL,
        changes={"status": "used", "used_at": _now(), "note": None},
        where="status = %s AND COALESCE(data->>'email_invalid', 'false') <> 'true'",
        params=("available",),
    )
    if row:
        compat_export.schedule("generic_api_emails")
    return _decorate_generic_api_email(row) if row else None


def release_generic_api_email(email: str, status: str = "available", note: str | None = None) -> bool:
    """把通用 API 邮箱状态改回 available，或标记为 failed/used。"""
    return _release_pool_email(record_store.GENERIC_API_POOL, email, status=status, note=note)


def release_unconsumed_generic_api_email(email: str, note: str | None = None) -> bool:
    """原子回收未生成本地账号且仍为 used 的通用 API 邮箱。"""
    address = str(email or "").strip()
    changes: dict[str, Any] = {"status": "available", "used_at": None}
    if note is not None:
        changes["note"] = note
    account_table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        record_store.advisory_xact_lock(conn, f"registered-account:{address.lower()}")
        rows = record_store.patch_rows_where_returning(
            record_store.GENERIC_API_POOL,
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
        compat_export.schedule("generic_api_emails")
    return bool(rows)


def delete_generic_api_email(email: str) -> bool:
    """从通用 API 邮箱池彻底删除一个邮箱。"""
    return _delete_pool_email(record_store.GENERIC_API_POOL, email)


def list_generic_api_email_pool(status: str | None = None, limit: int = 500) -> list[dict]:
    """按创建时间倒序列出通用 API 邮箱池记录。"""
    from core.storage import db_legacy

    with _LOCK:
        account_by_email = {
            (a.get("email") or "").lower(): a
            for a in db_legacy._load_accounts()
        }
        rows = db_legacy._load_generic_api_emails()
        if status:
            rows = [r for r in rows if r.get("status") == status]
        rows = sorted(rows, key=lambda x: int(x.get("id") or 0), reverse=True)
        return [_decorate_generic_api_email(r, account_by_email) for r in rows[:limit]]


def generic_api_email_pool_summary() -> dict:
    """汇总通用 API 邮箱池各状态数量。"""
    return _pool_summary(record_store.GENERIC_API_POOL, ("available", "used", "failed"))


def get_generic_api_email_by_email(email: str) -> dict | None:
    """按邮箱读取通用 API 邮箱池装饰记录。"""
    row = _pool_row_by_email(record_store.GENERIC_API_POOL, email)
    return _decorate_generic_api_email(row) if row else None
