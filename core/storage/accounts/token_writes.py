"""账号令牌元数据和会话的写入。"""
from __future__ import annotations

import json

from core.storage import records as record_store
from core.storage._common import (
    _locked_row_by_email,
    _now,
)
from core.storage.accounts import credentials
from core.storage.accounts.credential_writes import _account_extra


def update_account_token_metadata(acc_id: int, access_token: str) -> bool:
    """只同步当前 AT 的 JWT 到期信息，不改动账号状态或 Token 内容。"""
    return credentials.sync_metadata(int(acc_id), access_token)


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
    with record_store.transaction() as conn:
        row = _locked_row_by_email(conn, record_store.ACCOUNTS, normalized_email)
        if row is None:
            return False
        account_id = int(row["id"])
        extra = _account_extra(row)
        extra["registration_checkpoint"] = "registered"
        extra.pop("registration_pending_reason", None)
        saved = credentials.save_session(
            account_id, normalized_token, expires_at=expires_at,
            session_info=chatgpt_session, conn=conn,
        )
        if not saved:
            raise RuntimeError("账号会话凭据写回失败")
        changed = record_store.patch_row(record_store.ACCOUNTS, account_id, {
            "extra_json": json.dumps(extra, ensure_ascii=False), "updated_at": _now(),
        }, conn=conn)
        if not changed:
            raise RuntimeError("账号会话检查点写回失败")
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
    changed = 0
    for acc_id, token in tokens.items():
        row = record_store.get_row(record_store.ACCOUNTS, acc_id)
        if row is None or str(row.get("access_token") or "").strip() != token:
            continue
        claims = token_claims(token)
        if (row.get("token_expires_at") == claims.get("token_expires_at")
                and row.get("token_expired") == claims.get("token_expired")
                and row.get("token_metadata_revision") == row.get("token_revision")):
            continue
        changed += bool(credentials.sync_metadata(acc_id, token))
    return changed
