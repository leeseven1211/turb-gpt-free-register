"""保存会话前只拒绝明确的账号身份矛盾，缺失事实继续保留待验证。"""
from __future__ import annotations


def validate_identity(account: dict, claims: dict, session: dict | None = None, *, previous_email: str | None = None) -> None:
    """交叉核对已知邮箱、用户及账号；换绑过渡仅允许显式原邮箱。"""
    user = session.get("user") if isinstance(session, dict) else None
    session_account = session.get("account") if isinstance(session, dict) else None
    user = user if isinstance(user, dict) else {}
    session_account = session_account if isinstance(session_account, dict) else {}
    expected_email = str(account.get("email") or '').strip().casefold()
    allowed_email = {expected_email}
    if previous_email is not None and session is None:
        allowed_email.add(str(previous_email).strip().casefold())
    claimed_email = str(claims.get("email") or '').strip().casefold()
    session_email = str(user.get("email") or '').strip().casefold()
    if ((claimed_email and expected_email and claimed_email not in allowed_email)
            or (session_email and expected_email and session_email != expected_email)
            or (claimed_email and session_email and claimed_email != session_email)):
        raise ValueError("credential_session_identity_mismatch")
    for values in (
        (account.get("user_id"), claims.get("user_id"), user.get("id")),
        (account.get("chatgpt_account_id"), claims.get("account_id"), session_account.get("id")),
    ):
        known = {str(value).strip() for value in values if value is not None and str(value).strip()}
        if len(known) > 1:
            raise ValueError("credential_session_identity_mismatch")
