"""核验落库账号、私有会话与只读业务身份。"""
from __future__ import annotations

from types import ModuleType


def verify_saved_credentials(
    entry: ModuleType,
    *,
    account: dict,
    email: str,
    token: str | None,
    session: dict | None,
    protocol_session: dict | None = None,
    proxy=None,
    checkpoint=None,
    report=None,
) -> dict | None:
    entry._notify("credential_readback", checkpoint=checkpoint, report=report, message="读回账号凭据", state="running")
    try:
        stored = entry.db.get_account(int(account.get("id") or 0))
        saved_session = entry.db.get_account_chatgpt_session(int(account.get("id") or 0))
        stored_token = str(stored.get("access_token") or "").strip() if isinstance(stored, dict) else ""
        if token is None:
            token = stored_token
        if session is None:
            session = saved_session
        if (
            not isinstance(stored, dict)
            or not token
            or stored_token != token
            or not isinstance(saved_session, dict)
            or str(saved_session.get("accessToken") or "").strip() != token
        ):
            raise entry._error("credential_readback_mismatch", stage="credential_readback")
        entry._verify_identity(saved_session, email, account)
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
        raise
    except Exception as error:
        res = entry._failure(error, "credential_readback", "credential_readback_failed")
        if not res.get("request_unknown"):
            entry._notify("credential_readback", report=report, message=str(res.get("message") or "账号凭据读回核验失败"), state="failed")
        return res
    entry._notify("credential_readback", report=report, message="账号凭据读回一致", state="success")

    entry._notify("private_session_readback", checkpoint=checkpoint, report=report, message="读回私有协议会话", state="running")
    try:
        cached = entry.protocol_sessions.load_session(int(account.get("id") or 0), email)
        if (not entry._private_session_matches(cached, account, session)
                or not entry._private_session_matches_expected(cached, protocol_session)):
            raise entry._error(
                "private_session_readback_failed",
                stage="private_session_readback",
                cause_code="private_session_missing_or_mismatched",
            )
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
        raise
    except Exception as error:
        res = entry._failure(error, "private_session_readback", "private_session_readback_failed")
        if not res.get("request_unknown"):
            entry._notify("private_session_readback", report=report, message=str(res.get("message") or "私有协议会话读回核验失败"), state="failed")
        return res
    entry._notify("private_session_readback", report=report, message="私有协议会话读回一致", state="success")

    entry._notify("business_verification", checkpoint=checkpoint, report=report, message="核验新 AT 业务身份", state="running")
    try:
        business = entry.check_account_plan(token, proxy=proxy, session=None)
    except (entry.CancellationRequested, entry.OperationCancelled, entry.OperationLeaseLost):
        raise
    except Exception as error:
        res = entry._failure(error, "business_verification", "business_check_failed")
        if not res.get("request_unknown"):
            entry._notify("business_verification", report=report, message=str(res.get("message") or "新 AT 业务身份核验失败"), state="failed")
        return res
    if not isinstance(business, dict) or business.get("ok") is not True:
        res = entry._result(
            stage="business_verification",
            cause_code=entry._business_cause(business),
            retryable=entry._business_retryable(business),
            request_unknown=bool(isinstance(business, dict) and business.get("request_unknown")),
            error_category=entry._business_category(business),
        )
        if not res.get("request_unknown"):
            entry._notify("business_verification", report=report, message=str(res.get("message") or "新 AT 业务身份核验失败"), state="failed")
        return res
    session_account = session.get("account") if isinstance(session.get("account"), dict) else {}
    try:
        claims = entry.token_claims(token)
    except Exception:
        claims = {}
    expected_account = str(
        account.get("chatgpt_account_id")
        or session_account.get("id")
        or claims.get("account_id")
        or ""
    )
    observed_account = str(business.get("response_account_id") or "")
    if not expected_account or not observed_account or observed_account == "default":
        res = entry._result(
            stage="business_verification",
            cause_code="business_identity_missing",
        )
        entry._notify("business_verification", report=report, message=str(res.get("message") or "新 AT 业务身份核验失败"), state="failed")
        return res
    if expected_account and expected_account != observed_account:
        res = entry._result(
            stage="business_verification",
            cause_code="business_identity_mismatch",
        )
        entry._notify("business_verification", report=report, message=str(res.get("message") or "新 AT 业务身份核验失败"), state="failed")
        return res
    entry._notify("business_verification", report=report, message="新 AT 业务身份核验通过", state="success")
    return None
