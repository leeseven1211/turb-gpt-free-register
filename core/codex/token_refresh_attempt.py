"""Codex Token 单次刷新预检、远端响应后的持久化与结算。"""
from __future__ import annotations

import logging
import uuid
from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import (
    REQUEST_UNKNOWN,
    TokenRefreshCancelledError,
    TokenRefreshError,
    TokenRefreshRequestUnknownError,
    _attach_remote_request_id,
    _observed_refresh_error,
    _safe_error,
    _safe_text,
)
from core.codex.token_refresh_metadata import oauth_metadata
from core.codex.token_refresh_remote_attempt import request_with_receipts
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.runtime import OperationCancelled

logger = logging.getLogger("core.codex_token_refresh_service")

def _report(report: Callable[..., Any] | None, **event: Any) -> None:
    """Best-effort event reporting; a telemetry failure cannot resend OAuth."""
    if report is None:
        return
    try:
        report(**event)
    except Exception:
        logger.exception("Codex token refresh progress writeback failed")


def _checkpoint(checkpoint: Callable[..., Any] | None) -> None:
    if checkpoint is not None:
        checkpoint()

def _perform_refresh(
    filename: str,
    *,
    mark_pending: Callable[[str], Any],
    load_credential: Callable[..., tuple[dict[str, Any], str, str]],
    request_refresh: Callable[..., dict[str, Any]],
    build_updated_credential: Callable[..., tuple[dict[str, Any], bool]],
    persist_refreshed_credential: Callable[..., None],
    sync_sub2_if_needed: Callable[..., dict[str, Any]],
    capture_settlement_marker: Callable[..., dict],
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
    """执行原生与兼容入口共用的单次凭证刷新。"""
    cancel = is_cancel_requested or (lambda: False)
    _report(report, stage="preflight", state="running", message="开始刷新 Codex OAuth Token")
    try:
        content, actual_filename, old_refresh_token = load_credential(filename)
        _checkpoint(checkpoint)
        if cancel():
            raise TokenRefreshCancelledError("刷新请求发出前收到取消请求")

        if persist_pending:
            try:
                mark_pending(actual_filename)
            except Exception as exc:
                error = TokenRefreshError(
                    f"刷新请求意图写入失败: {_safe_error(exc)}",
                )
                raise _observed_refresh_error(
                    error, "codex_refresh_marker_write_failed", operation="codex_refresh_marker",
                ) from exc
    except (TokenRefreshCancelledError, OperationCancelled):
        _report(report, stage="preflight", level="WARNING", event_type="note.warning", message="Codex OAuth Token 在预检完成前取消", detail={"cancelled": True})
        raise
    except Exception as exc:
        _report(
            report,
            stage="preflight",
            state="failed",
            level="ERROR",
            message="Codex OAuth Token 预检失败",
            detail={"error": _safe_error(exc)},
        )
        raise
    _report(report, stage="preflight", state="success", message="Codex OAuth Token 预检通过")
    _report(
        report,
        stage="refresh_token",
        state="running",
        message="已持久化 refresh grant 意图，准备发送一次远端请求",
        detail={
            "checkpoint": "refresh_request_dispatched",
            "retry_policy": "none",
            "request_unknown_policy": "manual_reconcile",
        },
    )
    _checkpoint(checkpoint)
    if cancel():
        raise TokenRefreshCancelledError("刷新请求发出前收到取消请求")

    remote_request_id = uuid.uuid4().hex

    def record_unknown_receipt(*, credential_persisted: bool = False) -> None:
        """Best-effort fence for post-dispatch failures; never confirm a write."""
        if on_remote_receipt is None:
            return
        try:
            on_remote_receipt(
                request_id=remote_request_id,
                outcome="unknown",
                detail={
                    "remote_response_received": True,
                    "receipt_state": "unknown",
                    "credential_persisted": bool(credential_persisted),
                    "readback_confirmed": False,
                    "terminal": False,
                },
            )
        except Exception:
            # The credential row and the remote intent marker are already
            # fenced. Recovery must treat the remaining response/intent as
            # unknown even if this secondary diagnostic write fails.
            logger.exception("记录 Codex token refresh unknown receipt 失败")

    token_response = request_with_receipts(
        old_refresh_token,
        remote_request_id,
        request_refresh=request_refresh,
        config_snapshot=config_snapshot,
        on_remote_dispatch=on_remote_dispatch,
        on_remote_response=on_remote_response,
        on_remote_receipt=on_remote_receipt,
        diagnostic_actions=diagnostic_actions,
    )
    # The HTTP response may already contain a rotated refresh token. From
    # this boundary onward, cancellation is deliberately not a checkpoint:
    # it must not interrupt the write/readback/confirmed/finish settlement.
    # The durable handler supplies a lease-only fence callback so a genuinely
    # lost lease still prevents an unauthorized local write and preserves the
    # response as request_unknown for reconciliation.
    if post_response_fence is not None:
        post_response_fence()
    _report(
        report,
        stage="refresh_token",
        state="running",
        message="远端已返回 refresh grant 结果，正在确认本地凭证",
        detail={"checkpoint": "remote_response_received", "remote_response_received": True},
    )
    if mark_settling is not None:
        try:
            mark_settling()
        except Exception:
            # The remote response already exists. Continue once with local
            # persistence; the caller will fence the run if terminal storage
            # later fails.
            logger.exception("标记 Codex token refresh settling 失败")
    _report(report, stage="credential_persist", state="running", message="正在保存刷新凭据并读回核对")
    try:
        updated, rotated = build_updated_credential(content, token_response)
        persist_refreshed_credential(
            actual_filename,
            updated,
            clear_refresh_marker=not defer_refresh_marker_clear,
        )
    except TokenRefreshRequestUnknownError as exc:
        _report(report, stage="credential_persist", state="failed", message="刷新凭据的保存或读回未确认")
        _attach_remote_request_id(exc, remote_request_id)
        record_unknown_receipt(
            credential_persisted=bool(getattr(exc, "credential_persisted", False)),
        )
        raise
    except Exception as exc:
        _report(report, stage="credential_persist", state="failed", message="刷新凭据的保存或读回未完成")
        _attach_remote_request_id(exc, remote_request_id)
        record_unknown_receipt()
        raise
    _report(report, stage="credential_persist", state="success", message="刷新凭据已保存并读回核对")
    if diagnostic_actions is not None:
        diagnostic_actions.extend((
            diagnostics.local_action("codex_credential_save", True, request_id=remote_request_id),
            diagnostics.readback_action("codex_credential_readback", True, request_id=remote_request_id),
        ))

    # ``confirmed`` is deliberately after write + readback. A process crash
    # between the HTTP response and this point leaves the durable intent in
    # response_received/unknown, which recovery must fence instead of retrying.
    _report(report, stage="credential_confirm", state="running", message="正在确认本次刷新凭据回执")
    if on_remote_receipt is not None:
        try:
            on_remote_receipt(
                request_id=remote_request_id,
                outcome="confirmed",
                detail={
                    "remote_response_received": True,
                    "receipt_state": "confirmed",
                    "credential_persisted": True,
                    "readback_confirmed": True,
                    "terminal": True,
                },
            )
        except Exception as exc:
            _report(report, stage="credential_confirm", state="failed", message="凭据已保存，刷新确认回执尚未保存")
            error = TokenRefreshRequestUnknownError(
                f"{REQUEST_UNKNOWN}: confirmed receipt writeback failed: {_safe_error(exc)}",
                remote_response_received=True,
                credential_persisted=True,
                remote_request_id=remote_request_id,
            )
            raise _observed_refresh_error(
                error, "codex_refresh_receipt_write_failed", operation="codex_refresh_receipt",
            ) from exc
    _report(report, stage="credential_confirm", state="success", message="本次刷新凭据及读回结果已确认")
    metadata = oauth_metadata(updated)
    sync_details = {}
    try:
        # 巡检固定原后端与目标 ID，由持久修复阶段接续，避免配置切换后泛导入到新后端。
        sync_result = (sync_sub2_if_needed(actual_filename, diagnostic_details=sync_details) if sync_sub2api
                       else {"status": "deferred_to_original_targets"})
    except Exception as exc:
        sync_details["exception"] = exc
        sync_result = {"status": "failed", "error": _safe_error(exc)}
    if diagnostic_sync is not None:
        diagnostic_sync.append((sync_result, sync_details.get("exception")))
    settlement_marker = None
    if defer_refresh_marker_clear and marker_run_id is not None:
        from core.storage.operations.common import settlement_scope
        with settlement_scope(marker_domain):
            fence = marker_fence or {}
            settlement_marker = capture_settlement_marker(
                actual_filename, marker_run_id, updated,
                execution_id=str(fence["execution_id"]), lease_token=str(fence["lease_token"]),
            )
    summary = {
        "ok": True,
        "status": "success",
        "filename": actual_filename,
        "email": str(updated.get("email") or ""),
        "expired": str(updated.get("expired") or ""),
        "credential_persisted": True,
        # ``operation._scrub`` intentionally removes keys containing "token"
        # from durable summaries. Keep this proof under a neutral metadata
        # name; the credential itself is never included in the summary.
        "credential_rotated": rotated,
        "checkpoint": "credential_persisted",
        "remote_request_id": remote_request_id,
        "remote_response_received": True,
        "action_dispatched": True,
        "retryable": False,
        "sub2_sync": sync_result.get("status"),
        **metadata,
    }
    if sync_result.get("status") == "failed":
        summary["sub2_sync_error"] = _safe_text(sync_result.get("error"))
    if sync_result.get("reason_code"):
        summary["sub2_sync_reason_code"] = sync_result["reason_code"]
        summary["sub2_sync_message"] = sync_result["message"]
    if settlement_marker:
        summary["_settlement_marker"] = settlement_marker
    _report(
        report,
        stage="refresh_token",
        state="success",
        message="Codex OAuth Token 刷新成功",
        detail={
            "checkpoint": "credential_persisted",
            "credential_persisted": True,
            "credential_rotated": rotated,
            "sub2_sync": sync_result.get("status"),
        },
    )
    return summary
