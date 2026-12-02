# -*- coding: utf-8 -*-
"""账号生命周期、查活、封号/恢复及邮箱换绑状态仓储。"""
from __future__ import annotations

import json
import logging
from datetime import datetime
from typing import Any

from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import _POOL_SOURCE_SPECS, _locked_row_by_email, _now, _now_utc, _patch_account
from core.storage.accounts.stage_claims import _claim_account_stage, _mark_account_stage_running

logger = logging.getLogger(__name__)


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


def update_account_liveness(acc_id: int, result: dict | None = None, *, conn=None) -> bool:
    """写回账号查活结果；成功时同步刷新最新 access_token 和账号基础信息。"""
    result = result or {}
    account = record_store.get_row(record_store.ACCOUNTS, int(acc_id), conn=conn, for_update=conn is not None)
    if account is None:
        return False
    now = _now()
    ok = bool(result.get("ok"))
    status = str(result.get("status") or ("live" if ok else "failed"))
    changes: dict[str, Any] = {
        "live_check_status": status,
        "live_check_ok": ok,
        "live_checked_at": result.get("checked_at") or now,
        "live_check_error": None if ok else result.get("error"),
        "updated_at": now,
    }
    # 认证路径是账号最近一次刷新 AT 的低敏摘要；密码、TOTP 和日志摘要不会进入
    # 这些状态字段。完整 /api/auth/session 单独保存到 chatgpt_session，普通 AT
    # probe 没有 auth_method，不覆盖这组“最近认证”字段。
    if result.get("auth_method"):
        changes["last_auth_method"] = str(result.get("auth_method"))[:80]
    if result.get("password_auth_status"):
        changes["last_password_auth_status"] = str(result.get("password_auth_status"))[:40]
    if "fallback_used" in result:
        changes["last_auth_fallback_used"] = bool(result.get("fallback_used"))
    if result.get("error") and result.get("auth_method"):
        changes["last_auth_error_code"] = str(result.get("error"))[:100]
    elif result.get("ok") and result.get("auth_method"):
        changes["last_auth_error_code"] = None
    if result.get("fingerprint"):
        from core.auth.fingerprint import clean_safe_fingerprint_summary, safe_fingerprint_summary_text

        fingerprint = clean_safe_fingerprint_summary(result.get("fingerprint"))
        if fingerprint:
            changes["last_auth_fingerprint"] = fingerprint
            changes["last_auth_fingerprint_text"] = safe_fingerprint_summary_text(fingerprint)
    try:
        changes["live_check_http_status"] = int(result.get("http_status"))
    except (TypeError, ValueError):
        changes["live_check_http_status"] = None

    if status == "deactivated":
        changes.update({
            "account_status": "deactivated",
            "account_status_reason": result.get("error") or "账号已删除/停用/封禁",
            "account_status_at": result.get("checked_at") or now,
            "codex_status": "deactivated",
            "codex_error": result.get("error") or "账号已删除/停用/封禁",
        })

    if ok:
        token = str(result.get("access_token") or "").strip()
        if token:
            changes["access_token"] = token
            from core.accounts.plans.client import token_claims

            claims = token_claims(token)
            changes["token_expires_at"] = claims.get("token_expires_at")
            changes["token_expired"] = claims.get("token_expired")
        session = result.get("session") or {}
        if isinstance(session, dict) and session.get("accessToken"):
            changes["chatgpt_session"] = json.dumps(session, ensure_ascii=False)
        user = session.get("user") or {}
        session_account = session.get("account") or {}
        if user.get("id"):
            changes["user_id"] = user.get("id")
        if user.get("name") is not None:
            changes["user_name"] = user.get("name")
        if session_account.get("planType"):
            changes["plan_type"] = session_account.get("planType")
        if session.get("expires"):
            changes["expires_at"] = session.get("expires")
        if result.get("device_id"):
            changes["device_id"] = result.get("device_id")
        if result.get("proxy_used"):
            changes["live_check_proxy_used"] = result.get("proxy_used")
        changes["live_check_error"] = None
    updated = _patch_account(int(acc_id), changes, conn=conn)
    if updated and status == "deactivated":
        # 注意：原 account 变量在 ok=True 分支中被 session.get("account") 覆盖；
        # 实际上 status == "deactivated" 时 ok 通常为 False，这里先在上方保留原 email。
        mark_codex_account_deactivated(
            str(account.get("email") or ""),
            str(result.get("error") or "account_deactivated"),
            checked_at=str(result.get("checked_at") or now),
            **({"conn": conn} if conn is not None else {}),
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
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT 1 FROM {operation._table('operation_runs')} run "
                f"JOIN {operation._table('operation_tasks')} task ON task.id=run.task_id "
                "WHERE (run.account_id=%s OR task.account_id=%s OR LOWER(task.email_snapshot)=LOWER(%s)) "
                "AND run.status IN ('queued','running','cancelling','settling','stopping','waiting') LIMIT 1",
                (int(acc_id), int(acc_id), str(account.get("email") or "")),
            )
            if cur.fetchone():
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
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT * FROM {postgres_store.qualified(record_store.CODEX_CREDENTIALS.name)} "
                "WHERE LOWER(BTRIM(email))=LOWER(BTRIM(%s)) ORDER BY id FOR UPDATE",
                (str(account.get("email") or ""),),
            )
            credentials = [record_store.merge_row(record_store.CODEX_CREDENTIALS, row) for row in cur.fetchall()]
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


