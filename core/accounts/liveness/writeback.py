"""查活结果的本地写回与刷新 AT 回执确认。"""
from __future__ import annotations

from types import ModuleType


def _save_live_result(entry, account_id: int, result: dict, *, email: str, operation_context, result_writer):
    """写入业务结果，成功后再记录邮箱事实。"""
    from core.accounts.email_invalid import mark_invalid_email_result
    from core.auth.browser.auth_context import CancellationRequested

    from core.storage.accounts.credential_results import bind_fence

    bind_fence(result, getattr(operation_context, "execution_fence", None))
    saved = result_writer(result) if callable(result_writer) else entry.db.update_account_liveness(account_id, result)
    if saved:
        try:
            mark_invalid_email_result(
                account_id, email, result, operation_context=operation_context,
                checkpoint=lambda: entry._checkpoint(operation_context, "邮箱失效事实写入前检查任务状态"),
            )
        except CancellationRequested as exc:
            # 认证层取消统一交回既有维护任务取消收口，不能降为存储或驱动故障。
            raise entry.OperationCancelled(str(exc) or "用户手动停止维护任务") from exc
    return saved


def _writeback_live_result(
    entry, account_id: int, result: dict, *, operation_context, current_boundary, save_result,
) -> bool:
    """写回当前结果，再收口等待本地确认的刷新回执。"""
    try:
        writeback_ok = bool(save_result(account_id, result))
    except (
        entry.OperationCancelled,
        entry.account_task_store.OperationLeaseLost,
        entry.account_task_store.OperationAccountDeactivated,
        *entry.account_task_store.SETTLEMENT_CONTROL_ERRORS,
    ):
        raise
    except Exception:
        refresh_boundary = current_boundary()
        if refresh_boundary and refresh_boundary.get("pending_confirmation"):
            entry._record_refresh_receipt(
                operation_context,
                refresh_boundary,
                "local_commit_required",
                {
                    "remote_result_confirmed": True,
                    "local_business_writeback_confirmed": False,
                    "local_readback_confirmed": False,
                    "response_observed": True,
                },
            )
        raise
    refresh_boundary = current_boundary()
    if refresh_boundary and refresh_boundary.get("pending_confirmation"):
        refresh_confirmed = entry._confirm_refresh_receipt(
            context=operation_context,
            boundary=refresh_boundary,
            result=result,
            account_id=account_id,
            writeback_ok=writeback_ok,
        )
        if not refresh_confirmed:
            try:
                save_result(account_id, result)
            except (
                entry.account_task_store.OperationSettlementPending,
                entry.account_task_store.OperationSettlementConflict,
                entry.account_task_store.OperationSettlementFenced,
            ):
                raise
            except Exception:
                entry.logger.exception("[查活] 远端刷新未确认状态写回失败: account_id=%s", account_id)
    return writeback_ok


def confirm_refresh_receipt(
    entry: ModuleType, *, context, boundary: dict | None, result: dict, account_id: int, writeback_ok: bool,
) -> bool:
    """Confirm AT refresh only after remote, business, and readback evidence."""
    if context is None or not boundary or not boundary.get("pending_confirmation"):
        return True
    token = str(result.get("access_token") or "").strip()
    remote_result_confirmed = bool(result.get("ok") and token)
    local_business_writeback_confirmed = bool(writeback_ok)
    account_after = entry.db.get_account(account_id) if local_business_writeback_confirmed else None
    expected_status = str(result.get("status") or "").strip()
    stored_token = str((account_after or {}).get("access_token") or "").strip()
    local_readback_confirmed = bool(
        account_after
        and bool((account_after or {}).get("live_check_ok"))
        and str((account_after or {}).get("live_check_status") or "").strip() == expected_status
        and stored_token == token
    )
    evidence = {
        "remote_result_confirmed": remote_result_confirmed,
        "local_business_writeback_confirmed": local_business_writeback_confirmed,
        "local_readback_confirmed": local_readback_confirmed,
        "response_observed": True,
    }
    if all(evidence.values()):
        entry._record_refresh_receipt(context, boundary, "confirmed", evidence)
        return True
    entry._record_refresh_receipt(context, boundary, "local_commit_required", evidence)
    result["error_code"] = "refresh_local_commit_failed"
    result.update(entry._mark_refresh_reconcile_required(
        result, "刷新 AT 已收到远端响应，但本地业务写回/读回未完成，需人工对账"
    ))
    return False
