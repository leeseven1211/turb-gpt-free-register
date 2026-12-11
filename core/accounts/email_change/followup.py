"""换绑确认后的查活派发与结果投影。"""
from __future__ import annotations

import logging
from typing import Any

from core.accounts.email_change.settings import EMAIL_CHANGE_LIVE_RESOURCE_FAMILY, EMAIL_CHANGE_SOURCE_SYSTEM
from core.operations import task_gateway
from core.operations.diagnostics.adapters.account_setup import email_change_diagnostic
from core.storage.operations import store as operation_store

logger = logging.getLogger('core.email_change_service')


def _enqueue_live_check_child(context, account_id: int, email: str) -> dict[str, Any]:
    from core.accounts.liveness import service as live_check_service

    result = live_check_service.enqueue_account_live_check(
        account_id=int(account_id),
        email=str(email),
        trigger="email_change_auto",
        force_refresh=True,
        idempotency_key=f"email-change-live:{int(context.task_id)}",
        # The child handler acquires the normal openai_interactive account
        # lease. Its durable run uses a distinct family so it can be created
        # before the parent attempt is terminalized. The original actor is
        # already quiescent; the final parent lease stays owned by settlement.
        resource_family=EMAIL_CHANGE_LIVE_RESOURCE_FAMILY,
    )
    if result.get("accepted") and result.get("task_id"):
        parent = operation_store.get_task(int(context.task_id), include_events=False) or {}
        child_source_id = result.get("source_id") or result.get("task_id")
        parent_source_id = parent.get("source_id") or context.task_id
        if child_source_id:
            try:
                operation_store.register_task_dependency(
                    parent_source_system=EMAIL_CHANGE_SOURCE_SYSTEM,
                    parent_source_id=str(parent_source_id),
                    child_source_system=str(result.get("source_system") or EMAIL_CHANGE_SOURCE_SYSTEM),
                    child_source_id=str(child_source_id),
                    dependency_type="email_change_live_check",
                    payload={"account_id": int(account_id), "purpose": "post_email_change_at"},
                )
                result["dependency_registered"] = True
            except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
                raise
            except Exception as exc:
                # The child is already durable and has its own account lease;
                # preserve the confirmed parent while surfacing the handoff
                # problem for task-center follow-up.
                logger.exception("邮箱换绑查活依赖登记失败: account_id=%s", account_id)
                result["dependency_registered"] = False
                result["dependency_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    return result


def finish_success(context, state, account_id, actor_quiescent):
    try:
        child = (
            _enqueue_live_check_child(context, account_id, state.new_email)
            if actor_quiescent else {
                "accepted": False,
                "error": "原邮箱换绑会话关闭待确认",
            }
        )
    except (task_gateway.OperationSettlementPending, task_gateway.OperationSettlementConflict, task_gateway.OperationSettlementFenced):
        raise
    except Exception as exc:
        # The remote email change and local account writeback are already
        # confirmed. A local child-queue outage must not rewrite that parent
        # result as a failed remote operation.
        logger.exception("邮箱换绑后的协议查活子任务入队失败: account_id=%s", account_id)
        child = {
            "accepted": False,
            "error": f"查活子任务入队失败: {type(exc).__name__}",
        }
    summary = {
        "email_change_confirmed": True,
        "new_email": state.new_email,
        "email_closeout": state.email_closeout or {"status": "not_attempted"},
        "actor_quiescent": actor_quiescent,
        "cleanup_pending": not actor_quiescent or not bool(getattr(state.route, "release_confirmed", True)),
        "post_change_live_check": {
            "accepted": bool(child.get("accepted")),
            "task_id": child.get("task_id"),
            "run_id": child.get("run_id"),
            "status": child.get("status"),
        },
    }
    diagnostic = (
        email_change_diagnostic("closeout", request_id=state.verify_request_id)
        if (state.email_closeout or {}).get("status") != "success" else None
    )
    if child.get("accepted"):
        message = "邮箱换绑成功，已排队协议查活刷新 AT"
        if (state.email_closeout or {}).get("status") != "success":
            message = "邮箱换绑成功，但邮箱服务收口失败，已排队协议查活刷新 AT"
        return task_gateway.OperationResult.success(
            summary,
            message=message,
            diagnostic=diagnostic,
        )
    summary["post_change_live_check"]["error"] = child.get("error") or "查活子任务未入队"
    message = "邮箱换绑成功，查活刷新 AT 待后续处理"
    if (state.email_closeout or {}).get("status") != "success":
        message = "邮箱换绑成功，但邮箱服务收口失败，查活刷新 AT 待后续处理"
    return task_gateway.OperationResult.success(
        summary,
        message=message,
        diagnostic=diagnostic,
    )
