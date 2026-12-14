"""账号封号、恢复及相关邮件证据的仓储。"""
from __future__ import annotations
from sqlalchemy import func, or_, select
from core.storage.orm.operation_entities import OperationRun, OperationTask
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session
from core.storage.orm.operation_commands import operation_session

import logging
from datetime import datetime
from typing import Any

from core.storage import postgres as postgres_store, records as record_store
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


def deactivation_mail_precedes_restoration(account: dict, result: dict) -> bool:
    """只忽略人工解封前已有的邮件，无法核实的新信号仍按停用处理。"""
    restored_at = str(account.get("account_restored_at") or "").strip()
    if not restored_at:
        return False
    message_id = str(result.get("message_id") or "").strip()
    history = account.get("account_deactivation_history")
    if message_id and isinstance(history, list):
        for entry in history:
            if not isinstance(entry, dict):
                continue
            evidence = entry.get("deactivation_mail")
            if isinstance(evidence, dict) and message_id == str(evidence.get("message_id") or "").strip():
                return True
    try:
        received = datetime.fromisoformat(str(result.get("received_at") or "").strip().replace("Z", "+00:00"))
        restored = datetime.fromisoformat(restored_at.replace("Z", "+00:00"))
    except ValueError:
        return False
    # 没有时区的收件时间无法与 UTC 恢复时间可靠比较。
    return received.tzinfo is not None and restored.tzinfo is not None and received <= restored


_deactivation_mail_precedes_restoration = deactivation_mail_precedes_restoration


def update_account_deactivation_mail(acc_id: int, result: dict | None = None, *, conn=None) -> bool:
    """保存封号邮件扫描状态，不读取或修改 OAuth Token。"""
    result = result or {}
    if conn is None:
        with record_store.transaction() as own:
            updated = update_account_deactivation_mail(acc_id, result, conn=own)
        return updated
    row = record_store.get_row(record_store.ACCOUNTS, int(acc_id), conn=conn, for_update=True)
    if row is None:
        return False
    now = _now()
    status = str(result.get("status") or "failed")
    detected = False
    changes: dict[str, Any] = {
        "deactivation_mail_scan_status": status,
        "deactivation_mail_scan_trigger": str(result.get("trigger") or ""),
        "updated_at": now,
    }
    if status == "queued":
        changes["deactivation_mail_scan_queued_at"] = now
    elif status == "running":
        changes["deactivation_mail_scan_started_at"] = now
    elif status == "success":
        detected = bool(result.get("detected")) and not _deactivation_mail_precedes_restoration(row, result)
        # 已确认的封号通知是持久证据，后续缩短回溯窗口不能把它清掉。
        if detected:
            changes["deactivation_mail_detected"] = True
        changes["deactivation_mail_checked_at"] = result.get("checked_at") or now
        changes["deactivation_mail_error"] = None
        if detected:
            changes.update({
                "deactivation_mail_received_at": result.get("received_at") or "",
                "deactivation_mail_subject": str(result.get("subject") or "")[:300],
                "deactivation_mail_sender": str(result.get("sender") or "")[:200],
                "deactivation_mail_message_id": str(result.get("message_id") or "")[:300],
                "deactivation_mail_confidence": str(result.get("confidence") or "high"),
            })
    elif status in {"failed", "unsupported"}:
        # worker 重启导致的中断没有完成邮箱读取，不能把当前时间伪装成一次成功检查；
        # 这样调度器仍会按上一次真实检查时间决定是否重新扫描。
        if not bool(result.get("preserve_checked_at")):
            changes["deactivation_mail_checked_at"] = result.get("checked_at") or now
        changes["deactivation_mail_error"] = str(result.get("error") or "")[:500]
    updated = _patch_account(int(acc_id), changes, conn=conn)
    if updated and status == "success" and detected:
        mark_account_deactivated(
            int(acc_id),
            reason="account_deactivated",
            source="deactivation_mail",
            conn=conn,
        )
    return updated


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
            "deactivation_mail": {
                key: account.get(f"deactivation_mail_{key}")
                for key in ("message_id", "received_at", "subject", "sender")
            },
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
            "deactivation_mail_detected": False,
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
