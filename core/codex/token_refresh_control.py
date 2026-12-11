"""Codex Token 刷新任务的取消、恢复唤醒和账号状态投影。"""
from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from typing import Any

from core.codex.token_refresh_contracts import RESOURCE_FAMILY, TASK_TYPE
from core.operations import task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.storage import codex as db
from core.storage.operations import runtime as operation_runtime_store

logger = logging.getLogger("core.codex_token_refresh_service")

def _update_account_state(
    email: str,
    *,
    credential_state: str | None = None,
    execution_status: str | None = None,
    last_run_status: str | None = None,
    error: str | None = None,
    active_run_id: int | None = None,
) -> None:
    if not email:
        return
    try:
        db.update_account_codex_operation_state(
            email,
            credential_state=credential_state,
            execution_status=execution_status,
            last_run_status=last_run_status,
            error=error,
            active_run_id=active_run_id,
        )
    except Exception:
        logger.exception("Codex token refresh account projection writeback failed: email=%s", email)

def _execute_legacy_run(run_id: int, *, register_worker: Callable[[], bool]) -> dict[str, Any]:
    """兼容旧测试/调用者，但把 claim、lease 和 finish 全交给 B gateway。"""
    register_worker()
    execute = getattr(task_gateway, "_execute_operation_handler", None)
    if not callable(execute):
        raise RuntimeError("durable operation gateway 缺少共享 handler 执行入口")
    payload = dict(execute(TASK_TYPE, int(run_id)))
    summary = payload.get("result_summary")
    if isinstance(summary, Mapping):
        # Preserve the old synchronous return shape for callers while the
        # gateway remains the only owner of claim/lease/terminal persistence.
        result = dict(summary)
        result.setdefault("status", payload.get("status"))
        result.setdefault("run_id", payload.get("run_id", int(run_id)))
        if "diagnostic" in payload:
            result["diagnostic"] = payload["diagnostic"]
        return result
    return payload

def resume_queued(*, register_worker: Callable[[], bool], limit: int | None = None) -> int:
    """Register and wake the shared dispatcher without claiming a run."""
    try:
        register_worker()
    except Exception:
        logger.exception("恢复 Codex token refresh handler 失败")
        return 0
    task_gateway.notify_dispatch()
    try:
        rows = operation_runtime_store.list_queued_runs(limit=int(limit or 500))
    except Exception:
        logger.exception("读取 Codex token refresh queued runs 失败")
        return 0
    return sum(1 for row in rows if str(row.get("task_type") or "") == TASK_TYPE)

def request_cancel(
    *,
    update_account_state: Callable[..., None],
    run_id: int | None = None,
    email: str = "",
    account_id: int | None = None,
) -> dict[str, Any]:
    """Persist a cooperative cancel request; no process-local cancellation state."""
    if run_id is None:
        if account_id is None and email:
            account = db.get_account_by_email(str(email).strip()) or {}
            account_id = int(account.get("id") or 0) or None
        if account_id:
            active = operation_runtime_store.active_run_for_account(
                int(account_id),
                resource_family=RESOURCE_FAMILY,
            )
            if active:
                run_id = int(active.get("id") or 0) or None
                email = str(active.get("email_snapshot") or email or "").strip()
    if not run_id:
        return {"ok": True, "running": False, "state": "empty", "message": "没有排队或运行中的 token refresh"}
    try:
        run = operation_runtime_store.request_run_cancel(
            int(run_id), reason="用户手动停止 Codex token refresh",
        )
    except LookupError as exc:
        return {"ok": False, "error": str(exc), "run_id": int(run_id)}
    status = str(run.get("status") or "cancelling")
    if not email:
        current = operation_runtime_store.get_run(int(run_id)) or {}
        email = str(current.get("email_snapshot") or "").strip()
    update_account_state(
        email,
        execution_status="empty" if status == "cancelled" else "cancelling",
        last_run_status="cancelled" if status == "cancelled" else None,
        error="用户手动停止 Codex token refresh",
        active_run_id=0 if status == "cancelled" else int(run_id),
    )
    task_gateway.notify_dispatch()
    return {
        "ok": True,
        "run_id": int(run_id),
        "running": status != "cancelled",
        "state": status,
        "message": "已记录停止请求，任务将在安全检查点收口",
    }

def is_retrying(email: str) -> bool:
    account = db.get_account_by_email(str(email or "")) or {}
    account_id = int(account.get("id") or 0)
    return bool(
        account_id
        and operation_runtime_store.active_run_for_account(
            account_id,
            resource_family=RESOURCE_FAMILY,
        )
    )

def refresh_credential(
    filename: str,
    *,
    perform_refresh: Callable[..., dict[str, Any]],
    config_snapshot: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """兼容同步调用；durable worker 使用带 fencing 的内部编排。"""
    actions, sync = [], []
    try:
        summary = perform_refresh(
            filename, config_snapshot=config_snapshot, persist_pending=False,
            diagnostic_actions=actions, diagnostic_sync=sync,
        )
    except Exception as exc:
        diagnostic_summary = {
            "error_code": getattr(exc, "code", "token_refresh_failed"),
            "remote_request_id": getattr(exc, "remote_request_id", None),
            "action_dispatched": getattr(exc, "action_dispatched", False),
            "remote_response_received": getattr(exc, "remote_response_received", False),
        }
        exc.diagnostic = diagnostics.refresh_observation(diagnostic_summary, known_actions=actions, error=exc)
        raise
    return {**summary, "diagnostic": diagnostics.refresh_observation(
        summary, known_actions=actions, sync=sync[0][0] if sync else None,
        sync_error=sync[0][1] if sync else None,
    )}
