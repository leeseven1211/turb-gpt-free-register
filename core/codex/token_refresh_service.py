"""Codex Token 刷新的兼容入口及 Worker 和周期任务装配。"""
from __future__ import annotations

import logging
import threading
from collections.abc import Callable, Mapping
from datetime import datetime
from typing import Any

import requests as requests

from config import codex as _cfg
from core.codex import token_refresh_attempt as _attempt
from core.codex import token_refresh_control as _control
from core.codex import token_refresh_credential as _credential
from core.codex import token_refresh_fence as _fence
from core.codex import token_refresh_handler as _handler
from core.codex import token_refresh_marker as _marker
from core.codex import token_refresh_producer as _producer
from core.codex import token_refresh_submission as _submission
from core.codex.token_refresh_contracts import (
    NEEDS_RECONCILIATION as NEEDS_RECONCILIATION,
    REAUTH_REQUIRED as REAUTH_REQUIRED,
    REQUEST_PENDING as REQUEST_PENDING,
    REQUEST_UNKNOWN as REQUEST_UNKNOWN,
    RESOURCE_FAMILY as RESOURCE_FAMILY,
    TASK_TYPE,
    RefreshReauthRequired as RefreshReauthRequired,
    RefreshRequestUnknown as RefreshRequestUnknown,
    TokenRefreshCancelledError as TokenRefreshCancelledError,
    TokenRefreshError as TokenRefreshError,
    TokenRefreshReauthRequiredError as TokenRefreshReauthRequiredError,
    TokenRefreshRejectedError as TokenRefreshRejectedError,
    TokenRefreshRequestUnknownError as TokenRefreshRequestUnknownError,
    _PENDING_MARKER,
    _safe_error as _safe_error,
)
from core.codex.token_refresh_control import _update_account_state as _update_account_state, is_retrying as is_retrying
from core.codex.token_refresh_credential import _load_credential as _load_credential, decorate_row as decorate_row
from core.codex.token_refresh_fence import (
    _has_reconciliation_marker as _has_reconciliation_marker,
    _reconciliation_account_ids as _reconciliation_account_ids,
    _registered_account_id as _registered_account_id,
)
from core.codex.token_refresh_marker import (
    _capture_settlement_marker as _capture_settlement_marker,
    _mark_refresh_failure as _mark_refresh_failure,
    _mark_unknown as _mark_unknown,
    apply_settlement_marker as apply_settlement_marker,
)
from core.codex.token_refresh_metadata import (
    _iso_utc as _iso_utc,
    _utc_now,
    oauth_metadata as oauth_metadata,
    refresh_error_requires_reauth as refresh_error_requires_reauth,
    sub2api_status_requires_reauth as sub2api_status_requires_reauth,
)
from core.codex.token_refresh_producer import (
    scheduler_enabled as scheduler_enabled, scheduler_interval_seconds as scheduler_interval_seconds, settings as settings,
)
from core.codex.token_refresh_submission import (
    _CONFIG_ALLOWLIST,
    _gateway_supports_operation_context,
    _idempotency_key as _idempotency_key,
    _snapshot_for_submission as _snapshot_for_submission,
)
from core.codex.token_refresh_sync import _sync_sub2_if_needed as _sync_sub2_if_needed
from core.codex.token_refresh_transport import (
    _config_value as _config_value,
    _refresh_error as _refresh_error,
    _request_refresh,
    _request_timeout as _request_timeout,
)
from core.operations import task_gateway
from core.operations.runtime import OperationCancelled as OperationCancelled
from core.operations.executor import operation_log_context
from core.runtime import scheduler_state
from core.runtime.periodic import PeriodicThread
from core.storage import codex as db
from core.storage.operations import runtime as operation_runtime_store  # noqa: F401

logger = logging.getLogger("core.codex_token_refresh_service")

