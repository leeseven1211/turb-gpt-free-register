"""Codex 授权单条任务受理和新 Run 重跑。"""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

from core.operations import run_log as task_run_log, task_gateway
from core.storage import accounts as db
from core.storage.operations import runtime as operation_task_store
from core.storage.operations.errors import duplicate_active_account_error

logger = logging.getLogger("core.codex_operation_service")


def _duplicate_result(account_id: int) -> dict:
    active = operation_task_store.active_run_for_account(account_id)
    return {
        "accepted": False,
        "busy": True,
        "error": "该账号已有排队或运行中的账号操作",
        "task_id": int(active.get("task_id") or 0) or None if active else None,
        "run_id": int(active.get("id") or 0) or None if active else None,
        "status": str(active.get("status") or "") if active else "",
    }


def submit(
    email: str,
    *,
    trigger: str = "manual",
    parent_task_id: int | None = None,
    batch_id: int | None = None,
    batch_ordinal: int | None = None,
    dispatch: bool = True,
    driver: str | None = None,
    idempotency_key: str | None = None,
    completion_auth: bool = False,
    sub2api_targets: Mapping[str, Any] | None = None,
    selected_credential_target: Mapping[str, Any] | None = None,
    config_snapshot: Mapping[str, Any] | None = None,
    source_job_id: int | None = None,
    load_snapshot,
    deployment_unavailable,
    feature_ready,
    notify_run,
) -> dict:
    """提交一个 Codex OAuth 逻辑任务和第一次 attempt。"""
    email = str(email or "").strip()
    if not email:
        return {"accepted": False, "error": "email 为空"}
    account = db.get_account_by_email(email)
    if not account:
        return {"accepted": False, "error": f"账号不存在: {email}"}
    account_id = int(account.get("id") or 0)
    if db.account_is_deactivated(account):
        return {"accepted": False, "error": "账号已废号，不能补跑 Codex"}
    snapshot = dict(config_snapshot) if config_snapshot is not None else load_snapshot(driver_override=driver)
    unavailable = deployment_unavailable(snapshot)
    if unavailable:
        return unavailable
    enabled, reason = feature_ready(snapshot)
    if not enabled:
        return {"accepted": False, "feature": "codex_retry", "error": reason, "unavailable": True}
    try:
        created = operation_task_store.create_runtime_task(
            task_type="codex_retry",
            account_id=account_id,
            email=email,
            trigger=trigger,
            parent_task_id=parent_task_id,
            batch_id=batch_id,
            batch_ordinal=batch_ordinal,
            data={
                "config_snapshot": snapshot,
                **({"completion_auth": True} if completion_auth else {}),
                **({"sub2api_targets": dict(sub2api_targets)} if sub2api_targets else {}),
                **({"selected_credential_target": dict(selected_credential_target)}
                   if selected_credential_target is not None else {}),
                **({"source_job_id": int(source_job_id)} if source_job_id is not None else {}),
            },
            idempotency_key=idempotency_key,
        )
    except Exception as exc:
        # 活跃 run 的部分唯一索引是跨进程防重事实；不再依赖进程内 email set。
        if duplicate_active_account_error(exc):
            return _duplicate_result(account_id)
        logger.exception("创建 Codex operation 失败：email=%s", email)
        return {"accepted": False, "error": f"创建任务失败：{type(exc).__name__}: {exc}"}
    if created.get("idempotent"):
        existing_run = created.get("run") if isinstance(created.get("run"), dict) else {}
        existing_status = str(existing_run.get("status") or created.get("status") or "queued")
        return {
            "accepted": True,
            "busy": existing_status in {"queued", "running", "cancelling", "settling", "waiting"},
            "reused": True,
            "task_id": int(created["id"]),
            "run_id": int(existing_run.get("id") or 0) or None,
            "account_id": account_id,
            "email": email,
            "status": existing_status,
            "trigger": str(trigger or "manual"),
        }
    run = created["run"]
    run_id = int(run["id"])
    db.update_account_codex_operation_state(
        email,
        execution_status="queued",
        active_run_id=run_id,
    )
    task_run_log.append(
        run.get("log_file"), level="INFO", message="Codex operation 已进入数据库队列",
        task_id=int(created["id"]), run_id=run_id, stage="queued", event_type="note.info",
    )
    if dispatch:
        notify_run(run_id)
        task_gateway.notify_dispatch()
    return {
        "accepted": True,
        "busy": False,
        "task_id": int(created["id"]),
        "run_id": run_id,
        "account_id": account_id,
        "email": email,
        "status": "queued",
        "trigger": str(trigger or "manual"),
    }


