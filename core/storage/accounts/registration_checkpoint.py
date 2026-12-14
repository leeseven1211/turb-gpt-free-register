"""注册检查点持久化入口，保留旧账号插入的动态替换点。"""
from __future__ import annotations


def persist_registration_account(
    *, email: str, access_token: str, totp_secret: str | None = None,
    user_id: str | None = None, user_name: str | None = None,
    plan_type: str | None = None, expires_at: str | None = None,
    device_id: str | None = None, proxy_used: str | None = None,
    email_source: str | None = None, extra: dict | None = None,
    chatgpt_session: dict | None = None, codex_status: str | None = None,
    codex_error: str | None = None,
) -> int:
    """沿用原单事务写入账号、关联素材及注册事实。"""
    from core.storage import db_legacy

    return db_legacy.insert_account(
        email=email, access_token=access_token, totp_secret=totp_secret,
        user_id=user_id, user_name=user_name, plan_type=plan_type,
        expires_at=expires_at, device_id=device_id, proxy_used=proxy_used,
        email_source=email_source, extra=extra, chatgpt_session=chatgpt_session,
        codex_status=codex_status, codex_error=codex_error,
    )