_SCHEDULER = PeriodicThread("codex-token-refresh-producer")
_HANDLER_REGISTERED = False
_HANDLER_LOCK = threading.RLock()
SCHEDULER_TASK = "codex_token_refresh"

def _build_updated_credential(
    content: Mapping[str, Any],
    token_response: Mapping[str, Any],
    *,
    refreshed_at: datetime | None = None,
) -> tuple[dict[str, Any], bool]:
    return _credential._build_updated_credential(
        content, token_response, utc_now=_utc_now, refreshed_at=refreshed_at,
    )


def _persist_refreshed_credential(
    actual_filename: str,
    updated: Mapping[str, Any],
    *,
    remote_response_received: bool = True,
    clear_refresh_marker: bool = True,
) -> None:
    _credential._persist_refreshed_credential(
        actual_filename,
        updated,
        mark_unknown=_mark_unknown,
        remote_response_received=remote_response_received,
        clear_refresh_marker=clear_refresh_marker,
    )


def _clear_refresh_marker_after_terminal(filename: str) -> bool:
    return _marker._clear_refresh_marker_after_terminal(filename, mark_unknown=_mark_unknown)

def _perform_refresh(
    filename: str,
    *,
    config_snapshot: Mapping[str, Any] | None = None,
    report: Callable[..., Any] | None = None,
    checkpoint: Callable[..., Any] | None = None,
    post_response_fence: Callable[[], Any] | None = None,
    is_cancel_requested: Callable[[], bool] | None = None,
    mark_settling: Callable[[], Any] | None = None,
    on_remote_dispatch: Callable[[str], Any] | None = None,
    on_remote_response: Callable[..., Any] | None = None,
    on_remote_receipt: Callable[..., Any] | None = None,
    defer_refresh_marker_clear: bool = False,
    persist_pending: bool = True,
    sync_sub2api: bool = True,
    marker_run_id: int | None = None,
    marker_fence: Mapping[str, Any] | None = None,
    marker_domain: Any = None,
    diagnostic_actions: list | None = None,
    diagnostic_sync: list | None = None,
) -> dict[str, Any]:
    return _attempt._perform_refresh(
        filename,
        mark_pending=lambda name: db.mark_codex_oauth_refresh(name, error=_PENDING_MARKER),
        load_credential=_load_credential,
        request_refresh=_request_refresh,
        build_updated_credential=_build_updated_credential,
        persist_refreshed_credential=_persist_refreshed_credential,
        sync_sub2_if_needed=_sync_sub2_if_needed,
        capture_settlement_marker=_capture_settlement_marker,
        config_snapshot=config_snapshot,
        report=report,
        checkpoint=checkpoint,
        post_response_fence=post_response_fence,
        is_cancel_requested=is_cancel_requested,
        mark_settling=mark_settling,
        on_remote_dispatch=on_remote_dispatch,
        on_remote_response=on_remote_response,
        on_remote_receipt=on_remote_receipt,
        defer_refresh_marker_clear=defer_refresh_marker_clear,
        persist_pending=persist_pending,
        sync_sub2api=sync_sub2api,
        marker_run_id=marker_run_id,
        marker_fence=marker_fence,
        marker_domain=marker_domain,
        diagnostic_actions=diagnostic_actions,
        diagnostic_sync=diagnostic_sync,
    )

def refresh_credential(filename: str, *, config_snapshot: Mapping[str, Any] | None = None) -> dict[str, Any]:
    return _control.refresh_credential(filename, config_snapshot=config_snapshot, perform_refresh=_perform_refresh)


def _handle_operation_context(context: Any) -> Any:
    return _handler.handle_operation_context(
        context,
        perform_refresh=_perform_refresh,
        update_account_state=_update_account_state,
        operation_log_context=operation_log_context,
        mark_unknown=_mark_unknown,
        mark_refresh_failure=_mark_refresh_failure,
    )


