"""任务中心写入应用层：统一动作路由、历史兼容回退与既有响应契约。"""
from __future__ import annotations

import inspect
import logging
from collections.abc import Mapping

from core.storage.operations import legacy_account_intents as db
from core.storage.operations import store as operation_task_store
from core.accounts import operation_settings as operation_settings
from core.accounts.operation_coordinator import RUNTIME_SOURCE_SYSTEM as RUNTIME_SOURCE_SYSTEM
from core.accounts.deactivation import mail_scan as deactivation_mail_service  # noqa: F401
from core.accounts.liveness import service as live_check_service  # noqa: F401
from core.accounts.plans import service as plan_check_service  # noqa: F401
from core.codex import operation_service as codex_operation_service
from core.codex import token_refresh_service as codex_token_refresh_service  # noqa: F401
from core.operations import task_gateway
from core.operations import task_gateway as account_task_store  # noqa: F401
from core.operations.control_policy import (
    TERMINATION_UNAVAILABLE_MESSAGE as TERMINATION_UNAVAILABLE_MESSAGE,
    supports_task_center_termination as supports_task_center_termination,
)
from core.registration import service as registration_service

from core.operations.action_bulk import (  # noqa: F401
    _accept_bulk_operation_action,
    _accept_managed_retries,
    _accept_pending_cancellations,
)
from core.operations.action_bulk_receipts import (  # noqa: F401
    _team_bulk_payload_hash,
    accept_bulk_operation_action,
    read_team_bulk_operation_request,
)
from core.operations.action_compatibility import (  # noqa: F401
    _registration_retry_job_id,
    cancel_runtime_task,
    retry_legacy_account_task,
    retry_runtime_task,
    runtime_logger,
)

# 保留迁移前的日志归属与入口可注入的 logger。
action_logger = logging.getLogger("webui.routes.operations")
active_operation_statuses = {
    "queued", "running", "stopping", "cancelling", "settling", "waiting",
}


def _is_team_operation(task: Mapping) -> bool:
    """未绑定 Probe 尚无 Team ID，仍由 Team 来源的协调层处理重跑。"""
    return task.get("team_id") is not None or (
        task.get("source_system") == "team_management"
        and str(task.get("task_type") or "").startswith("team_")
    )


def _retry_accepts_request_key(handler) -> bool:
    """按签名选择扩展调用，处理器内部的 TypeError 仍按真实异常上报。"""
    try:
        parameters = inspect.signature(handler).parameters
    except (TypeError, ValueError):
        return False
    parameter = parameters.get("request_key")
    return bool(
        (parameter is not None
         and parameter.kind in {inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY})
        or any(value.kind == inspect.Parameter.VAR_KEYWORD for value in parameters.values())
    )


def _registered_retry_response(handler, task: dict, *, request_key: str | None, logger, team_retry: bool = False):
    """保留旧动作包络，仅向支持扩展签名的处理器传递请求键。"""
    from core.teams.errors import TeamError

    try:
        if team_retry:
            from core.teams.validation import idempotency_key
            request_key = idempotency_key(request_key, {})
        result = (
            handler(task, request_key=request_key)
            if request_key is not None and _retry_accepts_request_key(handler) else handler(task)
        )
    except TeamError as exc:
        return {
            "ok": False, "error_code": exc.code, "error": exc.message, "field": exc.field,
            "retryable": exc.retryable, "details": exc.details,
        }, exc.status
    except Exception as exc:
        logger.exception("统一任务类型重试 handler 失败：task_id=%s type=%s", task.get("id"), task.get("task_type"))
        return {"ok": False, "error": f"重试入口异常：{type(exc).__name__}: {exc}"}, 503
    payload = dict(result) if isinstance(result, dict) else {"accepted": bool(result)}
    payload.setdefault("ok", bool(payload.get("accepted", True)))
    if payload.get("busy"):
        return payload, 409
    if not payload.get("accepted", payload.get("ok")):
        return payload, 503 if payload.get("unavailable") else 409
    return payload, 202


