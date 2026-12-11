"""Codex 授权回执和账号凭证状态写回。"""
from __future__ import annotations

import logging
from pathlib import Path

from core.codex.operation_diagnostics import _safe_codex_failure_details, classify_codex_operation_result
from core.codex.operation_execution_state import OAuthExecution
from core.operations import run_log as task_run_log, task_gateway
from core.storage import accounts as db
from core.storage.operations import runtime as operation_task_store

logger = logging.getLogger("core.codex_operation_service")


def finish_mfa_diagnostic(state: OAuthExecution, email: str) -> dict:
    run_id, result, driver = state.run_id, state.result, state.driver
    lease_guard, token = state.lease_guard, state.token
    from core.codex.session_diagnostics import safe_session_diagnostics

    if lease_guard is not None and lease_guard.lost:
        raise task_gateway.OperationLeaseLost("MFA 诊断期间账号 lease 心跳丢失")
    token.checkpoint()
    complete = result.get("diagnostic_complete") is True
    final_status = "interrupted" if complete else str(result.get("status") or "failed")
    if final_status not in {"interrupted", "failed", "attention_required", "deactivated"}:
        final_status = "failed"
    message = (
        "MFA 会话诊断已停止；未申请号码或提交授权 callback" if complete
        else task_run_log.redact_text(result.get("message") or "MFA 会话诊断在登录阶段结束")
    )
    summary = {
        "ok": False, "status": final_status, "message": message,
        "diagnostic_complete": complete, "credential_confirmed": False, "callback_submitted": False,
        "oauth_driver": driver, "session_diagnostics": safe_session_diagnostics(result.get("session_diagnostics")),
    }
    if result.get("outcome") == "request_unknown":
        summary.update(outcome="request_unknown", reconcile_required=True)
    db.update_account_codex_operation_state(
        email, execution_status="empty", last_run_status=final_status, active_run_id=0,
    )
    persisted = state.finish(final_status, message=message, summary=summary)
    return {**summary, "run_id": run_id, "task_persistence_confirmed": persisted}


