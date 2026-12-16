"""单次 AT 刷新请求的远端意图与回执边界。"""
from __future__ import annotations


def _refresh_auth_operation(driver_name) -> str:
    """按实际驱动标记认证阶段，同时保留旧回执的版本标识。"""
    return {
        "protocol": "protocol_auth",
        "protocol_v2": "protocol_v2_auth",
        "protocol_v3": "protocol_v3_auth",
        "rust": "rust_refresh",
        "sentinel_rs": "rust_refresh",
        "sentinel-rs": "rust_refresh",
        "browser_roxy": "roxy_login",
        "roxy_browser": "roxy_login",
    }.get(str(driver_name or "").strip().lower(), "token_refresh")


def invoke_refresh_once(
    entry, call, *, driver_name, operation_context, trigger, force_refresh, reporter,
    current_boundary, publish_boundary, close_unsubmitted_boundary,
):
    """在网络预检完成后建立远端请求边界，并执行一次刷新。"""
    from core.network.at_transport_recovery import AtRecoveryTimeout, network_failure

    if operation_context is None:
        return call(None)
    boundary = current_boundary()
    prior_unknown = bool(boundary and boundary.get("receipt_outcome") in {
        "unknown", "response_received", "local_commit_required",
    })

    def begin_remote_request() -> None:
        if current_boundary() is not None:
            return
        request_id = f"token-refresh:{operation_context.run_id}:{entry.uuid.uuid4().hex}"
        # 只有匿名网络预检完成后才持久化边界；不记录 Token、密码、代理或原始响应。
        operation_context.remote_request_started(
            "token_refresh",
            request_id=request_id,
            detail={
                "driver": str(driver_name or "unknown"),
                "trigger": str(trigger or "manual"),
            },
        )
        publish_boundary({
            "action": "token_refresh",
            "request_id": request_id,
            "receipt_outcome": "started",
            "pending_confirmation": False,
        })

    try:
        remote_result = call(begin_remote_request)
        # 兼容适配器和未调用回调的测试替身保持保守策略：只有明确的预检错误
        # 才不打开“结果未知”的安全栅栏。
        if current_boundary() is None and not entry._refresh_result_before_remote_boundary(remote_result):
            begin_remote_request()
    except entry.account_task_store.OperationLeaseLost:
        raise
    except AtRecoveryTimeout:
        raise
    except entry.OperationCancelled as exc:
        entry._record_refresh_receipt(
            operation_context,
            current_boundary(),
            "unknown",
            {"response_observed": False, "cancelled": True},
        )
        raise exc
    except (
        entry.account_task_store.OperationSettlementPending,
        entry.account_task_store.OperationSettlementConflict,
        entry.account_task_store.OperationSettlementFenced,
    ):
        raise
    except Exception as exc:
        if current_boundary() is None:
            # 适配器未报告阶段就抛错时，保守地按远端结果未知处理。
            begin_remote_request()
        transport_failure = network_failure(error=exc) if force_refresh else None
        entry._record_refresh_receipt(
            operation_context,
            current_boundary(),
            "unknown",
            {
                "response_observed": bool((transport_failure or {}).get("response_observed")),
                "exception_type": type(exc).__name__,
            },
        )
        return entry._mark_refresh_reconcile_required(
            {
                "error": "refresh_driver_exception",
                "error_category": "network" if transport_failure else "runtime",
                "auth_diagnostics": {
                    "operation": _refresh_auth_operation(driver_name),
                    "failure_kind": "runtime_exception",
                    "exception_type": type(exc).__name__[:80],
                    **(transport_failure or {}),
                },
            },
        )

    if not isinstance(remote_result, dict):
        entry._record_refresh_receipt(
            operation_context,
            current_boundary(),
            "unknown",
            {"response_observed": True, "response_type": type(remote_result).__name__},
        )
        return entry._mark_refresh_reconcile_required({"error": "refresh_result_invalid"})
    if entry._refresh_result_not_submitted(remote_result):
        if prior_unknown:
            reporter.note(
                stage="authenticate", message="本轮尚未派发认证请求，前次未知回执继续保留",
                detail={"attempt_not_submitted": True, "previous_receipt_preserved": True},
            )
            return entry._mark_refresh_reconcile_required(remote_result)
        entry._record_refresh_receipt(
            operation_context, current_boundary(), "not_submitted",
            {
                "mutation_submitted": False,
                "action_dispatched": False,
                "cause_code": entry._safe_refresh_cause_code(remote_result),
            },
        )
        # 旧认证没有提交，浏览器兜底应建立自己的全新 intent。
        close_unsubmitted_boundary()
        return remote_result
    if entry._refresh_result_is_unknown(remote_result) and not entry._refresh_result_before_remote_boundary(remote_result):
        entry._record_refresh_receipt(
            operation_context,
            current_boundary(),
            "unknown",
            {
                "response_observed": entry._unknown_refresh_response_observed(remote_result),
                "status": remote_result.get("status"),
            },
        )
        return entry._mark_refresh_reconcile_required(remote_result)
    if remote_result.get("ok") and str(remote_result.get("access_token") or "").strip():
        entry._record_refresh_receipt(
            operation_context,
            current_boundary(),
            "response_received",
            {
                "response_observed": True,
                "remote_result_confirmed": True,
                "status": remote_result.get("status"),
            },
        )
        return remote_result
    if entry._refresh_result_is_rejected(remote_result):
        if prior_unknown:
            reporter.note(
                stage="authenticate", message="本轮认证被拒绝，前次未知回执继续保留",
                detail={"attempt_rejected": True, "previous_receipt_preserved": True},
            )
            return entry._mark_refresh_reconcile_required(remote_result)
        entry._record_refresh_receipt(
            operation_context,
            current_boundary(),
            "rejected",
            {
                "response_observed": True,
                "status": remote_result.get("status"),
                "error_code": remote_result.get("error_code") or remote_result.get("error"),
            },
        )
        return remote_result
    if entry._refresh_result_before_remote_boundary(remote_result):
        return entry._mark_refresh_reconcile_required(remote_result) if prior_unknown else remote_result
    entry._record_refresh_receipt(
        operation_context,
        current_boundary(),
        "unknown",
        {
            "response_observed": entry._unknown_refresh_response_observed(remote_result),
            "status": remote_result.get("status"),
        },
    )
    return entry._mark_refresh_reconcile_required(remote_result)


def checkpoint(entry, context, message: str = "用户手动停止维护任务") -> None:
    if context is not None:
        context.checkpoint(message)
        # The normal token poll is intentionally throttled.  A remote request
        # boundary is a safety fence, so cancellation must be observed again
        # immediately after the heartbeat rather than waiting for the next
        # throttled poll.
        if context.is_cancel_requested(force=True):
            raise entry.OperationCancelled(message)


def _record_refresh_receipt(context, boundary: dict | None, outcome: str, detail: dict | None = None) -> None:
    """Persist one refresh receipt without swallowing a safety-boundary error."""
    if context is None or not boundary:
        return
    context.remote_request_receipt(
        outcome=outcome,
        action=str(boundary["action"]),
        request_id=str(boundary["request_id"]),
        detail=dict(detail or {}),
    )
    boundary["receipt_outcome"] = str(outcome)
    boundary["pending_confirmation"] = str(outcome) == "response_received"
    boundary["diagnostic_receipt_detail"] = {
        key: detail[key] for key in ("response_observed", "remote_result_confirmed", "local_business_writeback_confirmed")
        if isinstance(detail, dict) and type(detail.get(key)) is bool
    }
