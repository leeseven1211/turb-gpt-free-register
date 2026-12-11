"""账号令牌元数据和会话的写入。"""
from __future__ import annotations

import json

from core.storage import records as record_store
from core.storage._common import (
    _now,
)
from core.storage.accounts.credential_writes import _mutate_account_extra


def update_account_token_metadata(acc_id: int, access_token: str) -> bool:
    """只同步当前 AT 的 JWT 到期信息，不改动账号状态或 Token 内容。"""
    from core.accounts.plans.client import token_claims

    claims = token_claims(access_token)
    row = record_store.get_row(record_store.ACCOUNTS, int(acc_id))
    if row is None or str(row.get("access_token") or "").strip() != str(access_token or "").strip():
        return False
    expires_at = claims.get("token_expires_at")
    expired = claims.get("token_expired")
    if row.get("token_expires_at") == expires_at and row.get("token_expired") == expired:
        return True   # 内容没变就不写，避免无谓地触发一次兼容导出
    changed = record_store.claim_row(
        record_store.ACCOUNTS,
        acc_id,
        changes={
            "token_expires_at": expires_at,
            "token_expired": expired,
            "updated_at": _now(),
        },
        guard="BTRIM(COALESCE(data->>'access_token', '')) = %s",
        guard_params=(str(access_token or "").strip(),),
    )
    return changed


def update_account_session(
    email: str,
    access_token: str,
    *,
    expires_at: str | None = None,
    chatgpt_session: dict | None = None,
) -> bool:
    """保存重新登录取得的新 ChatGPT 会话，并把注册检查点推进到已注册。

    账号配置补跑过去只在浏览器里取得 session，却没有写回本地，导致任务显示成功而
    账号仍无 Token。这里作为所有账号级重新登录的统一收口，保留原密码/2FA 信息，
    只更新会话字段和注册检查点。
    """
    normalized_email = str(email or "").strip()
    normalized_token = str(access_token or "").strip()
    if not normalized_email or not normalized_token:
        return False
    from core.accounts.plans.client import token_claims

    claims = token_claims(normalized_token)
    account_id = None

    def mutate(row, extra):
        nonlocal account_id
        account_id = int(row["id"])
        extra["registration_checkpoint"] = "registered"
        extra.pop("registration_pending_reason", None)
        return {
            "access_token": normalized_token,
            "expires_at": expires_at if expires_at is not None else row.get("expires_at"),
            "token_expires_at": claims.get("token_expires_at"),
            "token_expired": claims.get("token_expired"),
            **(
                {"chatgpt_session": json.dumps(chatgpt_session, ensure_ascii=False)}
                if isinstance(chatgpt_session, dict)
                else {}
            ),
        }

    changed = _mutate_account_extra(normalized_email, mutate)
    if changed:
        from core.storage import db_legacy

        jobs = record_store.list_rows(
            record_store.JOBS,
            where='"account_id"=%s OR lower("email")=lower(%s)',
            params=(account_id, normalized_email),
            order_by="id",
        )
        for job in jobs:
            db_legacy._sync_operation_job(int(job["id"]))
    return changed


def sync_account_token_metadata(items: list[tuple[int, str]]) -> int:
    """批量回填 AT 到期信息，只 patch 仍持有该 Token 的目标账号。"""
    from core.accounts.plans.client import token_claims

    tokens = {int(acc_id): str(token or "").strip() for acc_id, token in items if str(token or "").strip()}
    if not tokens:
        return 0
    changed = 0
    for acc_id, token in tokens.items():
        row = record_store.get_row(record_store.ACCOUNTS, acc_id)
        if row is None or str(row.get("access_token") or "").strip() != token:
            continue
        claims = token_claims(token)
        expires_at = claims.get("token_expires_at")
        expired = claims.get("token_expired")
        if row.get("token_expires_at") == expires_at and row.get("token_expired") == expired:
            continue
        if record_store.claim_row(
            record_store.ACCOUNTS,
            acc_id,
            changes={
                "token_expires_at": expires_at,
                "token_expired": expired,
                "updated_at": _now(),
            },
            guard="data->>'access_token' = %s",
            guard_params=(token,),
        ):
            changed += 1
    return changed