def _durable_submit(
    *, account_id: int, email: str, trigger: str, batch_id: int | None,
    data: Mapping[str, Any], idempotency_key: str,
) -> dict[str, Any]:
    return _submission._durable_submit(
        account_id=account_id, email=email, trigger=trigger, batch_id=batch_id, data=data,
        idempotency_key=idempotency_key, snapshot_for_submission=_snapshot_for_submission,
    )


def enqueue_refresh(
    filename: str, *, trigger: str = "manual", batch_id: str | int | None = None,
    idempotency_key: str | None = None, reconcile: bool = False, allow_unknown_manual_retry: bool = False,
) -> dict[str, Any]:
    return _submission.enqueue_refresh(
        filename, trigger=trigger, batch_id=batch_id, idempotency_key=idempotency_key,
        reconcile=reconcile, allow_unknown_manual_retry=allow_unknown_manual_retry,
        decorate_row=decorate_row, reconciliation_account_ids=_reconciliation_account_ids,
        register_worker=_register_worker, durable_submit=_durable_submit, update_account_state=_update_account_state,
    )


def _reconcile_abandoned_refresh_markers(rows: list[Mapping[str, Any]]) -> int:
    return _fence._reconcile_abandoned_refresh_markers(rows, mark_unknown=_mark_unknown)


def enqueue_due_credentials() -> dict[str, int]:
    return _producer.enqueue_due_credentials(
        reconcile_abandoned_refresh_markers=_reconcile_abandoned_refresh_markers,
        reconciliation_account_ids=_reconciliation_account_ids,
        decorate_row=decorate_row, registered_account_id=_registered_account_id, enqueue_refresh=enqueue_refresh,
    )


def _execute_legacy_run(run_id: int) -> dict[str, Any]:
    return _control._execute_legacy_run(run_id, register_worker=_register_worker)


def resume_queued(*, limit: int | None = None) -> int:
    return _control.resume_queued(register_worker=_register_worker, limit=limit)


def request_cancel(
    *, run_id: int | None = None, email: str = "", account_id: int | None = None,
) -> dict[str, Any]:
    return _control.request_cancel(
        run_id=run_id, email=email, account_id=account_id, update_account_state=_update_account_state,
    )

def _register_worker() -> bool:
    """Register the task type once; dispatch ownership stays in the gateway."""
    global _HANDLER_REGISTERED
    with _HANDLER_LOCK:
        if _HANDLER_REGISTERED:
            return False
        if not _gateway_supports_operation_context():
            raise RuntimeError("Codex token refresh 需要已部署的 durable operation handler gateway")
        task_gateway.register_operation_handler(
            TASK_TYPE,
            _handle_operation_context,
            source_systems=("native_operations",),
            config_allowlist=_CONFIG_ALLOWLIST,
        )
        _HANDLER_REGISTERED = True
    task_gateway.notify_dispatch()
    return True


def _scheduler_loop() -> None:
    initial = max(10, min(3600, int(getattr(_cfg, "CODEX_TOKEN_REFRESH_INITIAL_DELAY_SECONDS", 120) or 120)))
    scheduler_state.run_periodic(
        task=SCHEDULER_TASK,
        label="Codex Token Refresh",
        work=enqueue_due_credentials,
        enabled=scheduler_enabled,
        interval_seconds=scheduler_interval_seconds,
        initial_delay_seconds=initial,
        stop=_SCHEDULER.stop_event,
        lifecycle=_SCHEDULER,
    )


def start_periodic_refresher() -> bool:
    """Start one observable producer; work remains behind runtime admission."""
    try:
        started = _SCHEDULER.start(_scheduler_loop, before_start=_register_worker)
    except Exception:
        logger.exception("Periodic scheduler start failed; it may be retried")
        return False

    return started


def stop_periodic_refresher(timeout: float = 2.0) -> bool:
    return _SCHEDULER.stop(timeout)


def scheduler_status() -> dict:
    return _SCHEDULER.status(enabled=scheduler_enabled())