def _get_operation_action_task(task_id: int, action: str):
    """停止前只读任务状态，避免载入与取消无关的完整事件历史。"""
    if action in {"cancel", "terminate"}:
        return operation_task_store.get_task(task_id, include_events=False)
    return operation_task_store.get_task(task_id)


def perform_operation_action(
    task_id: int,
    action: str,
    *,
    expected_status: str | None = None,
    driver_override: str | None = None,
    diagnostic_after_mfa: bool = False,
    request_key: str | None = None,
    operation_logger: logging.Logger | None = None,
):
    """读取单个任务并分发动作。"""
    task = _get_operation_action_task(task_id, action)
    if not task:
        return {"ok": False, "error": "任务不存在"}, 404
    return _dispatch_operation_action(
        task_id, task, action, expected_status=expected_status, driver_override=driver_override,
        diagnostic_after_mfa=diagnostic_after_mfa, request_key=request_key,
        operation_logger=operation_logger,
    )


def _dispatch_operation_action(
    task_id: int,
    task: dict,
    action: str,
    *,
    expected_status: str | None = None,
    driver_override: str | None = None,
    diagnostic_after_mfa: bool = False,
    request_key: str | None = None,
    operation_logger: logging.Logger | None = None,
    managed_retry_checked: bool = False,
):
    logger = operation_logger or action_logger
    task_type = str(task.get("task_type") or "").strip()
    source_system = str(task.get("source_system") or "").strip()
    current_status = str(task.get("status") or "").strip().lower()
    if expected_status and current_status != expected_status:
        return {"ok": False, "error": "任务状态已变化，请刷新后重试"}, 409
    if action == "retry":
        if _is_team_operation(task) and driver_override is None and not diagnostic_after_mfa:
            team_retry = task_gateway.operation_action(task_type, "retry", source_system=source_system)
            if team_retry is not None and _retry_accepts_request_key(team_retry):
                # Team 协调层先重放持久回执，再核验权限和活跃执行；不能由旧状态护栏抢先拒绝。
                return _registered_retry_response(
                    team_retry, task, request_key=request_key, logger=logger, team_retry=True,
                )
        if diagnostic_after_mfa:
            if not codex_operation_service.session_diagnostic_target_supported(task, driver_override):
                return {"ok": False, "error": "MFA 诊断仅支持单条非批量原生 Codex protocol 补跑任务"}, 400
        elif not managed_retry_checked:
            from core.bulk_operations.service import retry_managed_task
            try:
                retry_key = request_key
                if retry_key and len(retry_key) > 128:
                    return {"ok": False, "error": "Idempotency-Key 不能超过 128 字符"}, 422
                managed_retry = retry_managed_task(task_id, request_key=f"operations-retry:{retry_key}:{task_id}" if retry_key else None)
            except ValueError as exc:
                return {"ok": False, "error": str(exc), "error_code": getattr(exc, "code", "bulk_retry_failed")}, getattr(exc, "status", 409)
            if managed_retry is not None:
                return managed_retry, 202
        if driver_override is not None and not (
            source_system == "native_operations" and task_type == "codex_retry"
        ):
            return {"ok": False, "error": "只有原生 Codex 补跑任务支持指定 driver"}, 400
        if task_gateway.operation_is_deactivated(task):
            return {
                "ok": False,
                "deactivated": True,
                "error": "账号已废号，不能重跑",
            }, 409
        if task.get("status") in active_operation_statuses:
            return {"ok": False, "error": "任务仍在执行"}, 409
        # 驱动和本次诊断选项由 Codex 服务写入新 Run 的配置快照。
        registered_action = None if driver_override is not None or diagnostic_after_mfa else task_gateway.operation_action(
            task_type, "retry", source_system=source_system,
        )
        if registered_action is not None:
            return _registered_retry_response(registered_action, task, request_key=request_key, logger=logger)
        if source_system == "native_operations" and task_type == "codex_retry":
            retry_kwargs = {"trigger": "manual_retry"}
            if driver_override is not None:
                retry_kwargs["driver"] = driver_override
            if diagnostic_after_mfa:
                retry_kwargs["diagnostic_after_mfa"] = True
            queued = codex_operation_service.retry_task(int(task_id), **retry_kwargs)
            if queued.get("busy"):
                return {"ok": False, **queued}, 409
            if not queued.get("accepted"):
                return {"ok": False, **queued}, 503 if queued.get("unavailable") else 409
            return {"ok": True, **queued}, 202
        source_job_id = _registration_retry_job_id(task)
        if source_job_id is not None:
            result = registration_service.retry_job(source_job_id)
            status = int(result.pop("status", 200 if result.get("ok") else 400))
            return result, status
        runs = task.get("runs") or []
        latest = runs[-1] if runs else {}
        source_system = str(latest.get("source_system") or "")
        source_id = str(latest.get("source_id") or "")
        if source_system == "account_action_tasks" and source_id.isdigit():
            payload, status = retry_legacy_account_task(int(source_id), operation_logger=operation_logger)
            return payload, status
        return {"ok": False, "error": "该历史任务没有可用的重跑来源"}, 409

    if action not in {"cancel", "terminate"}:
        return {"ok": False, "error": "不支持的任务操作"}, 400
    registered_action = task_gateway.operation_action(
        task_type, action, source_system=source_system,
    )
    if registered_action is not None:
        try:
            action_task = dict(task)
            if expected_status and action == "cancel":
                action_task["_expected_run_status"] = expected_status
            result = registered_action(action_task)
        except Exception as exc:
            logger.exception("统一任务类型%s handler 失败：task_id=%s type=%s", action, task_id, task_type)
            return {"ok": False, "error": f"停止入口异常：{type(exc).__name__}: {exc}"}, 503
        payload = dict(result) if isinstance(result, dict) else {"ok": bool(result)}
        payload.setdefault("ok", True)
        return payload, 200 if payload.get("ok") else 409
    if source_system != "native_operations" or task_type != "codex_retry":
        return {"ok": False, "error": "历史兼容任务请使用原任务停止入口"}, 409
    active = next(
        (
            run for run in reversed(task.get("runs") or [])
            if run.get("status") in active_operation_statuses
        ),
        None,
    )
    if not active:
        return {"ok": True, "state": "empty", "message": "任务没有活跃 attempt"}, 200
    if action == "cancel":
        cancel_kwargs = {"run_id": int(active["id"])}
        if expected_status:
            cancel_kwargs["expected_status"] = expected_status
        result = codex_operation_service.request_cancel(**cancel_kwargs)
    else:
        result = codex_operation_service.terminate(run_id=int(active["id"]))
    return result, 200 if result.get("ok") else 409


def delete_operation(task_id: int):
    """从任务中心隐藏单个非执行中的任务，但保留审计记录。"""
    result = operation_task_store.delete_tasks([task_id])
    if task_id in result.get("deleted", []):
        payload = dict(result)
        payload.update({"ok": True, "deleted": True})
        return payload, 200
    skipped = result.get("skipped") or []
    error = skipped[0].get("error") if skipped else "任务未删除"
    status = 409 if error == "任务仍在执行，不能删除" else 404
    payload = dict(result)
    payload.update({"ok": False, "deleted": False, "error": error})
    return payload, status


def perform_bulk_action(
    task_ids: list[int],
    action: str,
    *,
    request_key: str | None = None,
    operation_logger: logging.Logger | None = None,
) -> dict:
    """保留原应用层调用签名。"""
    return accept_bulk_operation_action(action, task_ids, request_key=request_key, operation_logger=operation_logger)
