"""历史账号任务及 WebUI runtime 的既有动作入口。"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from core.storage.operations import legacy_account_intents as db
from core.storage.operations import store as operation_task_store
from core.accounts import operation_settings
from core.accounts.liveness import service as live_check_service
from core.accounts.operation_coordinator import RUNTIME_SOURCE_SYSTEM
from core.accounts.plans import service as plan_check_service
from core.codex import operation_service as codex_operation_service
from core.codex import token_refresh_service as codex_token_refresh_service
from core.operations import task_gateway
from core.operations import task_gateway as account_task_store

runtime_logger = logging.getLogger("webui.runtime")


def _registration_retry_job_id(task: Mapping) -> int | None:
    """保持显式下一动作优先于最后 Run 来源的历史路由规则。"""
    next_action = (task.get("next_actions") or [{}])[0]
    if isinstance(next_action, Mapping):
        source_job_id = next_action.get("source_job_id")
        if str(next_action.get("action") or "") in {"registration_resume", "registration_retry"} and source_job_id:
            return int(source_job_id)
    runs = task.get("runs") or []
    latest = runs[-1] if runs else {}
    source_id = str(latest.get("source_id") or "")
    if str(latest.get("source_system") or "") == "registration_jobs" and source_id.isdigit():
        return int(source_id)
    return None


def retry_legacy_account_task(task_id: int, *, operation_logger: logging.Logger | None = None) -> tuple[dict, int]:
    """Resolve a historical account task to its current retry service."""
    task = account_task_store.get_task(task_id)
    if not task:
        return {"ok": False, "error": "任务实例不存在"}, 404
    from core.bulk_operations.execution import retry_managed
    managed_retry = retry_managed(task)
    if managed_retry is not None:
        return {"ok": True, **managed_retry}, 202
    if task.get("status") in {"queued", "running"}:
        return {"ok": False, "error": "任务仍在执行"}, 409
    account = db.get_account(int(task.get("account_id") or 0))
    if not account:
        return {"ok": False, "error": "关联账号不存在"}, 404
    if db.account_is_deactivated(account):
        return {
            "ok": False,
            "deactivated": True,
            "error": "账号已废号，不能重跑",
        }, 409
    task_type = str(task.get("task_type") or "")
    if task_type in {"live_check", "token_refresh"}:
        queued = live_check_service.enqueue_account_live_check(
            account_id=int(account["id"]),
            email=str(account.get("email") or ""),
            trigger="token_refresh_manual_retry" if task_type == "token_refresh" else "manual_retry",
            proxy=None,
            force_refresh=task_type == "token_refresh",
        )
    elif task_type == "plan_check":
        queued = plan_check_service.enqueue_account_plan_check(
            account_id=int(account["id"]),
            email=str(account.get("email") or ""),
            access_token=str(account.get("access_token") or ""),
            trigger="manual_retry",
            proxy=None,
        )
    elif task_type == "codex_retry":
        queued = codex_operation_service.submit(
            email=str(account.get("email") or ""),
            trigger="manual_retry",
        )
    elif task_type in {"account_setup_retry", "password_setup", "password_change", "password_reset_required", "twofa_setup", "twofa_change"}:
        step_map = {
            "account_setup_retry": None,
            "password_setup": {"password"},
            "password_change": {"password"},
            "password_reset_required": {"password"},
            "twofa_setup": {"twofa"},
            "twofa_change": {"twofa"},
        }
        operation_map = {
            "password_change": "password_change",
            "password_reset_required": "password_reset_required",
            "twofa_change": "twofa_change",
        }
        from config.account import completion_settings
        from core.accounts import operation_coordinator, operation_handlers

        queued = operation_coordinator.enqueue_account_setup(
            int(account["id"]),
            trigger="manual_retry",
            steps=step_map[task_type],
            task_type=task_type,
            operation=operation_map.get(task_type),
            snapshot_bundle=operation_settings.runtime_execution_settings(completion_settings(), operation_logger=runtime_logger),
            register_handlers=operation_handlers.register_runtime_handlers,
            operation_logger=operation_logger or runtime_logger,
        )
    elif task_type == "account_completion":
        from config.account import completion_settings
        from core.accounts import operation_coordinator, operation_handlers

        queued = operation_coordinator.enqueue_account_completion(
            int(account["id"]),
            trigger="manual_retry_completion",
            snapshot_bundle=operation_settings.runtime_execution_settings(completion_settings(), operation_logger=runtime_logger),
            register_handlers=operation_handlers.register_runtime_handlers,
            operation_logger=operation_logger or runtime_logger,
        )
    elif task_type == "codex_token_refresh":
        summary = task.get("result_summary") if isinstance(task.get("result_summary"), dict) else {}
        task_data = task.get("data") if isinstance(task.get("data"), dict) else {}
        filename = str(
            summary.get("filename")
            or task_data.get("credential_filename")
            or ""
        )
        queued = codex_token_refresh_service.enqueue_refresh(
            filename,
            trigger="manual_task_center_retry",
            allow_unknown_manual_retry=True,
        )
    else:
        return {"ok": False, "error": "该任务类型暂不支持重跑"}, 400
    if queued.get("busy"):
        return {"ok": False, **queued}, 409
    if not queued.get("accepted"):
        return {"ok": False, **queued}, 400
    return {"ok": True, **queued}, 202


def retry_runtime_task(task: Mapping[str, Any]) -> dict[str, Any]:
    from core.bulk_operations.execution import retry_managed
    managed_retry = retry_managed(task)
    if managed_retry is not None:
        return managed_retry
    if str(task.get("source_system") or "") != RUNTIME_SOURCE_SYSTEM:
        return {"accepted": False, "busy": False, "error": "任务来源不属于 WebUI runtime"}
    if task_gateway.operation_is_deactivated(task):
        return {
            "accepted": False,
            "busy": False,
            "deactivated": True,
            "error": "账号已废号，不能重跑",
        }
    account_id = int(task.get("account_id") or 0)
    if account_id and db.account_is_deactivated(db.get_account(account_id)):
        return {
            "accepted": False,
            "busy": False,
            "deactivated": True,
            "error": "账号已废号，不能重跑",
        }
    if str(task.get("status") or "").lower() in {
        "queued", "running", "cancelling", "settling", "stopping", "waiting",
    }:
        return {"accepted": False, "busy": True, "error": "任务仍在执行"}
    from core.accounts.completion import completion_plan

    data = task.get("data") if isinstance(task.get("data"), Mapping) else {}
    from core.accounts.liveness.settings import migrate_refresh_snapshot, retired_refresh_snapshot

    previous_snapshot = data.get("config_snapshot")
    snapshot = migrate_refresh_snapshot(previous_snapshot)
    if retired_refresh_snapshot(previous_snapshot) and "auth_profile_mode" not in snapshot:
        snapshot["auth_profile_mode"] = "current"
    settings = operation_settings.completion_settings_from_snapshot(snapshot)
    if task.get("task_type") == "account_completion":
        steps = set(completion_plan(db.get_account(account_id), settings)["missing_steps"])
        unavailable = operation_settings.completion_deployment_unavailable(steps, settings)
    elif task.get("task_type") != "registration_resume":
        from core.runtime.capabilities import account_setup_unavailable

        steps = set(data.get("steps") or {"password", "plan_check", "twofa"})
        unavailable = account_setup_unavailable(
            steps, settings, force_twofa_change=bool(data.get("force_twofa_change")),
            force_password_reset=task.get("task_type") in {"password_change", "password_reset_required"} or bool(data.get("force_password_reset")),
        )
    else:
        from core.registration import service as registration_service

        source_job = db.get_job(int(data.get("source_job_id") or 0))
        unavailable = registration_service.registration_deployment_unavailable(
            registration_service.registration_options_for_job(source_job),
        )
    if unavailable:
        return unavailable
    try:
        run = operation_task_store.retry_runtime_task(
            int(task["id"]),
            trigger="manual_retry",
            data={
                "retry_action": "manual_retry", "config_snapshot": snapshot,
                **({"refresh_protocol_migration": {
                    "source_run_id": int(task.get("last_run_id") or 0), "reason": "unified_protocol",
                }} if retired_refresh_snapshot(previous_snapshot) else {}),
            },
        )
    except (LookupError, ValueError) as exc:
        return {"accepted": False, "busy": False, "error": str(exc)}
    task_gateway.notify_dispatch()
    return {
        "accepted": True,
        "busy": False,
        "reused": False,
        "task_id": int(task["id"]),
        "run_id": int(run["id"]),
        "account_id": account_id or None,
        "email": str(task.get("email_snapshot") or ""),
        "status": "queued",
        "source_system": RUNTIME_SOURCE_SYSTEM,
    }


def cancel_runtime_task(task: Mapping[str, Any]) -> dict[str, Any]:
    if str(task.get("source_system") or "") != RUNTIME_SOURCE_SYSTEM:
        return {"ok": False, "error": "任务来源不属于 WebUI runtime"}
    active = next(
        (
            run for run in reversed(task.get("runs") or [])
            if str(run.get("status") or "") in {
                "queued", "running", "cancelling", "settling", "stopping", "waiting",
            }
        ),
        None,
    )
    if not active:
        return {"ok": True, "running": False, "state": "empty", "message": "任务没有活跃 attempt"}
    try:
        cancel_options = {"reason": "用户手动停止 WebUI durable operation"}
        if task.get("_expected_run_status"):
            cancel_options["expected_status"] = task["_expected_run_status"]
        run = operation_task_store.request_run_cancel(int(active["id"]), **cancel_options)
    except LookupError as exc:
        return {"ok": False, "error": str(exc)}
    if run.get("cancel_skipped"):
        return {"ok": False, **run}
    task_gateway.notify_dispatch()
    return {
        "ok": True,
        "run_id": int(active["id"]),
        "running": str(run.get("status") or "") != "cancelled",
        "state": str(run.get("status") or "cancelling"),
        "message": "已记录停止请求，任务将在安全检查点收口",
    }
