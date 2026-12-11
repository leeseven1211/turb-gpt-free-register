"""账号查活结果及会话状态写回。"""
from __future__ import annotations

import json
from typing import Any

from core.accounts.password_status import password_auth_changes
from core.storage import records as record_store
from core.storage._common import _now, _patch_account
from core.storage.accounts.deactivation import mark_codex_account_deactivated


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
    if "fallback_used" in result:
        changes["last_auth_fallback_used"] = bool(result.get("fallback_used"))
    if result.get("error") and result.get("auth_method"):
        changes["last_auth_error_code"] = str(result.get("error"))[:100]
    elif result.get("ok") and result.get("auth_method"):
        changes["last_auth_error_code"] = None
    changes.update(password_auth_changes(account, result))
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
