"""Codex 授权已认领 Run 的租约、错误处理与清理。"""
from __future__ import annotations

import logging
import sys
import threading

from core.codex.operation_control import _LOCAL_TOKENS, _LOCAL_TOKENS_LOCK
from core.codex.operation_diagnostics import _safe_codex_failure_details
from core.codex.operation_execution_state import OAuthExecution
from core.codex.operation_oauth_attempt import perform_oauth
from core.codex.operation_receipts import confirm_oauth_result, finish_mfa_diagnostic
from core.codex.operation_sub2api import finish_oauth
from core.operations import run_log as task_run_log, task_gateway
from core.operations.runtime import OperationCancelled, operation_context
from core.operations.settlement_contracts import (
    OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending,
)
from core.storage import accounts as db
from core.storage.operations import runtime as operation_task_store

logger = logging.getLogger("core.codex_operation_service")


class _CompletionRegistrationPending(task_gateway.OperationLeaseUnavailable):
    """仅补全入口因同账号仍在注册而等待，其他租约错误保留原处理。"""


def execute_claimed_run(
    run_id: int, execution, settlement_context, *,
    new_token, forget_dispatched, load_snapshot, deployment_unavailable, feature_ready,
) -> dict:
    execution_id = execution.execution_id
    current = operation_task_store.get_run(run_id) or execution.claimed_run
    email = str(current.get("email_snapshot") or "")
    account_id = int(current.get("account_id") or 0)
    task_trigger = str(current.get("trigger") or "").strip()
    cancellation_token = str(current.get("cancellation_token") or "")
    token = new_token(
        run_id=run_id,
        token=cancellation_token,
        checker=operation_task_store.is_run_cancel_requested,
    )
    state = OAuthExecution(run_id, execution_id, current, email, account_id, task_trigger, token, settlement_context)
    report = state.report
    root_logger = logging.getLogger()
    file_handler: logging.Handler | None = None

    with _LOCAL_TOKENS_LOCK:
        _LOCAL_TOKENS[run_id] = token
    try:
        worker_thread_id = threading.get_ident()
        file_handler = task_run_log.TaskRunLogHandler(
            str(current.get("log_file") or ""),
            task_id=int(current["task_id"]),
            run_id=run_id,
            stage="codex",
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.addFilter(lambda record: record.thread == worker_thread_id)
        root_logger.addHandler(file_handler)
        state.lease_guard = settlement_context.acquire_lease(
            resource_family=str(current.get("resource_family") or "openai_interactive"),
            ttl_seconds=600, scope_kind="final",
        )
        state.lease_token = state.lease_guard.token
        raw_data = current.get("data") if isinstance(current.get("data"), dict) else {}
        if raw_data.get("completion_auth"):
            from core.accounts.completion import active_registration_job

            if active_registration_job(account_id, email):
                raise _CompletionRegistrationPending(
                    "该账号仍有注册任务正在执行，等待注册结束后补全账号"
                )
        db.update_account_codex_operation_state(email, execution_status="running", active_run_id=run_id)
        with operation_context(token, reporter=report):
            perform_oauth(
                state, raw_data, load_snapshot=load_snapshot,
                deployment_unavailable=deployment_unavailable, feature_ready=feature_ready,
            )
            if state.diagnostic_mode:
                return finish_mfa_diagnostic(state, email)
            final_status, final_error, run_summary = confirm_oauth_result(state, email, account_id)
            return finish_oauth(state, email, final_status, final_error, run_summary)
    except (OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced):
        raise
    except _CompletionRegistrationPending as exc:
        try:
            settlement_context.defer(reason=str(exc), delay_seconds=1.0)
            db.update_account_codex_operation_state(email, execution_status="queued", active_run_id=run_id)
            task_gateway.notify_dispatch()
            return {"status": "deferred", "ok": False, "run_id": run_id, "reason": str(exc)}
        except OperationCancelled:
            pass
        message = "任务在等待注册结束前收到取消请求"
        db.update_account_codex_operation_state(
            email, execution_status="empty", last_run_status="cancelled",
            error=message, active_run_id=0,
        )
        state.finish(
            "cancelled", error=message,
            summary={"ok": False, "status": "cancelled", "message": message},
            diagnostic_control="cancelled",
        )
        return {"status": "cancelled", "ok": False, "message": message, "run_id": run_id}
    except task_gateway.OperationLeaseLost as exc:
        if state.preflight_open:
            report(stage="preflight", message="配置预检因租约丢失中断，结果待核验", event_type="note.warning", level="WARNING", detail={"lease_lost": True, "reconcile_required": True})
        if state.network_open:
            report(stage="network", message="账号 OAuth 网络线路申请因租约丢失中断，结果待核验", event_type="note.warning", level="WARNING", detail={"lease_lost": True, "reconcile_required": True})
        if state.browser_open:
            report(stage="browser", message="OAuth 驱动因租约丢失中断，结果待核验", event_type="note.warning", level="WARNING", detail={"lease_lost": True, "reconcile_required": True})
        message = str(exc) or "账号操作租约丢失，远端结果待核验"
        logger.error("Codex operation lease 丢失：run=%s", run_id)
        state.finish(
            "attention_required",
            message="Codex OAuth 远端结果待核验，禁止自动重做",
            error=message,
            summary={
                "ok": False,
                "status": "attention_required",
                "outcome": "request_unknown",
                "reconcile_required": True,
                "lease_lost": True,
            },
            diagnostic_control="codex_oauth_lease_lost",
        )
        return {
            "status": "attention_required",
            "ok": False,
            "message": "Codex OAuth 远端结果待核验，禁止自动重做",
            "run_id": run_id,
        }
    except OperationCancelled as exc:
        if state.preflight_open:
            report(stage="preflight", message="配置预检已取消", event_type="note.warning", level="WARNING", detail={"cancelled": True})
        if state.network_open:
            report(stage="network", message="账号 OAuth 网络线路申请已取消", event_type="note.warning", level="WARNING", detail={"cancelled": True})
        if state.browser_open:
            report(stage="browser", message="OAuth 驱动已取消", event_type="note.warning", level="WARNING", detail={"cancelled": True})
        message = str(exc) or "用户手动停止 Codex 补跑"
        if state.remote_intent_started and state.remote_receipt_state != "rejected":
            state.finish(
                "attention_required",
                message="停止请求发生在远端边界后；结果待核验",
                error=message,
                summary={
                    "ok": False,
                    "status": "attention_required",
                    "outcome": "request_unknown",
                    "reconcile_required": True,
                    "remote_receipt_state": state.remote_receipt_state or "started",
                },
            )
            return {
                "status": "attention_required",
                "ok": False,
                "message": "停止请求发生在远端边界后；结果待核验",
                "run_id": run_id,
            }
        db.update_account_codex_operation_state(
            email, execution_status="empty", last_run_status="cancelled",
            error=message, active_run_id=0,
        )
        state.finish(
            "cancelled",
            error=message,
            summary={"ok": False, "status": "cancelled", "message": message},
            diagnostic_control="cancelled",
        )
        return {"status": "cancelled", "ok": False, "message": message, "run_id": run_id}
    except Exception as exc:
        if state.preflight_open:
            report(stage="preflight", message="配置预检失败", state="failed", level="ERROR", detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"})
        if state.network_open:
            report(stage="network", message="账号 OAuth 网络线路申请失败", state="failed", level="ERROR", detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"})
        if state.browser_open:
            report(stage="browser", message="OAuth 驱动执行失败", state="failed", level="ERROR", detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"})
        if state.oauth_observer.problem is None:
            failure_stage = "preflight" if state.preflight_open else "network" if state.network_open else None
            if getattr(exc, "diagnostic_code", None) in {
                "codex_oauth_unavailable", "codex_oauth_diagnostic_driver_invalid",
            }:
                failure_stage = "preflight"
            state.oauth_observer.failure(exc, stage=failure_stage)
        message = f"{type(exc).__name__}: {exc}"
        logger.exception("Codex operation 执行失败：run=%s email=%s", run_id, email)
        final_status = "attention_required" if (
            state.remote_intent_started and state.remote_receipt_state != "rejected"
        ) else "failed"
        final_summary = {
            "ok": final_status == "success",
            "status": final_status,
            "message": message,
            "execution_id": execution_id,
            "lease_owner": execution_id,
            "workspace_target": state.workspace_target,
        }
        failure_code = getattr(exc, "code", None)
        final_summary.update(_safe_codex_failure_details({"cause_code": failure_code}))
        if final_status == "attention_required":
            final_summary.update({
                "outcome": "request_unknown",
                "reconcile_required": True,
                "remote_receipt_state": state.remote_receipt_state or "started",
            })
        db.update_account_codex_operation_state(
            email, execution_status="empty", last_run_status=final_status,
            error=message, active_run_id=0,
        )
        state.finish(final_status, error=message, summary=final_summary)
        return {"status": final_status, "ok": False, "message": message, "run_id": run_id}
    finally:
        try:
            from core.operations.concurrency import set_execution_state

            set_execution_state(execution, "cleaning")
        except Exception:
            logger.exception("Codex 清理状态暂未同步，许可继续保留：run_id=%s", run_id)
        if file_handler is not None:
            try:
                root_logger.removeHandler(file_handler)
                file_handler.close()
            except Exception:
                pass
        active_error = sys.exc_info()[1]
        cleanup_error = None
        try:
            if state.route_cleanup is not None:
                state.route_cleanup.release()
        except Exception as exc:
            cleanup_error = exc
        # The context retains the final guard until exact settlement confirms;
        # pending finish/defer must not delete its only original fence here.
        with _LOCAL_TOKENS_LOCK:
            _LOCAL_TOKENS.pop(run_id, None)
        forget_dispatched(run_id)
        task_run_log.clear_current_context()
        if cleanup_error is not None and not isinstance(
            active_error, (OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced),
        ):
            raise OperationSettlementPending("Codex route cleanup pending") from cleanup_error
