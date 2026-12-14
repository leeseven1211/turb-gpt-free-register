"""同步 iCloud HME 别名快照并保留本地领取与关闭事实。"""
from __future__ import annotations

from core.storage.email.service_fact_work import publication_work

from typing import Any

from core.storage import (
    postgres as postgres_store,
)
from core.storage import (
    records as record_store,
)
from core.storage._common import (
    _locked_row_by_email,
    _now,
)
from sqlalchemy import select
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session


def sync_icloud_hide_aliases(aliases: list[dict], account_id: str, *, full_snapshot: bool = True) -> dict:
    """把 sidecar 返回的 HME 别名同步到本地池，保留本地领取/失败状态。"""
    record_store.init()
    account_key = str(account_id or "").strip()
    now = _now()
    inserted = updated = disabled = 0
    remote_emails: set[str] = set()
    with record_store.transaction() as conn:
        from core.storage.email.validity import lock_email_validity

        lock_email_validity(conn, shared=True)
        group_scope_key = f"icloud_account:{account_key}"
        model = record_model(record_store.ICLOUD_HIDE_POOL)
        scopes = model.data['email_invalid_scopes']
        statement = select(scopes[group_scope_key]).where(model.account_id == account_key,
            model.data['email_invalid'].astext == 'true', scopes.has_key(group_scope_key)).order_by(
                model.updated_at.desc(), model.id.desc()).limit(1)
        with orm_session(conn) as session:
            group_scope = session.scalar(statement)
        for raw in aliases or []:
            email = str(raw.get("email") or "").strip()
            if not email or "@" not in email:
                continue
            normalized_email = email.lower()
            remote_emails.add(normalized_email)
            active = bool(raw.get("active", True))

            # 与 insert_account 使用同一个业务键，避免同步恰好跨过账号创建提交
            # 时把已注册别名误判成 available。
            record_store.advisory_xact_lock(conn, f"registered-account:{normalized_email}")
            registered = record_store.get_row_by(
                record_store.ACCOUNTS, "email", email, lower=True, conn=conn,
            ) is not None
            row = _locked_row_by_email(conn, record_store.ICLOUD_HIDE_POOL, email)
            if row is None:
                status = "used" if registered else ("available" if active else "disabled")
                payload = {
                    "email": email,
                    "status": status,
                    "used_at": now if status == "used" else None,
                    "note": None,
                    "account_id": account_key,
                    "anonymous_id": str(raw.get("anonymousId") or raw.get("anonymous_id") or "").strip(),
                    "label": str(raw.get("label") or "").strip(),
                    "forward_to_email": str(raw.get("forwardToEmail") or raw.get("forward_to_email") or "").strip(),
                    "remote_created_at": str(raw.get("createdAt") or raw.get("created_at") or "").strip(),
                    "remote_active": active,
                    "synced_at": now,
                }
                # 只继承副号整体失效依据，单账号标记不向同副号新别名扩散。
                if isinstance(group_scope, dict):
                    payload.update({
                        "email_invalid": True,
                        "email_invalid_reason": group_scope.get("reason") or "",
                        "email_invalid_source": group_scope.get("source") or "manual",
                        "email_invalid_at": group_scope.get("at") or now,
                        "email_invalid_email": email,
                        "email_invalid_scopes": {group_scope_key: dict(group_scope)},
                    })
                row_id = record_store.insert_row(
                    record_store.ICLOUD_HIDE_POOL, payload, conn=conn,
                )
                row = {**payload, "id": row_id}
                from core.email.email_butler import service_facts

                service_facts.enqueue_import("icloud_hide", row, conn=publication_work(conn), final_status=status)
                row["status"] = "pending_sync"
                inserted += 1
            else:
                updated += 1

            changes: dict[str, Any] = {
                "account_id": account_key,
                "anonymous_id": str(raw.get("anonymousId") or raw.get("anonymous_id") or "").strip(),
                "label": str(raw.get("label") or "").strip(),
                "forward_to_email": str(raw.get("forwardToEmail") or raw.get("forward_to_email") or "").strip(),
                "remote_created_at": str(raw.get("createdAt") or raw.get("created_at") or "").strip(),
                "remote_active": active,
                "synced_at": now,
            }
            remove_data_keys: tuple[str, ...] = ()
            if registered and row.get("status") != "pending_sync":
                changes.update({
                    "status": "used",
                    "used_at": row.get("used_at") or now,
                })
                remove_data_keys = ("disabled_reason",)
            elif not active and row.get("status") == "available":
                changes.update({
                    "status": "disabled",
                    "disabled_reason": "remote_inactive",
                })
                disabled += 1
            elif (
                active
                and row.get("status") == "disabled"
                and (
                    row.get("disabled_reason") in {"remote_inactive", "remote_missing"}
                    # Older forward-target compatibility checks disabled the
                    # row without recording a reason. Once the remote alias
                    # is active again, treat that legacy route-only state as
                    # recoverable; explicit/manual disables remain disabled.
                    or (not row.get("disabled_reason") and not row.get("note"))
                )
            ):
                changes.update({
                    "status": "available",
                    "used_at": None,
                })
                remove_data_keys = ("disabled_reason",)
            record_store.patch_row(
                record_store.ICLOUD_HIDE_POOL,
                int(row["id"]),
                changes,
                conn=conn,
                remove_data_keys=remove_data_keys,
            )

        if full_snapshot:
            existing_rows = record_store.list_rows(
                record_store.ICLOUD_HIDE_POOL,
                where='"account_id" = %s',
                params=(account_key,),
                order_by="id",
                conn=conn,
            )
            for row in existing_rows:
                if str(row.get("email") or "").strip().lower() in remote_emails:
                    continue
                if row.get("status") == "available":
                    record_store.patch_row(
                        record_store.ICLOUD_HIDE_POOL,
                        int(row["id"]),
                        {
                            "status": "disabled",
                            "disabled_reason": "remote_missing",
                            "remote_active": False,
                            "synced_at": now,
                        },
                        conn=conn,
                    )
                    disabled += 1

    return {
        "inserted": inserted,
        "updated": updated,
        "disabled": disabled,
        "total": record_store.count_rows(record_store.ICLOUD_HIDE_POOL),
    }
