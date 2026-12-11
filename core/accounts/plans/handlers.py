"""套餐查询的历史重跑、执行器注册和 Web 动作注册。"""
from __future__ import annotations


def _retry_plan_operation(owner, task):
    """旧 Run 首次重跑补齐新增配置，已有快照保持原选择。"""
    from core.bulk_operations.execution import retry_managed
    managed_retry = retry_managed(task)
    if managed_retry is not None:
        return managed_retry
    from core.storage.operations import store
    if owner.account_task_store.operation_is_deactivated(task) or str(task.get("status") or "") in {
        "queued", "running", "cancelling", "settling", "stopping", "waiting",
    }:
        return owner.account_task_store.default_operation_retry(task)
    previous = store.get_run(int(task.get("last_run_id") or 0)) or {}
    previous_data = previous.get("data") or {}
    snapshot = dict(previous_data.get("config_snapshot") or {})
    if "auto_refresh_at_enabled" in snapshot:
        return owner.account_task_store.default_operation_retry(task)
    current = owner.account_task_store.normalize_config_snapshot(
        owner.get_config_snapshot(), allowlist=owner.PLAN_CONFIG_ALLOWLIST,
    )
    # 仅补本次新增的恢复配置，不替换原国家、支付预检或套餐预算。
    for key in ("auto_refresh_at_enabled", *owner.LIVE_CONFIG_ALLOWLIST):
        if key not in snapshot and key in current:
            snapshot[key] = current[key]
    try:
        run = store.retry_runtime_task(int(task["id"]), trigger="manual_retry",
                                      data={"retry_action": "manual_retry", "config_snapshot": snapshot})
    except (LookupError, ValueError) as exc:
        return {"accepted": False, "busy": False, "error": str(exc)}
    owner.account_task_store.notify_dispatch()
    return {"accepted": True, "busy": False, "reused": False, "task_id": int(task["id"]),
            "run_id": run["id"], "account_id": task.get("account_id"), "status": "queued"}


def register_actions(owner) -> None:
    """Keep plan snapshot retry semantics available to a fresh Web process."""
    owner.account_task_store.register_operation_actions(
        "plan_check", retry_handler=owner._retry_plan_operation,
        cancel_handler=owner.account_task_store.default_operation_cancel,
        terminate_handler=owner.account_task_store.default_operation_terminate,
    )


def register_operation_handlers(owner) -> bool:
    register = getattr(owner.account_task_store, "register_operation_handler", None)
    if not callable(register):
        return False
    register(
        "plan_check",
        owner._handle_plan_operation,
        source_systems=("native_operations",),
        config_allowlist=owner.PLAN_CONFIG_ALLOWLIST,
    )
    owner.register_actions()
    return True


def start_dispatcher(owner) -> bool:
    if not owner.register_operation_handlers():
        return False
    starter = getattr(owner.account_task_store, "start_dispatcher", None)
    return bool(starter()) if callable(starter) else False
