"""查活与刷新 AT 的取消及失败终态。"""
from __future__ import annotations

from collections.abc import Callable
from types import ModuleType


def _finish_cancelled_execution(
    entry: ModuleType,
    exc: Exception,
    *,
    account_id: int,
    force_refresh: bool,
    refresh_boundary: dict | None,
    operation_context,
    preflight_open: bool,
    network_open: bool,
    reporter,
    save_result: Callable,
    observe: Callable,
    publish_result: Callable[[dict], None],
) -> dict:
    receipt_outcome = str((refresh_boundary or {}).get("receipt_outcome") or "")
    remote_unknown = bool(
        force_refresh
        and refresh_boundary
        and receipt_outcome not in {"rejected", "not_submitted"}
    )
    if remote_unknown and receipt_outcome not in {"unknown", "local_commit_required", "confirmed"}:
        entry._record_refresh_receipt(
            operation_context,
            refresh_boundary,
            "unknown",
            {"response_observed": receipt_outcome == "response_received", "cancelled": True},
        )
    result = {
        "ok": False,
        "status": "failed" if remote_unknown else "cancelled",
        "checked_at": entry.datetime.now().isoformat(timespec="seconds"),
        "error": (
            "刷新 AT 请求已跨越远端边界，取消结果待确认"
            if remote_unknown else str(exc) or "查活任务已取消"
        ),
        "cancelled": not remote_unknown,
        "error_code": "refresh_cancelled" if remote_unknown else "cancelled",
    }
    publish_result(result)
    if remote_unknown:
        result.update({
            "reconcile_required": True,
            "manual_reconcile": True,
            "next_action": "manual_reconcile",
        })
    try:
        save_result(account_id, result)
    except (entry.account_task_store.OperationSettlementPending, entry.account_task_store.OperationSettlementConflict, entry.account_task_store.OperationSettlementFenced):
        raise
    except Exception:
        entry.logger.exception("[查活] 取消状态写回失败: account_id=%s", account_id)
    if preflight_open:
        reporter.note("查活在预检完成前取消", stage="preflight", level="WARNING", detail={"cancelled": True})
    reporter.finish(
        status="failed" if remote_unknown else "cancelled",
        message="刷新 AT 请求结果待确认，需人工对账" if remote_unknown else "查活任务已取消",
        error=result["error"],
        result_summary={
            "cause_code": result["error_code"],
            "reconcile_required": remote_unknown,
            "manual_reconcile": remote_unknown,
            "next_action": result.get("next_action"),
        },
        diagnostic=observe(result, "failed" if remote_unknown else "cancelled",
                           stage="preflight" if preflight_open else "network" if network_open else None),
    )
    return result


def _finish_failed_execution(
    entry: ModuleType,
    exc: Exception,
    *,
    account_id: int,
    email: str,
    route: dict,
    force_refresh: bool,
    refresh_boundary: dict | None,
    operation_context,
    preflight_open: bool,
    network_open: bool,
    reporter,
    save_result: Callable,
    observe: Callable,
    publish_result: Callable[[dict], None],
) -> dict:
    receipt_outcome = str((refresh_boundary or {}).get("receipt_outcome") or "")
    remote_unknown = bool(
        force_refresh
        and refresh_boundary
        and receipt_outcome not in {"rejected", "not_submitted"}
    )
    if remote_unknown and receipt_outcome not in {"unknown", "local_commit_required", "confirmed"}:
        try:
            entry._record_refresh_receipt(
                operation_context,
                refresh_boundary,
                "unknown",
                {"response_observed": receipt_outcome == "response_received"},
            )
        except (entry.account_task_store.OperationSettlementPending, entry.account_task_store.OperationSettlementConflict, entry.account_task_store.OperationSettlementFenced):
            raise
        except Exception:
            entry.logger.exception("[查活] 远端刷新异常回执写入失败: account_id=%s", account_id)
    unknown = bool(force_refresh and (entry._refresh_exception_is_unknown(exc) or remote_unknown))
    result = {
        "ok": False,
        "status": "failed",
        "checked_at": entry.datetime.now().isoformat(timespec="seconds"),
        "error": f"{type(exc).__name__}: {str(exc)[:500]}",
        "error_code": str(
            getattr(exc, "code", "") or getattr(exc, "error_code", "") or ""
        ).strip() or (
            "refresh_local_commit_failed" if receipt_outcome == "local_commit_required"
            else "refresh_driver_exception"
        ),
        "auth_method": "legacy_email_otp" if force_refresh else "access_token",
    }
    publish_result(result)
    if unknown:
        result.update({
            "reconcile_required": True,
            "manual_reconcile": True,
            "next_action": "manual_reconcile",
        })
    entry._attach_auth_projection(
        result,
        auth_method=result["auth_method"],
    )
    try:
        save_result(account_id, result)
    except (entry.account_task_store.OperationSettlementPending, entry.account_task_store.OperationSettlementConflict, entry.account_task_store.OperationSettlementFenced):
        raise
    except Exception:
        entry.logger.exception("[查活] 写入异常状态失败: account_id=%s", account_id)
    entry.logger.exception("[查活] 后台异常: %s", email)
    try:
        entry._append_log(email, f"[查活] 后台异常：{result['error']}")
    except (entry.account_task_store.OperationSettlementPending, entry.account_task_store.OperationSettlementConflict, entry.account_task_store.OperationSettlementFenced):
        raise
    except Exception:
        pass
    if preflight_open:
        reporter.stage(
            "preflight", "failed", "查活预检失败",
            level="ERROR", detail={"error": result["error"]},
        )
    elif network_open:
        reporter.stage(
            "network", "failed", "查活网络线路申请失败",
            level="ERROR", detail={"error": result["error"]},
        )
    else:
        reporter.stage(
            "authenticate" if force_refresh else "access_token",
            "failed",
            "刷新 AT 后台异常" if force_refresh else "AT 验证后台异常",
            level="ERROR",
            detail={"error": result["error"]},
        )
    reporter.finish(
        status="failed",
        message="刷新 AT 结果待确认，需人工对账" if unknown else "查活后台执行异常",
        error=result["error"],
        route=route,
        result_summary={
            "cause_code": entry._safe_refresh_cause_code(result),
            "reconcile_required": unknown,
            "manual_reconcile": unknown,
            "next_action": result.get("next_action"),
        },
        diagnostic=observe(result, "failed", exception=exc,
                           stage="preflight" if preflight_open else "network" if network_open
                           else "authenticate" if force_refresh else "access_token"),
    )
    return result
