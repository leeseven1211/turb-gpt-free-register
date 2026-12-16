# -*- coding: utf-8 -*-
"""协议改密确认后的凭据写回、读回和只读业务核验。"""
from __future__ import annotations

import sys

from core import db as db
from core.auth.protocol.session_state_steps import _verify_identity as _verify_identity
from core.accounts.plans.client import check_account_plan as check_account_plan, token_claims as token_claims
from core.accounts.password_setup import reset_completion_verification, reset_session_evidence
from core.accounts.password_setup.reset_completion_results import (
    _SAFE_BUSINESS_CODES as _SAFE_BUSINESS_CODES,
    _business_category as _business_category,
    _business_cause as _business_cause,
    _business_retryable as _business_retryable,
    _code as _code,
    _completed_recheck,
    _error as _error,
    _failure,
    _preview_code as _preview_code,
    _result,
    _success,
)
from core.accounts.password_setup.reset_session_evidence import (
    _private_session_matches as _private_session_matches,
    _private_session_matches_expected as _private_session_matches_expected,
)
from core.accounts.password_setup.reset_support import ProtocolPasswordResetError
from core.auth.state_machine import CancellationRequested
from core.operations.runtime import OperationCancelled
from core.operations.task_gateway import OperationLeaseLost
from core.storage.accounts import credentials, protocol_sessions as protocol_sessions
from core.storage.accounts.password_recovery import (
    complete_manual_password_change,
    save_manual_password_change_session,
)

ResetCompletionError = ProtocolPasswordResetError
_ENTRY = sys.modules[__name__]


def validate_password_session(account: dict, email: str, auth: dict) -> dict:
    """验证认证结果的完整 Session 与目标账号身份。"""
    return reset_session_evidence.validate_password_session(_ENTRY, account, email, auth)


def _notify(
    stage: str, *, checkpoint=None, report=None, message: str = "", state: str = "running",
) -> None:
    if callable(checkpoint):
        checkpoint()
    if callable(report):
        try:
            report(stage=stage, state=state, message=message or stage, detail=None)
        except (CancellationRequested, OperationCancelled, OperationLeaseLost):
            raise
        except Exception:
            pass


