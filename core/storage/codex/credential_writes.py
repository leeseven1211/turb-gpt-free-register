"""Codex 凭证身份归并、保存和删除。"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from sqlalchemy import func, select

from core.storage import postgres as postgres_store, records as record_store
from core.storage._common import _LOCK, _now
from core.storage.codex.credential_reads import _validate_codex_filename
from core.storage.codex.workspace_metadata import workspace_metadata_changes
from core.storage.orm.record_entities import record_model
from core.storage.orm.session import orm_session


_CODEX_PLANS = {"free", "plus", "team", "pro", "enterprise"}


def _existing_credential(conn, identity):
    """在身份 advisory lock 内锁定原凭证；排序、投影和锁序保持不变。"""
    model = record_model(record_store.CODEX_CREDENTIALS)
    statement = select(
        model.id, model.account_id, model.email,
        model.data['workspace_name'].astext.label('workspace_name'),
        model.data['name_source'].astext.label('name_source'),
    )
    if identity[0] == 'account_id':
        statement = statement.where(model.account_id == identity[1])
    elif identity[0] == 'account_email':
        statement = statement.where(model.account_id == identity[1],
            func.lower(func.btrim(func.coalesce(model.email, ''))) == identity[2])
    else:
        statement = statement.where(
            func.lower(func.coalesce(model.email, '')) == func.lower(identity[1]),
            func.lower(func.coalesce(model.plan, '')) == func.lower(identity[2]),
        )
    statement = statement.order_by(model.updated_at.desc(), model.id.desc()).limit(1).with_for_update()
    with orm_session(conn) as session:
        row = session.execute(statement).mappings().first()
        return dict(row) if row is not None else None

def _codex_identity(filename: str, content: dict) -> tuple[str, str]:
    without_prefix = Path(filename).stem.removeprefix("codex-")
    parts = without_prefix.rsplit("-", 1)
    inferred_plan = parts[1].lower() if len(parts) == 2 and parts[1].lower() in _CODEX_PLANS else ""
    fallback_email = parts[0] if inferred_plan else without_prefix
    return str(content.get("email") or fallback_email), inferred_plan


def _codex_payload(filename: str, content: dict) -> dict:
    from core.codex.token_refresh_service import oauth_metadata

    rendered = json.dumps(content, ensure_ascii=False, indent=2) + "\n"
    email, plan = _codex_identity(filename, content)
    oauth = oauth_metadata(content)
    now = _now()
    return {
        "filename": filename,
        "email": email,
        "plan": plan,
        "account_id": str(content.get("account_id") or ""),
        "mtime": now,
        "updated_at": now,
        "oauth_status": oauth.get("oauth_status"),
        "oauth_expires_at": oauth.get("oauth_expires_at"),
        # 写入全新的 OAuth 凭证代表完整授权已经成功完成；清掉此前
        # refresh_token 失效留下的重授权标记，避免新凭证仍被显示为“需重授权”。
        # 这些字段位于 JSONB 中，upsert 时会用 null 覆盖旧值。
        "oauth_refresh_attempted_at": None,
        "oauth_refresh_error": None,
        "content": content,
        "type": content.get("type", "codex"),
        "last_refresh": content.get("last_refresh", ""),
        "expired": content.get("expired", ""),
        "access_token_preview": str(content.get("access_token") or "")[:32],
        "size": len(rendered.encode("utf-8")),
        "oauth_seconds_left": oauth.get("oauth_seconds_left"),
        "oauth_refreshable": oauth.get("oauth_refreshable"),
        "oauth_auto_refresh": oauth.get("oauth_auto_refresh"),
    }


def _codex_is_shared_workspace(filename_plan: str, content: dict) -> bool:
    """仅以明确的共享套餐标识区分 workspace；保留普通账号的更名语义。"""
    from core.codex.workspace_policy import _decode_jwt_payload

    shared_plans = {"team", "enterprise"}
    plans = (filename_plan, content.get("plan_type"), content.get("chatgpt_plan_type"))
    if any(str(plan or "").strip().lower() in shared_plans for plan in plans):
        return True
    for token_name in ("id_token", "access_token"):
        claims = _decode_jwt_payload(content.get(token_name))
        auth = claims.get("https://api.openai.com/auth")
        auth = auth if isinstance(auth, dict) else {}
        if str(auth.get("chatgpt_plan_type") or "").strip().lower() in shared_plans:
            return True
    return False


def _codex_identity_lock_key(filename: str, content: dict) -> tuple[str, tuple[Any, ...]]:
    """返回 Codex 凭证的大小写不敏感身份和数据库锁参数。"""
    email, plan = _codex_identity(filename, content)
    account_id = str(content.get("account_id") or "").strip()
    if account_id:
        # Team/enterprise 的 account_id 是共享 workspace，必须再区分成员。
        # 锁仍按 workspace 获取，与旧 account_id 分支共用以避免混合并发。
        if _codex_is_shared_workspace(plan, content):
            return f"codex-account:{account_id}", ("account_email", account_id, email.strip().lower())
        return f"codex-account:{account_id}", ("account_id", account_id)
    plan = str(plan or "").strip().lower()
    return f"codex-email:{email.strip().lower()}:{plan}", ("email_plan", email, plan)


def _upsert_codex_credential_record(filename: str, content: dict) -> int:
    """按账号身份原子保存凭证，并保留 OAuth 返回的邮箱大小写。"""
    from core.storage.accounts import account_is_deactivated

    payload = _codex_payload(filename, content)
    lock_key, identity = _codex_identity_lock_key(filename, content)

    with record_store.transaction() as conn, conn.cursor() as cur:
        # 同一账号的不同邮箱大小写会映射到同一 advisory lock，避免两个授权
        # worker 同时查不到旧记录后各自插入一行。
        cur.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (lock_key,))
        existing = _existing_credential(conn, identity)
        account = record_store.get_row_by(
            record_store.ACCOUNTS,
            "email",
            payload.get("email") or "",
            lower=True,
            conn=conn,
        )
        payload.update(workspace_metadata_changes(
            content, existing, shared_workspace=identity[0] == "account_email", account=account, conn=conn,
        ))
        account_deactivated = account_is_deactivated(account)
        account_reason = str((account or {}).get("account_status_reason") or "account_deactivated").strip()[:500]
        if account_deactivated:
            payload.update({
                "oauth_status": "deactivated",
                "oauth_account_status": "deactivated",
                "oauth_account_status_reason": account_reason,
                "oauth_account_status_at": (account or {}).get("account_status_at") or _now(),
                "oauth_reauth_required": True,
                "oauth_refresh_error": account_reason,
            })
        if existing:
            # 不带 created_at，避免一次重新授权把原始创建时间改掉；其余字段和
            # JSONB 内容使用 patch_row 的服务端合并语义，保留导出/同步统计。
            changes = dict(payload)
            changes.pop("created_at", None)
            if not account_deactivated:
                changes.update({
                    "oauth_account_status": None,
                    "oauth_account_status_reason": None,
                    "oauth_account_status_at": None,
                    "oauth_reauth_required": False,
                })
            record_store.patch_row(
                record_store.CODEX_CREDENTIALS,
                int(existing["id"]),
                changes,
                conn=conn,
            )
            return int(existing["id"])
        return record_store.upsert_row_by(
            record_store.CODEX_CREDENTIALS,
            "filename",
            payload,
            conn=conn,
        )


def save_codex_credential_record(filename: str, content: dict) -> None:
    """原子写入凭证行，不生成本地凭证或导出状态快照。"""
    name = _validate_codex_filename(filename)
    if not isinstance(content, dict):
        raise ValueError("Codex 凭证必须是 JSON 对象")
    _upsert_codex_credential_record(name, content)


def write_codex_credential(filename: str, content: dict) -> None:
    """覆盖一份数据库中的 Codex 凭证，不依赖兼容文件是否存在。"""
    name = _validate_codex_filename(filename)
    if record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", name) is None:
        raise ValueError(f"凭证不存在: {name}")
    save_codex_credential_record(name, content)


def delete_codex_credential(filename: str) -> bool:
    """只删除数据库凭证，不读取或清理历史兼容文件。"""
    name = _validate_codex_filename(filename)
    with _LOCK:
        row = record_store.get_row_by(record_store.CODEX_CREDENTIALS, "filename", name)
        if row is None:
            return False
        with record_store.transaction() as conn:
            record_store.delete_rows(record_store.CODEX_CREDENTIALS, [int(row["id"])], conn=conn)
        return True
