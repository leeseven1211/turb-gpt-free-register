"""套餐查询的历史重跑、执行器注册和 Web 动作注册。"""
from __future__ import annotations


def legacy_retry_snapshot(snapshot: dict, current: dict, live_keys) -> dict:
    """单项和批量重跑共享补键规则，历史认证模式不随当前配置变化。"""
    from core.accounts.liveness.settings import migrate_refresh_snapshot

    result = migrate_refresh_snapshot({"auth_profile_mode": "current", **snapshot})
    for key in ("auto_refresh_at_enabled", *live_keys):
        if key not in result and key in current:
            result[key] = current[key]
    return result


def _retry_plan_operation(owner, task):
    """新 Run 迁移退役刷新选择器，其他套餐与认证策略保持冻结。"""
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
    from core.accounts.liveness.settings import migrate_refresh_snapshot

    original = snapshot
    if "auto_refresh_at_enabled" not in snapshot:
        current = owner.account_task_store.normalize_config_snapshot(
            owner.get_config_snapshot(), allowlist=owner.PLAN_CONFIG_ALLOWLIST,
        )
        snapshot = legacy_retry_snapshot(snapshot, current, owner.LIVE_CONFIG_ALLOWLIST)
    else:
        snapshot = migrate_refresh_snapshot(snapshot)
    if snapshot == original:
        return owner.account_task_store.default_operation_retry(task)
    updates = {"retry_action": "manual_retry", "config_snapshot": snapshot,
               "refresh_protocol_migration": {"source_run_id": int(previous.get("id") or task.get("last_run_id") or 0),
                                              "reason": "unified_protocol"}}
    try:
        run = store.retry_runtime_task(int(task["id"]), trigger="manual_retry", data=updates)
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


def _handle_plan_operation(owner, context):
    if context.account_id is None:
        owner._ReporterAdapter(context.task_id, context).stage("preflight", "failed", "套餐查询缺少账号", level="ERROR")
        context.finish(status="failed", message="套餐查询缺少账号", error="套餐查询缺少账号",
                       diagnostic={"primary": owner.accounts_health.issue(
                           "maintenance_account_missing", stage="preflight", operation="plan_check", component="account",
                       )})
        return None
    data = context.run.get("data") if isinstance(context.run.get("data"), dict) else {}
    account = owner.db.get_account(int(context.account_id))
    if not account:
        context.finish(status="cancelled", message="账号不存在，取消套餐查询", error="账号不存在",
                       diagnostic=owner.accounts_health.stopped("preflight", "plan_check"))
        return None
    access_token = str((account or {}).get("access_token") or "").strip()
    email = str((account or {}).get("email") or context.email or "").strip()
    standalone = not str(context.run.get("trigger") or "").startswith("registration")
    auto_refresh = standalone and bool(owner._snapshot_value(context.config_snapshot, "auto_refresh_at_enabled", False))
    if not access_token and not auto_refresh:
        error = "账号缺少 access_token"
        owner._ReporterAdapter(context.task_id, context).stage("preflight", "failed", error, level="ERROR")
        owner.db.update_account_plan_check(
            acc_id=int(context.account_id),
            result={"ok": False, "status": "failed", "error": error},
        )
        context.finish(status="failed", message=error, error=error,
                       diagnostic=owner.accounts_health.plan_observation(
                           {"error": error}, summary={}, status="failed", stage="preflight",
                       ))
        return None
    with context.lease(resource_family="openai_interactive", scope_kind="final"):
        with owner.operation_log_context(context, stage="preflight"):
            recovery = None
            if auto_refresh:
                from core.accounts.plans.at_recovery import PlanAtRecovery
                recovery = PlanAtRecovery(context, account_id=int(context.account_id), email=email,
                                          config_snapshot=context.config_snapshot)
            owner._run_plan_check(
                account_id=int(context.account_id),
                email=email,
                access_token=access_token,
                trigger=str(context.run.get("trigger") or "manual"),
                proxy=None,
                timezone_offset_min=str(data.get("timezone_offset_min") or "-"),
                task_id=int(context.task_id),
                operation_context=context,
                release_queue_slot=False,
                config_snapshot=context.config_snapshot,
                proxy_source=str(
                    data.get("proxy_source")
                    or owner._snapshot_value(context.config_snapshot, "route_source")
                    or ""
                ).strip() or None,
                countries=data.get("countries") if isinstance(data.get("countries"), list) else None,
                at_recovery=recovery,
            )
    return None


class _RegistrationExecutorCompatibility:
    """Keep the old registration-pool patch surface without a local worker."""

    def submit(self, *_args, **_kwargs):
        raise RuntimeError(
            "plan_check native operations must be submitted through task_gateway"
        )


def _checkpoint(context, message: str = "用户手动停止套餐查询") -> None:
    if context is not None:
        context.checkpoint(message)