def _verify_saved_credentials(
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
    return reset_completion_verification.verify_saved_credentials(
        _ENTRY, account=account, email=email, token=token, session=session,
        protocol_session=protocol_session, proxy=proxy, checkpoint=checkpoint, report=report,
    )


def complete_password_reset(
    *,
    recovery,
    owner: dict,
    account: dict,
    email: str,
    auth: dict | None,
    proxy=None,
    checkpoint=None,
    report=None,
) -> dict:
    """保存认证凭据，逐项读回核验，最后清理 completion_pending。"""
    cp = getattr(recovery, "checkpoint", None) or recovery
    if (
        getattr(cp, "state", "confirmed") == "confirmed"
        and getattr(cp, "completion_pending", True) is False
    ):
        return verify_completed_password_reset(
            account=account,
            email=email,
            auth=auth,
            proxy=proxy,
            checkpoint=checkpoint,
            report=report,
        )
    _notify("password_authentication", checkpoint=checkpoint, report=report, message="验证新密码认证会话", state="running")
    try:
        verified = validate_password_session(account, email, auth)
    except ProtocolPasswordResetError as error:
        res = _failure(error, "password_authentication", "authentication_failed")
        if not res.get("request_unknown"):
            _notify("password_authentication", report=report, message=str(res.get("message") or "新密码认证会话校验失败"), state="failed")
        return res
    _notify("password_authentication", report=report, message="新密码认证会话校验通过", state="success")

    recovery_id = getattr(cp, "recovery_id", None)
    expected_version = getattr(cp, "version", None)
    pending = getattr(cp, "completion_pending", True)
    if getattr(cp, "state", "confirmed") != "confirmed":
        res = _result(stage="credential_writeback", cause_code="recovery_checkpoint_invalid")
        _notify("credential_writeback", report=report, message=str(res.get("message") or "改密检查点状态无效"), state="failed")
        return res
    if pending and (recovery_id is None or expected_version is None):
        res = _result(stage="credential_writeback", cause_code="recovery_checkpoint_invalid")
        _notify("credential_writeback", report=report, message=str(res.get("message") or "改密检查点状态无效"), state="failed")
        return res
    token, session = verified["access_token"], verified["session"]

    if pending:
        _notify("credential_writeback", checkpoint=checkpoint, report=report, message="保存新会话凭据", state="running")
        try:
            save_manual_password_change_session(
                int(recovery_id),
                **dict(owner or {}),
                access_token=token,
                session_info=session,
                protocol_session=auth.get("_protocol_session"),
                auth_method=str(auth.get("auth_method") or ""),
            )
        except Exception as error:
            res = _failure(error, "credential_writeback", "credential_writeback_failed")
            if not res.get("request_unknown"):
                _notify("credential_writeback", report=report, message=str(res.get("message") or "新会话凭据保存失败"), state="failed")
            return res
        _notify("credential_writeback", report=report, message="新会话凭据已保存", state="success")

    try:
        verification_reference = credentials.current_reference(int(account.get("id") or 0), expected_token=token)
        if verification_reference is None:
            raise _error("credential_readback_mismatch", stage="credential_readback")
    except Exception as error:
        return _failure(error, "credential_readback", "credential_readback_failed")
    failure = _verify_saved_credentials(
        account=account,
        email=email,
        token=token,
        session=session,
        protocol_session=auth.get("_protocol_session"),
        proxy=proxy,
        checkpoint=checkpoint,
        report=report,
    )
    if failure is not None:
        return failure

    if pending:
        _notify("credential_completion", checkpoint=checkpoint, report=report, message="完成改密收尾", state="running")
        try:
            complete_manual_password_change(
                int(recovery_id),
                **dict(owner or {}),
                expected_version=int(expected_version),
                access_token=token,
                verification_reference=verification_reference,
            )
        except Exception as error:
            res = _failure(error, "credential_completion", "credential_completion_failed")
            if not res.get("request_unknown"):
                _notify("credential_completion", report=report, message=str(res.get("message") or "改密收尾保存失败"), state="failed")
            return res
        _notify("credential_completion", report=report, message="改密收尾已完成", state="success")
    return _success()


def verify_completed_password_reset(
    *,
    account: dict,
    email: str,
    auth: dict | None,
    proxy=None,
    checkpoint=None,
    report=None,
) -> dict:
    """重跑已完成的改密检查点，只读核验已存凭据和业务身份。"""
    _notify("password_authentication", checkpoint=checkpoint, report=report, message="验证已保存的认证会话", state="running")
    if auth is None:
        token = None
        session = None
        protocol_session = None
    else:
        try:
            verified = validate_password_session(account, email, auth)
        except ProtocolPasswordResetError as error:
            res = _completed_recheck(_failure(
                error, "password_authentication", "authentication_failed",
            ))
            if not res.get("request_unknown"):
                _notify("password_authentication", report=report, message=str(res.get("message") or "认证会话校验失败"), state="failed")
            return res
        token = verified["access_token"]
        session = verified["session"]
        protocol_session = auth.get("_protocol_session")
    _notify("password_authentication", report=report, message="认证会话校验通过", state="success")
    failure = _verify_saved_credentials(
        account=account,
        email=email,
        token=token,
        session=session,
        protocol_session=protocol_session,
        proxy=proxy,
        checkpoint=checkpoint,
        report=report,
    )
    return _completed_recheck(failure) if failure is not None else _completed_recheck(_success())


__all__ = [
    "ResetCompletionError",
    "ProtocolPasswordResetError",
    "validate_password_session",
    "complete_password_reset",
    "verify_completed_password_reset",
]
