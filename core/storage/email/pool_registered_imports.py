"""服务永久事实确认后的已注册账号导入。"""
from __future__ import annotations

import json
from contextlib import nullcontext

from core.storage import (
    compat_export,
)
from core.storage import (
    records as record_store,
)
from core.storage.accounts import credentials
from core.storage._common import (
    _locked_row_by_email,
    _now,
)
from core.storage.email.pool_material import (
    _generic_api_email_line,
    _outlook_line,
)


def import_registered_email_accounts(
    records: list[dict],
    source: str | None,
    *,
    _service_fact_confirmed=False,
    _conn=None,
) -> tuple[int, int]:
    """
    把邮箱素材直接导入为“已注册成功账号”，用于跳过注册、直接在账号页补跑 Codex 授权。

    source:
      - outlook: records 元素 {email,password,client_id,refresh_token[,access_token,totp_secret]}
      - generic_api: records 元素 {email,code_url[,access_token,totp_secret]}

    返回 (已接收数, 跳过数)。中央永久事实确认前保留 pending_sync；确认后才新增账号并标记 used。
    """
    source = (source or "").strip().lower()
    if source not in ("outlook", "generic_api"):
        raise ValueError("source 必须显式传入 outlook / generic_api")
    if not _service_fact_confirmed:
        from core.storage.email.local_imports import import_resources

        return import_resources(records, source=source, _as_registered=True)

    record_store.init()
    inserted = skipped = 0
    generic_changed = False
    import_note = "导入为已注册账号，用于 Codex 授权"
    with (nullcontext(_conn) if _conn is not None else record_store.transaction()) as conn:
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        for raw in records:
            email = (raw.get("email") or "").strip()
            if not email:
                skipped += 1
                continue

            # 账号唯一性与对应邮箱池的状态变更必须一起判定；事务级业务键锁住
            # 跨进程的“检查后插入”窗口，数据库 identity 负责生成新 ID。
            pool_spec = record_store.GENERIC_API_POOL if source == "generic_api" else record_store.OUTLOOK_POOL
            pool_row = _locked_row_by_email(conn, pool_spec, email)
            record_store.advisory_xact_lock(conn, f"registered-account:{email.lower()}")
            from core.storage.email import address_allocations as email_address_allocations

            if email_address_allocations.find_allocation(address=email, conn=conn) is not None:
                skipped += 1
                continue
            if _locked_row_by_email(conn, record_store.ACCOUNTS, email) is not None:
                skipped += 1
                continue

            now = _now()
            original_line = email
            if source == "generic_api":
                code_url = (raw.get("code_url") or raw.get("url") or "").strip()
                if not code_url:
                    skipped += 1
                    continue
                pool_changes = {
                    "code_url": code_url,
                    "status": "used",
                    "used_at": (pool_row or {}).get("used_at") or now,
                    "completed_at": (pool_row or {}).get("completed_at") or now,
                    "note": (pool_row or {}).get("note") or import_note,
                }
                if pool_row is None:
                    pool_payload = {"email": email, **pool_changes, "imported_at": now}
                    pool_id = record_store.insert_row(pool_spec, pool_payload, conn=conn)
                    pool_row = {**pool_payload, "id": pool_id}
                else:
                    pool_row = {**pool_row, **pool_changes}
                original_line = _generic_api_email_line(pool_row)
            else:
                password = (raw.get("password") or "").strip()
                client_id = (raw.get("client_id") or raw.get("clientId") or "").strip()
                refresh_token = (raw.get("refresh_token") or raw.get("refreshToken") or "").strip()
                if not (password and client_id and refresh_token):
                    skipped += 1
                    continue
                pool_changes = {
                    "password": password,
                    "client_id": client_id,
                    "refresh_token": refresh_token,
                    "status": "used",
                    "used_at": (pool_row or {}).get("used_at") or now,
                    "completed_at": (pool_row or {}).get("completed_at") or now,
                    "note": (pool_row or {}).get("note") or import_note,
                }
                if pool_row is None:
                    pool_payload = {"email": email, **pool_changes, "imported_at": now}
                    pool_id = record_store.insert_row(pool_spec, pool_payload, conn=conn)
                    pool_row = {**pool_payload, "id": pool_id}
                else:
                    pool_row = {**pool_row, **pool_changes}
                original_line = _outlook_line(pool_row)

            access_token = (raw.get("access_token") or raw.get("token") or "").strip()
            totp_secret = (raw.get("totp_secret") or raw.get("totp") or "").strip() or None
            account = {
                "email": email,
                "created_at": now,
                "totp_secret": totp_secret,
                "user_id": raw.get("user_id"),
                "user_name": raw.get("user_name") or "Imported Account",
                "plan_type": raw.get("plan_type"),
                "expires_at": raw.get("expires_at"),
                "device_id": raw.get("device_id"),
                "proxy_used": raw.get("proxy_used"),
                "email_source": source,
                "extra_json": json.dumps({"imported_registered": True}, ensure_ascii=False),
                "codex_status": raw.get("codex_status") or "",
                "codex_error": raw.get("codex_error"),
                "updated_at": now,
                "original_email_line": original_line,
            }
            if source == "outlook":
                account.update({
                    "password": pool_row.get("password"),
                    "client_id": pool_row.get("client_id"),
                    "refresh_token": pool_row.get("refresh_token"),
                })
            email_facts = facts_for_address(email, source=source, conn=conn)
            if email_facts["email_invalid"]:
                account.update(email_facts)
            account_id = record_store.insert_row(record_store.ACCOUNTS, account, conn=conn)
            if not credentials.save_session(account_id, access_token, expires_at=raw.get("expires_at"), conn=conn):
                raise RuntimeError("导入账号凭据保存失败")

            pool_changes.update({
                "registered_account_id": account_id,
                "access_token": access_token,
            })
            if totp_secret:
                pool_changes["totp_secret"] = totp_secret
            record_store.patch_row(pool_spec, int(pool_row["id"]), pool_changes, conn=conn)
            inserted += 1
            if source != "outlook":
                generic_changed = True

    if generic_changed:
        compat_export.schedule("generic_api_emails")
    return inserted, skipped