def _locked_account_by_id(conn, account_id: int) -> dict | None:
    table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT * FROM {table} WHERE id=%s FOR UPDATE",
            (int(account_id),),
        )
        return record_store.merge_row(record_store.ACCOUNTS, cur.fetchone())


def claim_account_email_change(
    acc_id: int,
    source: str,
    trigger: str = "manual",
    new_email: str | None = None,
) -> bool:
    """Atomically reserve the account-side email-change projection.

    The durable operation unique index remains the primary conflict fence;
    this projection gives account readers a safe, low-sensitivity status while
    the worker is running.
    """
    now = _now()
    changes = {
        "email_change_status": "queued",
        "email_change_source": str(source or "").strip().lower(),
        "email_change_trigger": str(trigger or "manual"),
        "email_change_queued_at": now,
        "email_change_started_at": None,
        "email_change_completed_at": None,
        "email_change_error": None,
        "email_change_target": str(new_email or "").strip() or None,
        "updated_at": now,
    }
    return _claim_account_stage(acc_id, "email_change", changes, require_alive=True)


def mark_account_email_change_running(
    acc_id: int,
    new_email: str | None = None,
    *,
    source: str | None = None,
) -> bool:
    """Move a claimed email-change projection to the running state."""
    now = _now()
    changes = {
        "email_change_status": "running",
        "email_change_started_at": now,
        "email_change_error": None,
        "updated_at": now,
    }
    if new_email is not None:
        changes["email_change_target"] = str(new_email or "").strip() or None
    if source is not None:
        changes["email_change_source"] = str(source or "").strip().lower()
    return _mark_account_stage_running(acc_id, "email_change", changes)


