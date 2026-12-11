"""Codex 刷新的 Run 执行与租约、回执及结算衔接。"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import (
    RESOURCE_FAMILY,
    TASK_TYPE,
    TokenRefreshCancelledError,
    TokenRefreshError,
    TokenRefreshReauthRequiredError,
    TokenRefreshRejectedError,
    TokenRefreshRequestUnknownError,
)
from core.codex.token_refresh_result import (
    _b_operation_result, cancelled_result, deactivated_result, failed_result, unknown_result,
)
from core.operations import run_log as task_run_log
from core.operations import task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.settlement_contracts import (
    OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced,
)
from core.storage.operations import runtime as operation_runtime_store

def _run_data(run: Mapping[str, Any]) -> dict[str, Any]:
    raw = run.get("data")
    return dict(raw) if isinstance(raw, Mapping) else {}


def _run_filename(run: Mapping[str, Any]) -> str:
    data = _run_data(run)
    return str(data.get("credential_filename") or data.get("filename") or "").strip()

def handle_operation_context(
    context: Any,
    *,
    perform_refresh: Callable[..., dict[str, Any]],
    update_account_state: Callable[..., None],
    operation_log_context: Callable[..., Any],
    mark_unknown: Callable[[str, str], None],
    mark_refresh_failure: Callable[[str, str], None],
) -> Any:
    """使用任务网关的执行与账号租约上下文刷新凭证。"""
    try:
        from core.operations.task_gateway import OperationLeaseUnavailable
    except ImportError:  # pragma: no cover - only for a partial rolling import
        OperationLeaseUnavailable = ()  # type: ignore[assignment]
    try:
        from core.operations.runtime import OperationAccountDeactivated, OperationCancelled
    except ImportError:  # pragma: no cover - project always provides it
        OperationAccountDeactivated = ()  # type: ignore[assignment]
        OperationCancelled = ()  # type: ignore[assignment]

    run = context.run if isinstance(context.run, Mapping) else {}
    filename = _run_filename(run)
    email = str(getattr(context, "email", "") or run.get("email_snapshot") or "").strip()
    run_id = int(getattr(context, "run_id", run.get("id") or 0) or 0)
    remote_dispatched = False
    remote_response_received = False
    diagnostic_actions: list[dict] = []
    diagnostic_sync: list[tuple[dict, Exception | None]] = []

    def observe(summary, error=None):
        sync, sync_error = diagnostic_sync[0] if diagnostic_sync else (None, None)
        return diagnostics.refresh_observation(
            summary, known_actions=diagnostic_actions,
            sync=sync, sync_error=sync_error, error=error,
        )

    def on_remote_dispatch(request_id: str) -> None:
        nonlocal remote_dispatched
        remote_dispatched = True
        context.remote_request_started(
            action=TASK_TYPE,
            intent_kind="remote_write",
            request_id=request_id,
            detail={"retry_policy": "none", "checkpoint": "refresh_request_dispatched"},
        )

    def on_remote_response(*, request_id: str, outcome: str, detail: Mapping[str, Any]) -> None:
        nonlocal remote_response_received
        remote_response_received = bool(detail.get("remote_response_received"))
        context.remote_request_receipt(
            outcome=outcome,
            action=TASK_TYPE,
            request_id=request_id,
            detail={
                "remote_response_received": remote_response_received,
                "receipt_state": "response_received" if remote_response_received else "unknown",
                "terminal": False,
            },
        )

    def on_remote_receipt(*, request_id: str, outcome: str, detail: Mapping[str, Any]) -> None:
        nonlocal remote_response_received
        remote_response_received = bool(detail.get("remote_response_received", remote_response_received))
        receipt_state = str(detail.get("receipt_state") or outcome or "unknown")
        context.remote_request_receipt(
            outcome=outcome,
            action=TASK_TYPE,
            request_id=request_id,
            detail={
                "remote_response_received": remote_response_received,
                "receipt_state": receipt_state,
                "credential_persisted": bool(detail.get("credential_persisted")),
                "readback_confirmed": bool(detail.get("readback_confirmed")),
                "remote_result_confirmed": receipt_state == "confirmed",
                "local_business_writeback_confirmed": receipt_state == "confirmed",
                "local_readback_confirmed": receipt_state == "confirmed"
                and bool(detail.get("readback_confirmed")),
                "terminal": bool(detail.get("terminal")),
            },
        )

    def report(**event: Any) -> Any:
        stage = str(event.get("stage") or "event")
        task_run_log.set_current_stage(
            stage, task_id=getattr(context, "task_id", None), run_id=run_id,
        )
        result = context.report(**event)
        if isinstance(result, dict):
            task_run_log.set_current_stage(
                stage,
                event_id=result.get("event_id", result.get("id")),
                event_uuid=result.get("event_uuid"),
                source_event_id=result.get("source_event_id"),
                source_system=result.get("source_system"),
                main_step_id=result.get("main_step_id"),
            )
        return result

    def checkpoint() -> None:
        context.checkpoint()

    try:
        if not filename:
            report(stage="preflight", state="failed", level="ERROR", message="durable refresh task 缺少 credential_filename")
            raise TokenRefreshError("durable refresh task 缺少 credential_filename")
        account_id = int(getattr(context, "account_id", 0) or 0)
        if not account_id:
            report(stage="preflight", state="failed", level="ERROR", message="durable refresh task 缺少 account_id")
            raise TokenRefreshError("durable refresh task 缺少 account_id")
        with context.lease(resource_family=RESOURCE_FAMILY, ttl_seconds=600, scope_kind="final") as lease:
            update_account_state(email, execution_status="running", active_run_id=run_id)
            snapshot = getattr(context, "config_snapshot", {})
            snapshot = snapshot if isinstance(snapshot, Mapping) else {}

            def post_response_fence() -> None:
                if not lease.heartbeat():
                    raise task_gateway.OperationLeaseLost(
                        "账号 lease 心跳失败，远端结果必须重新核验",
                    )

            with operation_log_context(context, stage="preflight"):
                result = perform_refresh(
                    filename,
                    config_snapshot=snapshot,
                    report=report,
                    checkpoint=checkpoint,
                    post_response_fence=post_response_fence,
                    is_cancel_requested=lambda: bool(context.is_cancel_requested()),
                    mark_settling=lambda: operation_runtime_store.mark_run_settling(run_id),
                    on_remote_dispatch=on_remote_dispatch,
                    on_remote_response=on_remote_response,
                    on_remote_receipt=on_remote_receipt,
                    defer_refresh_marker_clear=True,
                    sync_sub2api=not bool(_run_data(run).get("sub2api_sync_deferred")),
                    marker_run_id=run_id,
                    marker_fence={"execution_id": context.execution_id, "lease_token": lease.token},
                    marker_domain=getattr(context, "settlement_domain", None),
                    diagnostic_actions=diagnostic_actions,
                    diagnostic_sync=diagnostic_sync,
                )
        update_account_state(
            email,
            credential_state="valid",
            execution_status="empty",
            last_run_status="success",
            error=None,
            active_run_id=0,
        )
        result = dict(result)
        marker = result.pop("_settlement_marker", None)
        if marker:
            context.add_settlement_obligation(
                "codex_refresh_marker",
                resource_identity=f"{marker['filename']}:{marker['marker_version']}",
                payload=marker,
                blocks_permit=True,
            )
        terminal_result = _b_operation_result(
            "success",
            message="Codex OAuth Token 刷新成功",
            summary=result,
            diagnostic=observe(result),
        )
        # Commit the gateway result first. If the process dies before this
        # metadata clear, the producer still sees request_pending and the
        # recovery path promotes it to reconcile instead of refreshing again.
        context.finish(terminal_result)
        return None
    except (OperationSettlementPending, OperationSettlementConflict, OperationSettlementFenced):
        raise
    except OperationAccountDeactivated as exc:
        return deactivated_result(
            exc, filename=filename, remote_dispatched=remote_dispatched,
            remote_response_received=remote_response_received, observe=observe,
        )
    except OperationLeaseUnavailable:
        # B's dispatcher owns requeue/backoff for lease contention. Do not
        # turn this into a business failure or submit a second run here.
        raise
    except (OperationCancelled, TokenRefreshCancelledError) as exc:
        return cancelled_result(
            exc, filename=filename, email=email, observe=observe, update_account_state=update_account_state,
        )
    except TokenRefreshRequestUnknownError as exc:
        return unknown_result(
            exc, filename=filename, email=email,
            remote_dispatched=bool(getattr(exc, "action_dispatched", remote_dispatched)),
            remote_response_received=bool(getattr(exc, "remote_response_received", remote_response_received)),
            credential_persisted=bool(getattr(exc, "credential_persisted", False)),
            observe=observe, mark_unknown=mark_unknown, update_account_state=update_account_state,
        )
    except (TokenRefreshReauthRequiredError, TokenRefreshRejectedError, TokenRefreshError) as exc:
        return failed_result(
            exc, filename=filename, email=email,
            action_dispatched=bool(getattr(exc, "action_dispatched", remote_dispatched)),
            response_received=bool(getattr(exc, "remote_response_received", remote_response_received)),
            observe=observe, mark_refresh_failure=mark_refresh_failure, update_account_state=update_account_state,
        )
    except Exception as exc:
        if remote_dispatched:
            return unknown_result(
                exc, filename=filename, email=email, remote_dispatched=True,
                remote_response_received=remote_response_received, credential_persisted=False,
                observe=observe, mark_unknown=mark_unknown, update_account_state=update_account_state,
            )
        return failed_result(
            exc, filename=filename, email=email, action_dispatched=False, response_received=False,
            observe=observe, mark_refresh_failure=mark_refresh_failure, update_account_state=update_account_state,
        )