def confirm_oauth_result(state: OAuthExecution, email: str, account_id: int) -> tuple[str, str | None, dict]:
    report = state.report
    run_id, execution_id, lease_token = state.run_id, state.execution_id, state.lease_token
    driver, result = state.driver, state.result
    lease_guard, token, oauth_observer = state.lease_guard, state.token, state.oauth_observer
    confirmed = bool(result.get("credential_confirmed"))
    callback_submitted = bool(result.get("callback_submitted"))
    if callback_submitted or result.get("remote_response_received"):
        state.remote_receipt_state = "response_received"
        operation_task_store.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            outcome="response_received",
            action="codex_oauth",
            request_id=f"codex-oauth:{run_id}",
            detail={"callback_submitted": callback_submitted},
        )
    elif result.get("remote_write_rejected"):
        state.remote_receipt_state = "rejected"
        operation_task_store.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            outcome="rejected",
            action="codex_oauth",
            request_id=f"codex-oauth:{run_id}",
            detail={"remote_write_rejected": True},
        )
    # callback 之后收到取消信号时不能简单宣称“已取消”：远端可能仍在落凭证。
    if callback_submitted and not confirmed and token.requested(force=True):
        result["status"] = "attention_required"
        result["message"] = "停止请求发生在 callback 提交后；远端凭证状态待确认"
    elif not confirmed:
        token.checkpoint()

    account = db.get_account_by_email(email) or {}
    existing_valid = (
        str(account.get("codex_credential_state") or "").lower() == "valid"
        or str(account.get("codex_status") or "").lower() == "success"
    )
    final_status, credential_state, final_error = classify_codex_operation_result(
        result,
        confirmed=confirmed,
        callback_submitted=callback_submitted,
        existing_valid=existing_valid,
    )
    if final_status == "success":
        report(stage="credential_confirm", message="真实 Codex 凭证已确认", state="success")
    run_summary = {
        "ok": final_status == "success",
        "status": final_status,
        "message": result.get("message"),
        "credential_confirmed": confirmed,
        "callback_submitted": callback_submitted,
        "existing_valid": existing_valid,
        "credential_file": Path(str(result.get("file_path") or "")).name or None,
        "receipt_file": Path(str(result.get("receipt_path") or "")).name or None,
        "oauth_driver": driver,
        "execution_id": execution_id,
        "lease_owner": execution_id,
        "workspace_target": state.workspace_target,
    }
    run_summary.update(_safe_codex_failure_details(result))
    if lease_guard is not None and lease_guard.lost:
        raise task_gateway.OperationLeaseLost(
            "Codex OAuth 执行期间账号 lease 心跳丢失"
        )
    if state.remote_intent_started and state.remote_receipt_state != "rejected":
        if (
            final_status == "success"
            and confirmed
            and lease_guard is not None
            and not lease_guard.lost
        ):
            # The account-state write below is the durable business
            # commit. The readback immediately after it is part of
            # the confirmed receipt proof.
            pass
        elif final_status == "deactivated":
            # Confirmed account death is terminal. It must not be
            # downgraded to request_unknown just because an earlier
            # remote write also needs receipt reconciliation.
            pass
        else:
            final_status = "attention_required"
            credential_state = "valid" if existing_valid else "pending_confirmation"
            final_error = final_error or "远端 OAuth 结果待确认"
            run_summary.update({
                "outcome": "request_unknown",
                "reconcile_required": True,
                "remote_receipt_state": state.remote_receipt_state or "started",
            })
    # Persist the business outcome before publishing the child Run's
    # terminal/dependency-ready state. A continuation must not race
    # the account row and conclude from a stale credential state.
    if final_status == "success":
        oauth_observer.phase = "codex_account_writeback"
    account_writeback_confirmed = db.update_account_codex_operation_state(
        email,
        credential_state=credential_state,
        execution_status="empty",
        last_run_status=final_status,
        error=final_error,
        active_run_id=0,
    )
    if final_status == "success":
        state.observed_writeback = bool(account_writeback_confirmed)
        oauth_observer.phase = "codex_account_readback"
    account_after = db.get_account_by_email(email) or {}
    local_readback_confirmed = (
        final_status == "success"
        and str(account_after.get("codex_credential_state") or "").lower() == "valid"
    )
    if final_status == "success":
        state.observed_readback = local_readback_confirmed
        oauth_observer.phase = None
    if final_status == "success" and not (
        account_writeback_confirmed and local_readback_confirmed
    ):
        final_status = "attention_required"
        credential_state = "valid" if existing_valid else "pending_confirmation"
        final_error = "Codex 凭证本地写回或 readback 未确认"
        run_summary.update({
            "status": final_status,
            "ok": False,
            "outcome": "request_unknown",
            "reconcile_required": True,
            "remote_receipt_state": state.remote_receipt_state or "started",
        })
        db.update_account_codex_operation_state(
            email,
            credential_state=credential_state,
            execution_status="empty",
            last_run_status=final_status,
            error=final_error,
            active_run_id=0,
        )
    run_summary.update({
        "status": final_status,
        "ok": final_status == "success",
    })
    if final_status == "success":
        state.remote_receipt_state = "confirmed"
        operation_task_store.record_remote_receipt(
            run_id,
            execution_id=execution_id,
            lease_token=lease_token,
            outcome="confirmed",
            action="codex_oauth",
            request_id=f"codex-oauth:{run_id}",
            detail={
                "remote_result_confirmed": True,
                "local_business_writeback_confirmed": account_writeback_confirmed,
                "local_readback_confirmed": local_readback_confirmed,
            },
        )
    elif final_status != "deactivated" and state.remote_intent_started and state.remote_receipt_state != "rejected":
        run_summary.setdefault("outcome", "request_unknown")
        run_summary.setdefault("reconcile_required", True)
        run_summary.setdefault("remote_receipt_state", state.remote_receipt_state or "started")
    if final_status == "deactivated":
        persisted = db.mark_account_deactivated(
            account_id,
            reason=final_error or "account_deactivated",
            source="codex_oauth",
        )
        if not persisted:
            logger.error("Codex OAuth 废号状态写回失败：account_id=%s run_id=%s", account_id, run_id)
    return final_status, final_error, run_summary
