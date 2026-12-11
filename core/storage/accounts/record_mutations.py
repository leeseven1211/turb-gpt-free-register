"""账号记录的备注、归档、无效状态和删除。"""
from __future__ import annotations

from typing import Mapping

from core.storage import records as record_store
from core.storage._common import (
    _now,
    _patch_account,
)


def set_accounts_email_invalid(
    account_ids=None, *, invalid: bool, reason: str = "",
    expected_emails: Mapping[int, str] | None = None,
    icloud_account_id: str | None = None, source: str = "manual",
    execution_fence: Mapping | None = None,
) -> dict:
    """统一邮箱失效命令，不改变 OpenAI、Codex 或 Token 状态。"""
    from core.storage.email.validity import set_accounts_email_invalid as update

    return update(
        account_ids,
        invalid=invalid,
        reason=reason,
        expected_emails=expected_emails,
        icloud_account_id=icloud_account_id,
        source=source,
        execution_fence=execution_fence,
    )


def update_account_note(acc_id: int, note: str) -> bool:
    """更新单个已注册账号备注。note 为空字符串时表示清空备注。"""
    now = _now()
    return _patch_account(acc_id, {
        "note": str(note or ""),
        "note_updated_at": now,
        "updated_at": now,
    })


def update_accounts_note(account_ids: list[int] | None, note: str) -> tuple[list[dict], list[dict]]:
    """
    批量更新已注册账号备注。
    返回 (updated, skipped)，updated/skipped 元素含 id/email。
    """
    ids = {int(x) for x in (account_ids or []) if str(x).strip().lstrip("-").isdigit()}
    if not ids:
        return [], []
    now = _now()
    text = str(note or "")
    rows = record_store.patch_rows_where_returning(
        record_store.ACCOUNTS,
        changes={"note": text, "note_updated_at": now, "updated_at": now},
        where="id = ANY(%s)",
        params=(sorted(ids),),
    )
    rows.sort(key=lambda row: int(row.get("id") or 0))
    seen_ids = {int(row["id"]) for row in rows}
    updated = [
        {"id": int(row["id"]), "email": row.get("email"), "note": text, "note_updated_at": now}
        for row in rows
    ]
    skipped = [{"id": item, "reason": "账号不存在"} for item in sorted(ids - seen_ids)]
    return updated, skipped


def archive_account(acc_id: int, archived: bool = True) -> bool:
    """归档/取消归档单个已注册账号。归档不会删除 token，只影响默认账号列表查询。"""
    now = _now()
    changed = record_store.patch_row(record_store.ACCOUNTS, int(acc_id), {
        "archived": bool(archived),
        "archived_at": now if archived else None,
        "updated_at": now,
    })
    return changed


def archive_accounts(account_ids: list[int] | None, archived: bool = True) -> tuple[list[dict], list[dict]]:
    """批量归档/取消归档账号。返回 (updated, skipped)。"""
    ids = {int(x) for x in (account_ids or []) if str(x).strip().lstrip("-").isdigit()}
    if not ids:
        return [], []
    now = _now()
    rows = record_store.patch_rows_where_returning(
        record_store.ACCOUNTS,
        changes={
            "archived": bool(archived),
            "archived_at": now if archived else None,
            "updated_at": now,
        },
        where="id = ANY(%s)",
        params=(sorted(ids),),
    )
    rows.sort(key=lambda row: int(row.get("id") or 0))
    seen_ids = {int(row["id"]) for row in rows}
    updated = [
        {
            "id": int(row["id"]),
            "email": row.get("email"),
            "archived": bool(archived),
            "archived_at": now if archived else None,
        }
        for row in rows
    ]
    skipped = [{"id": item, "reason": "账号不存在"} for item in sorted(ids - seen_ids)]
    return updated, skipped


def delete_account(acc_id: int | None = None, email: str | None = None) -> bool:
    """删除一个已注册账号记录。"""
    deleted, _ = delete_accounts(
        account_ids=[acc_id] if acc_id is not None else None,
        emails=[email] if email else None,
    )
    return bool(deleted)


def delete_accounts(
    account_ids: list[int] | None = None,
    emails: list[str] | None = None,
) -> tuple[list[dict], list[dict]]:
    """
    批量删除已注册账号。
    返回 (deleted, skipped)，deleted 元素含 id/email。
    """
    ids = {int(x) for x in (account_ids or []) if str(x).strip().isdigit()}
    email_set = {(e or "").lower() for e in (emails or []) if e}
    clauses, params = [], []
    if ids:
        clauses.append("id = ANY(%s)")
        params.append(sorted(ids))
    if email_set:
        clauses.append("lower(email) = ANY(%s)")
        params.append(sorted(email_set))
    if not clauses:
        return [], []
    rows = record_store.delete_rows_where_returning(
        record_store.ACCOUNTS,
        where=" OR ".join(f"({clause})" for clause in clauses),
        params=params,
    )
    rows.sort(key=lambda row: int(row.get("id") or 0))
    deleted = [{"id": int(row["id"]), "email": row.get("email")} for row in rows]
    seen_ids = {int(row["id"]) for row in rows}
    seen_emails = {str(row.get("email") or "").lower() for row in rows}
    skipped = [{"id": item, "reason": "账号不存在"} for item in sorted(ids - seen_ids)]
    skipped += [{"email": item, "reason": "账号不存在"} for item in sorted(email_set - seen_emails)]
    return deleted, skipped
