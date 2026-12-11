"""新密码认证会话与私有协议会话的身份和内容证据。"""
from __future__ import annotations

from types import ModuleType
from typing import Any


def _private_session_matches(payload: Any, account: dict, session: dict) -> bool:
    if not isinstance(payload, dict) or not isinstance(payload.get("cookies"), list):
        return False
    user = session.get("user") if isinstance(session.get("user"), dict) else {}
    account_info = session.get("account") if isinstance(session.get("account"), dict) else {}
    expected_user = str(account.get("user_id") or user.get("id") or "")
    expected_account = str(account.get("chatgpt_account_id") or account_info.get("id") or "")
    return (
        bool(payload["cookies"])
        and any(
            str(item.get("name") or "").startswith("__Secure-next-auth.session-token")
            and str(item.get("value") or "").strip()
            for item in payload["cookies"] if isinstance(item, dict)
        )
        and (not expected_user or not payload.get("user_id") or str(payload["user_id"]) == expected_user)
        and (
            not expected_account
            or not payload.get("chatgpt_account_id")
            or str(payload["chatgpt_account_id"]) == expected_account
        )
    )


def _private_session_matches_expected(payload: dict, expected: dict | None) -> bool:
    if not isinstance(expected, dict):
        return True
    actual = {
        (str(item.get("name") or ""), str(item.get("domain") or "").lower(), str(item.get("path") or "/")):
        str(item.get("value") or "")
        for item in payload.get("cookies") or []
        if isinstance(item, dict)
    }
    for item in expected.get("cookies") or []:
        if not isinstance(item, dict) or not str(item.get("name") or "").strip():
            continue
        key = (str(item["name"]), str(item.get("domain") or "").lower(), str(item.get("path") or "/"))
        if actual.get(key) != str(item.get("value") or ""):
            return False
    return True


def validate_password_session(entry: ModuleType, account: dict, email: str, auth: dict) -> dict:
    """验证认证结果的完整 Session 与目标账号身份。"""
    if not isinstance(auth, dict) or auth.get("ok") is not True:
        raise entry._error(
            "password_authentication_failed",
            stage="password_authentication",
            cause_code="authentication_failed",
            retryable=bool(isinstance(auth, dict) and auth.get("retryable")),
        )
    token = str(auth.get("access_token") or "").strip()
    session = auth.get("session")
    if not token:
        raise entry._error("access_token_missing", stage="password_authentication")
    if not isinstance(session, dict):
        raise entry._error("session_invalid", stage="password_authentication")
    if str(session.get("accessToken") or "").strip() != token:
        raise entry._error(
            "session_token_mismatch",
            stage="password_authentication",
            cause_code="session_token_mismatch",
        )
    try:
        entry._verify_identity(session, str(email or ""), account)
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
        raise
    except Exception as error:
        raise entry._error(
            "session_identity_invalid",
            stage="password_authentication",
            cause_code=entry._code(error, "identity_mismatch"),
            retryable=bool(getattr(error, "retryable", False)),
        ) from None
    return {"access_token": token, "session": session}
