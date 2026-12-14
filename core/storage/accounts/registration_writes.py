"""注册账号落库与注册代理事实的写入。"""
from __future__ import annotations

import json
from typing import Any

from core.storage import records as record_store
from core.storage._common import (
    _locked_row_by_email,
    _now,
    _patch_account,
)
from core.storage.accounts.credential_writes import _account_extra


def insert_account(
    *,
    email: str,
    access_token: str,
    totp_secret: str | None = None,
    user_id: str | None = None,
    user_name: str | None = None,
    plan_type: str | None = None,
    expires_at: str | None = None,
    device_id: str | None = None,
    proxy_used: str | None = None,
    email_source: str | None = None,
    extra: dict | None = None,
    chatgpt_session: dict | None = None,
    codex_status: str | None = None,   # success / failed / skipped / missing
    codex_error: str | None = None,    # 失败原因（仅 codex_status=failed 时有意义）
) -> int:
    """插入或更新注册成功账号，并在同一事务中收口关联邮箱素材。"""
    normalized_email = str(email or "").strip()
    if not normalized_email:
        raise ValueError("账号邮箱不能为空")

    # transaction() 自身也会防御性 init，但这里显式初始化保证新 worktree/新
    # schema 的首个查询不会在 _locked_row_by_email 处撞到尚未创建的表。
    record_store.init()
    with record_store.transaction() as conn:
        from core.storage.email.pool_repository import outlook_line
        from core.storage.email.validity import facts_for_address, lock_email_validity

        lock_email_validity(conn, shared=True)
        # 删除与注册成功共用池行→地址锁顺序，避免并发删除时互相等待。
        outlook_row = _locked_row_by_email(conn, record_store.OUTLOOK_POOL, normalized_email)
        record_store.advisory_xact_lock(conn, f"registered-account:{normalized_email.lower()}")
        existing = _locked_row_by_email(conn, record_store.ACCOUNTS, normalized_email)
        if (
            existing
            and not str(access_token or "").strip()
            and str(existing.get("access_token") or "").strip()
        ):
            raise RuntimeError("拒绝用空 access_token 覆盖已有 access token")
        now = _now()
        changes: dict[str, Any] = {
            "access_token": access_token,
            "updated_at": now,
        }
        optional = {
            "totp_secret": totp_secret,
            "user_id": user_id,
            "user_name": user_name,
            "plan_type": plan_type,
            "expires_at": expires_at,
            "device_id": device_id,
            "proxy_used": proxy_used,
            "email_source": email_source,
            "codex_status": codex_status,
            "codex_error": codex_error,
        }
        changes.update({key: value for key, value in optional.items() if value is not None})
        if extra:
            merged_extra = {**_account_extra(existing or {}), **extra}
            # A final registration checkpoint is authoritative for 2FA.  The
            # intermediate checkpoint intentionally leaves this marker behind,
            # but a later success must remove it instead of preserving stale
            # derived state through the generic metadata merge.
            twofa = extra.get("twofa")
            if isinstance(twofa, dict) and str(twofa.get("status") or "").strip().lower() == "success":
                merged_extra.pop("totp_setup_pending", None)
            changes["extra_json"] = json.dumps(
                merged_extra, ensure_ascii=False,
            )
        if chatgpt_session is not None:
            if not isinstance(chatgpt_session, dict):
                raise TypeError("chatgpt_session 必须是 /api/auth/session 返回的对象")
            changes["chatgpt_session"] = json.dumps(
                chatgpt_session, ensure_ascii=False,
            )

        if access_token:
            # expires_at 是 ChatGPT Session 到期时间；AT 自身到期时间来自 JWT exp，
            # 两者分开保存，避免页面和刷新调度误判。
            from core.accounts.plans.client import token_claims

            claims = token_claims(access_token)
            changes["token_expires_at"] = claims.get("token_expires_at")
            changes["token_expired"] = claims.get("token_expired")

        if outlook_row is not None:
            changes.update({
                "password": outlook_row.get("password"),
                "client_id": outlook_row.get("client_id"),
                "refresh_token": outlook_row.get("refresh_token"),
                "original_email_line": outlook_line(outlook_row),
            })

        if existing is None:
            email_facts = facts_for_address(normalized_email, source=str(email_source or ""), conn=conn)
            if email_facts["email_invalid"]:
                changes.update(email_facts)
            account_payload = {"email": normalized_email, "created_at": now, **changes}
            row_id = record_store.insert_row(record_store.ACCOUNTS, account_payload, conn=conn)
        else:
            row_id = int(existing["id"])
            record_store.patch_row(
                record_store.ACCOUNTS, row_id, changes, conn=conn,
            )

        from core.storage.email.allocation_registration import mark_registered

        address_id = mark_registered(normalized_email, row_id, conn=conn)
        if address_id is not None:
            record_store.patch_row(record_store.ACCOUNTS, row_id, {"email_address_id": address_id}, conn=conn)

        if outlook_row is not None:
            pool_changes: dict[str, Any] = {
                "status": "tombstone" if outlook_row.get("status") == "tombstone" else "used",
                "used_at": outlook_row.get("used_at") or now,
                "registered_account_id": row_id,
                "access_token": access_token,
                "completed_at": now,
            }
            if totp_secret:
                pool_changes["totp_secret"] = totp_secret
            record_store.patch_row(
                record_store.OUTLOOK_POOL, int(outlook_row["id"]), pool_changes, conn=conn,
            )

    return row_id


def update_account_registration_proxy(
    acc_id: int,
    *,
    provider: str | None = None,
    region: str | None = None,
) -> bool:
    """保存账号注册时的代理来源和实际出口国家，供后续账号功能按地区申请新租约。"""
    if record_store.get_row(record_store.ACCOUNTS, int(acc_id)) is None:
        return False
    changes: dict[str, Any] = {"updated_at": _now()}
    if provider is not None:
        changes["registration_proxy_provider"] = str(provider or "").strip() or None
    if region is not None:
        normalized = str(region or "").strip().upper()
        changes["registration_proxy_region"] = normalized if len(normalized) == 2 else None
    return _patch_account(int(acc_id), changes)