def session_diagnostic_target_supported(task: Mapping[str, Any], driver: str | None) -> bool:
    """诊断只作用于手动选择的单个原生协议任务，不续接批量或父子任务。"""
    if (task.get("source_system") != "native_operations" or task.get("task_type") != "codex_retry"
            or driver != "protocol"):
        return False
    for item in (task, *(task.get("runs") or [])):
        if not isinstance(item, Mapping):
            continue
        if any(item.get(key) for key in ("parent_task_id", "bulk_batch_id", "bulk_round_id", "bulk_target_id")):
            return False
        data = item.get("data")
        if isinstance(data, Mapping) and data.get("bulk_target_round_id"):
            return False
    return True


def retry_task(
    task_id: int,
    *,
    trigger: str = "manual_retry",
    driver: str | None = None,
    diagnostic_after_mfa: bool = False,
    load_snapshot,
    deployment_unavailable,
    feature_ready,
    notify_run,
) -> dict:
    if type(diagnostic_after_mfa) is not bool:
        return {"accepted": False, "error": "diagnostic_after_mfa 必须是布尔值"}
    if driver is not None and (not isinstance(driver, str) or driver not in {"roxy", "protocol"}):
        return {"accepted": False, "error": "driver 只能是 roxy 或 protocol"}
    task = operation_task_store.get_task(int(task_id))
    if not task:
        return {"accepted": False, "error": "任务不存在"}
    if diagnostic_after_mfa:
        if not session_diagnostic_target_supported(task, driver):
            return {"accepted": False, "error": "MFA 诊断仅支持单条非批量原生 Codex protocol 补跑任务"}
    else:
        from core.bulk_operations.execution import retry_managed
        managed_retry = retry_managed(task)
        if managed_retry is not None:
            return managed_retry
    if str(task.get("source_system") or "") != "native_operations":
        return {"accepted": False, "error": "该历史任务尚未迁移为原生运行任务"}
    if driver is not None and str(task.get("task_type") or "") != "codex_retry":
        return {"accepted": False, "error": "只有 Codex 补跑任务支持指定 driver"}
    account_id = int(task.get("account_id") or 0)
    account = db.get_account(account_id) if account_id else None
    if task_gateway.operation_is_deactivated(task) or db.account_is_deactivated(account):
        return {"accepted": False, "deactivated": True, "error": "账号已废号，不能重跑 Codex"}
    if operation_task_store.active_run_for_account(account_id):
        return _duplicate_result(account_id)
    snapshot = load_snapshot(driver_override=driver)
    if diagnostic_after_mfa:
        snapshot = {**snapshot, "diagnostic_after_mfa": True}
    unavailable = deployment_unavailable(snapshot)
    if unavailable:
        return unavailable
    enabled, reason = feature_ready(snapshot)
    if not enabled:
        return {"accepted": False, "feature": "codex_retry", "error": reason, "unavailable": True}
    try:
        run = operation_task_store.retry_runtime_task(
            int(task_id),
            trigger=trigger,
            data={"config_snapshot": snapshot},
        )
    except (LookupError, ValueError) as exc:
        return {"accepted": False, "error": str(exc)}
    email = str(task.get("email_snapshot") or "")
    run_id = int(run["id"])
    db.update_account_codex_operation_state(email, execution_status="queued", active_run_id=run_id)
    task_run_log.append(
        run.get("log_file"), level="INFO", message="Codex operation 作为新 Run 进入队列",
        task_id=int(task_id), run_id=run_id, stage="queued", event_type="retry.scheduled",
    )
    notify_run(run_id)
    return {"accepted": True, "task_id": int(task_id), "run_id": run_id, "account_id": account_id, "email": email, "status": "queued"}