def finish_account_email_change(
    acc_id: int,
    *,
    ok: bool,
    new_email: str | None = None,
    source: str | None = None,
    material_line: str | None = None,
    access_token: str | None = None,
    error: str | None = None,
    outcome: str | None = None,
) -> bool:
    """Atomically finish an email change under a PostgreSQL row lock.

    ``original_email_line`` is immutable account provenance.  New mailbox
    material is retained separately for the private account export path.  A
    token obtained by the same Recent Login transaction may be supplied so the
    confirmed email change and the usable post-change session are committed
    together; callers that omit it retain the legacy invalidation behavior.
    """
    target = str(new_email or "").strip()
    status = "success" if ok else str(outcome or "failed").strip().lower()
    if status not in {"success", "failed", "attention_required", "request_unknown"}:
        status = "failed"
    now = _now()
    table = postgres_store.qualified(record_store.ACCOUNTS.name)
    with record_store.transaction() as conn:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        row = _locked_account_by_id(conn, int(acc_id))
        if row is None:
            return False
        old_email = str(row.get("email") or "").strip()
        changes: dict[str, Any] = {
            "email_change_status": status,
            "email_change_completed_at": now,
            "email_change_error": None if ok else str(error or "")[:500],
            "updated_at": now,
        }
        if source is not None:
            changes["email_change_source"] = str(source or "").strip().lower()
        if target:
            changes["email_change_target"] = target
        if not ok:
            record_store.patch_row(record_store.ACCOUNTS, int(acc_id), changes, conn=conn)
            return True
        if not target:
            raise ValueError("邮箱换绑成功写回缺少新邮箱")
        normalized_token = str(access_token or "").strip()
        if access_token is not None and not normalized_token:
            raise ValueError("邮箱换绑成功写回缺少 access_token")
        with conn.cursor() as cur:
            cur.execute(
                f"SELECT id FROM {table} WHERE lower(email)=lower(%s) AND id<>%s FOR UPDATE",
                (target, int(acc_id)),
            )
            if cur.fetchone() is not None:
                raise ValueError("新邮箱已被其它账号占用")

        # Preserve the original source line even for imported historical rows
        # that did not populate original_email_line at registration time.
        if not str(row.get("original_email_line") or "").strip():
            changes["original_email_line"] = old_email
        changes.update({
            "email": target,
            "email_source": str(source or row.get("email_source") or "").strip().lower() or None,
            "live_check_status": None,
            "live_check_ok": False,
            "live_check_error": None,
            "live_checked_at": None,
        })
        if normalized_token:
            from core.accounts.plans.client import token_claims

            claims = token_claims(normalized_token)
            changes.update({
                "access_token": normalized_token,
                "token_expires_at": claims.get("token_expires_at"),
                "token_expired": claims.get("token_expired"),
            })
        else:
            # Preserve the historical API behavior for maintenance callers
            # that intentionally omit a replacement token.
            changes.update({
                "access_token": None,
                "token_expires_at": None,
                "token_expired": None,
            })
        if material_line is not None:
            changes["email_change_material_line"] = str(material_line or "")
        from core.email.derivation import mark_registered
        from core.storage.email import address_allocations as email_address_allocations

        target_binding_id = mark_registered(target, int(acc_id), conn=conn)
        changes["email_address_id"] = target_binding_id
        if target.lower() != old_email.lower():
            changes.update(facts_for_address(target, source=str(source or ""), conn=conn))
        record_store.patch_row(record_store.ACCOUNTS, int(acc_id), changes, conn=conn)
        old_binding = email_address_allocations.find_allocation(address=old_email, conn=conn) if old_email else None
        if old_binding is not None and old_email.lower() != target.lower():
            email_address_allocations.mark_allocation_state(int(old_binding["id"]), "replaced", account_id=int(acc_id), conn=conn)
        old_source = str(row.get("email_source") or "").strip().lower()
        old_pool_spec = _POOL_SOURCE_SPECS.get(old_source)
        if old_pool_spec is not None and old_email:
            old_pool_row = _locked_row_by_email(conn, old_pool_spec, old_email)
            if old_pool_row is not None:
                record_store.patch_row(
                    old_pool_spec,
                    int(old_pool_row["id"]),
                    {
                        "status": "replaced",
                        "used_at": old_pool_row.get("used_at") or now,
                        "registered_account_id": old_pool_row.get("registered_account_id") or int(acc_id),
                        "replaced_at": now,
                        "note": "邮箱已换绑，原邮箱不再释放为可用",
                    },
                    conn=conn,
                )
    return True
