"""账号封号与恢复的仓储。"""
from __future__ import annotations
from sqlalchemy import func, or_, select
from core.storage.orm.operation_entities import OperationRun, OperationTask
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session
from core.storage.orm.operation_commands import operation_session

import logging

from core.storage import records as record_store
from core.storage._common import _now, _now_utc, _patch_account


logger = logging.getLogger("core.storage.accounts.lifecycle")


def mark_codex_account_deactivated(
    email: str,
    reason: str | None = None,
    *,
    checked_at: str | None = None,
    conn=None,
) -> int:
    """Mark every local Codex credential for an account as deactivated.

    The credential JSON is retained for audit/export history. The lifecycle
    projection is separate from token expiry so a still-unexpired JWT cannot
    make a deactivated account look usable again.
    """
    normalized_email = str(email or "").strip()
    if not normalized_email:
        return 0
    if conn is None:
        with record_store.transaction() as own:
            changed = mark_codex_account_deactivated(email, reason, checked_at=checked_at, conn=own)
        return changed
    normalized_reason = str(reason or "account_deactivated").strip()[:500]
    now = str(checked_at or _now())
    changes = {
        "oauth_status": "deactivated",
        "oauth_account_status": "deactivated",
        "oauth_account_status_reason": normalized_reason,
        "oauth_account_status_at": now,
        "oauth_reauth_required": True,
        "oauth_refresh_error": normalized_reason,
    }
    changed = 0
    rows = record_store.list_rows(
        record_store.CODEX_CREDENTIALS,
        where="LOWER(BTRIM(COALESCE(email, ''))) = LOWER(BTRIM(%s))",
        params=(normalized_email,),
        order_by="id",
        conn=conn,
    )
    for row in rows:
        if record_store.patch_row(
            record_store.CODEX_CREDENTIALS,
            int(row["id"]),
            changes,
            conn=conn,
        ):
            changed += 1
    return changed


def account_is_deactivated(account: dict | None) -> bool:
    """判断账号是否已被明确标记为封号/停用；历史记录缺字段时视为正常。"""
    return any(
        str((account or {}).get(key) or "").strip().lower() == "deactivated"
        for key in ("account_status", "codex_status", "codex_credential_state")
    )


def mark_account_deactivated(
    acc_id: int,
    reason: str | None = None,
    *,
    source: str | None = None,
    conn=None,
) -> bool:
    """Persist a confirmed account deactivation from any account-operation path."""
    normalized_reason = str(reason or "account_deactivated").strip()[:500]
    now = _now()
    changes = {
        "account_status": "deactivated",
        "account_status_reason": normalized_reason,
        "account_status_at": now,
        "codex_status": "deactivated",
        "codex_credential_state": "deactivated",
        "codex_error": normalized_reason,
        "updated_at": now,
    }
    if source:
        changes["account_status_source"] = str(source).strip()[:80]
    account = record_store.get_row(record_store.ACCOUNTS, int(acc_id), conn=conn, for_update=conn is not None)
    if account is None:
        return False
    updated = _patch_account(int(acc_id), changes, conn=conn)
    if updated and conn is not None:
        mark_codex_account_deactivated(
            str(account.get("email") or ""), normalized_reason, checked_at=now, conn=conn,
        )
        return updated
    if updated:
        try:
            mark_codex_account_deactivated(
                str(account.get("email") or ""),
                normalized_reason,
                checked_at=now,
            )
        except Exception:
            logger.exception(
                "同步账号停用到 Codex 凭证失败：account_id=%s",
                acc_id,
            )
    return updated


def restore_account_after_deactivation(acc_id: int, *, reason: str) -> bool:
    """人工确认访问恢复后解除当前停用，保留历史并要求 Codex 重新授权。"""
    from core.storage.operations import store as operation

    normalized_reason = str(reason or "").strip()[:500]
    if not normalized_reason:
        raise ValueError("恢复账号必须填写确认原因")
    operation.init()
    with record_store.transaction() as conn:
        account = record_store.get_row(record_store.ACCOUNTS, int(acc_id), conn=conn, for_update=True)
        if account is None:
            return False
        if not account_is_deactivated(account):
            return True
        active_statuses = ("queued", "running", "cancelling", "settling", "stopping", "waiting", "retrying")
        if any(
            key.endswith("_status") and str(value or "").strip().lower() in active_statuses
            for key, value in account.items()
        ):
            raise ValueError("账号仍有任务正在执行，请等待结束后恢复")
        statement = select(OperationRun.id).join(OperationTask, OperationTask.id == OperationRun.task_id).where(
            or_(OperationRun.account_id == int(acc_id), OperationTask.account_id == int(acc_id),
                func.lower(OperationTask.email_snapshot) == func.lower(str(account.get('email') or ''))),
            OperationRun.status.in_(('queued', 'running', 'cancelling', 'settling', 'stopping', 'waiting'))).limit(1)
        with operation_session(conn) as session:
            if session.scalar(statement) is not None:
                raise ValueError("账号仍有任务正在执行，请等待结束后恢复")
        now = _now_utc()
        history = list(account.get("account_deactivation_history") or [])
        history.append({
            "reason": account.get("account_status_reason"),
            "source": account.get("account_status_source"),
            "at": account.get("account_status_at"),
            "account_status": account.get("account_status"),
            "codex_status": account.get("codex_status"),
            "codex_credential_state": account.get("codex_credential_state"),
            "live_check_status": account.get("live_check_status"),
            "restored_at": now,
            "restore_reason": normalized_reason,
        })
        _patch_account(int(acc_id), {
            "account_status": "active",
            "account_status_reason": None,
            "account_status_source": "manual_restore",
            "account_status_at": now,
            "account_deactivation_history": history,
            "account_restored_at": now,
            "account_restored_reason": normalized_reason,
            "account_restored_source": "manual",
            "codex_status": "failed",
            "codex_credential_state": "reauth_required",
            "codex_error": "账号访问已恢复，Codex 凭证需重新授权",
            "live_check_status": "unknown",
            "live_check_ok": False,
            "live_check_error": None,
            "live_check_http_status": None,
            "updated_at": now,
        }, conn=conn)
        model = record_model(record_store.CODEX_CREDENTIALS)
        statement = select(model).where(func.lower(func.btrim(model.email)) == func.lower(func.btrim(
            str(account.get('email') or '')))).order_by(model.id).with_for_update()
        with orm_session(conn) as session:
            credentials = [record_store.merge_row(record_store.CODEX_CREDENTIALS, entity_row(record_store.CODEX_CREDENTIALS, row))
                for row in session.scalars(statement)]
        for credential in credentials:
            credential_history = list(credential.get("oauth_deactivation_history") or [])
            credential_history.append({
                "reason": credential.get("oauth_account_status_reason"),
                "at": credential.get("oauth_account_status_at"),
                "oauth_status": credential.get("oauth_status"),
                "oauth_account_status": credential.get("oauth_account_status"),
                "restored_at": now,
                "restore_reason": normalized_reason,
            })
            record_store.patch_row(record_store.CODEX_CREDENTIALS, int(credential["id"]), {
                "oauth_status": "reauth_required",
                "oauth_account_status": "active",
                "oauth_account_status_reason": None,
                "oauth_account_status_at": now,
                "oauth_deactivation_history": credential_history,
                "oauth_reauth_required": True,
                "oauth_refresh_error": "account_restored_reauth_required: 账号访问已恢复，Codex 凭证需重新授权",
                "updated_at": now,
            }, conn=conn)
    return True
