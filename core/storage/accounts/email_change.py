"""账号邮箱换绑占用、状态和结果写回。"""
from __future__ import annotations

from typing import Any
from sqlalchemy import func, select
from core.storage.orm.record_entities import entity_row, record_model
from core.storage.orm.session import orm_session

from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import _POOL_SOURCE_SPECS, _locked_row_by_email, _now
from core.storage.accounts.stage_claims import _claim_account_stage, _mark_account_stage_running


def _locked_account_by_id(conn, account_id: int) -> dict | None:
    model = record_model(record_store.ACCOUNTS)
    with orm_session(conn) as session:
        row = session.scalar(select(model).where(model.id == int(account_id)).with_for_update())
        return record_store.merge_row(record_store.ACCOUNTS, entity_row(record_store.ACCOUNTS, row)) if row is not None else None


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
        model = record_model(record_store.ACCOUNTS)
        statement = select(model.id).where(func.lower(model.email) == func.lower(target), model.id != int(acc_id)).with_for_update()
        with orm_session(conn) as session:
            if session.scalar(statement) is not None:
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
        from core.storage.email.allocation_registration import mark_registered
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
