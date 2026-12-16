"""查活与刷新 AT 的持久任务执行、重跑及注册。

执行时从 service 读取运行依赖，保留原入口上的回调替换点。
"""
from __future__ import annotations


def _handle_live_operation(context):
    from core.accounts.liveness import service

    if context.account_id is None:
        service._reporter(context.task_id, context).stage("preflight", "failed", "查活缺少账号", level="ERROR")
        context.finish(status="failed", message="查活缺少账号", error="查活缺少账号",
                       diagnostic={"primary": service.accounts_health.issue(
                           "maintenance_account_missing", stage="preflight",
                           operation="live_check_preflight", component="account",
                       )})
        return None
    data = context.run.get("data") if isinstance(context.run.get("data"), dict) else {}
    if data.get("force_refresh"):
        from core.accounts.liveness.settings import retired_refresh_snapshot

        raw_snapshot = data.get("config_snapshot")
        if (retired_refresh_snapshot(raw_snapshot, data.get("refresh_driver"))
                or retired_refresh_snapshot(context.config_snapshot, data.get("refresh_driver"))):
            result = {
                "ok": False, "status": "failed", "retired_snapshot": True,
                "error_code": "refresh_protocol_snapshot_retired",
                "error": "旧任务所选的刷新协议已退役，请创建新的刷新任务",
            }
            return service.account_task_store.OperationResult.failed(
                result["error"], result,
                diagnostic=service.accounts_health.liveness_observation(
                    result, status="failed", refresh=True, stage="preflight",
                ),
            )
    unavailable = service.deployment_unavailable(
        force_refresh=bool(data.get("force_refresh")),
        driver=data.get("refresh_driver") if data.get("force_refresh") else data.get("driver"),
        config_snapshot=context.config_snapshot,
    )
    if unavailable:
        return service.account_task_store.OperationResult.failed(
            unavailable["error"], unavailable,
            diagnostic=service.accounts_health.liveness_observation(
                unavailable, status="failed", refresh=bool(data.get("force_refresh")), stage="preflight",
            ),
        )
    account = service.db.get_account(int(context.account_id))
    email = str((account or {}).get("email") or context.email or "").strip()
    # Email-change post-checks use a distinct durable resource family so the
    # child can be queued while the parent is settling.  Normal live-check
    # and token-refresh runs still carry ``openai_interactive`` in their run
    # row; using the frozen run family here keeps the lease fence consistent
    # for both paths.
    with context.lease(resource_family=context.resource_family, scope_kind="final"):
        if data.get("completion_auth"):
            from core.accounts.completion import active_registration_job

            if active_registration_job(int(context.account_id), email):
                raise service.account_task_store.OperationLeaseUnavailable(
                    "该账号仍有注册任务正在执行，等待注册结束后补全账号"
                )
        with service.operation_log_context(context, stage="preflight"):
            service._run_live_check(
                account_id=int(context.account_id),
                email=email,
                proxy=None,
                trigger=str(context.run.get("trigger") or "manual"),
                task_id=int(context.task_id),
                force_refresh=bool(data.get("force_refresh")),
                driver=data.get("driver") or None,
                refresh_driver=data.get("refresh_driver") or None,
                release_queue_slot=False,
                operation_context=context,
                config_snapshot=context.config_snapshot,
                proxy_source=str(
                    data.get("proxy_source")
                    or service._snapshot_value(
                        context.config_snapshot,
                        "refresh_at_proxy_mode" if data.get("force_refresh") else "live_check_proxy_mode",
                    )
                    or ""
                ).strip() or None,
                **({"completion_auth": True} if data.get("completion_auth") else {}),
            )
    return None


def _retry_token_refresh_operation(task: dict) -> dict:
    """重跑刷新 AT 时固定当前配置，历史 Run 仍保留原驱动和请求证据。"""
    from core.accounts.liveness import service
    from core.bulk_operations.execution import retry_managed

    managed_retry = retry_managed(task)
    if managed_retry is not None:
        return managed_retry
    from core.storage.operations import store as operation

    if service.account_task_store.operation_is_deactivated(task):
        return {"accepted": False, "busy": False, "deactivated": True, "error": "账号已废号，不能重跑"}
    if str(task.get("status") or "").strip().lower() in {
        "queued", "running", "cancelling", "settling", "stopping", "waiting",
    }:
        return {"accepted": False, "busy": True, "error": "任务仍在执行"}
    task_id = int(task.get("id") or 0)
    if not task_id:
        return {"accepted": False, "busy": False, "error": "任务缺少 id"}
    snapshot = service.account_task_store.normalize_config_snapshot(
        service.get_config_snapshot(), allowlist=service.LIVE_CONFIG_ALLOWLIST,
    )
    from core.accounts.liveness.settings import migrate_refresh_snapshot

    snapshot = migrate_refresh_snapshot(snapshot)
    refresh_driver = service._resolve_refresh_driver(config_snapshot=snapshot)
    unavailable = service.deployment_unavailable(force_refresh=True, driver=refresh_driver, config_snapshot=snapshot)
    if unavailable:
        return unavailable
    try:
        run = operation.retry_runtime_task(
            task_id, trigger="manual_retry",
            data={
                "retry_action": "manual_retry", "force_refresh": True,
                "refresh_driver": service._refresh_driver_request(refresh_driver),
                "config_snapshot": snapshot,
                "proxy_source": snapshot.get("refresh_at_proxy_mode") or "",
            },
        )
    except (LookupError, ValueError) as exc:
        return {
            "accepted": False, "busy": False, "error": str(exc),
            "deactivated": "账号已废号" in str(exc),
        }
    service.account_task_store.notify_dispatch()
    return {
        "accepted": True, "busy": False, "reused": False,
        "task_id": task_id, "run_id": int(run["id"]),
        "account_id": int(task.get("account_id") or 0) or None,
        "email": str(task.get("email_snapshot") or ""),
        "status": "queued", "source_system": "native_operations",
    }


def _retry_live_check_operation(task: dict) -> dict:
    """原生查活重试沿用历史快照，入队前验证其浏览器需求。"""
    from core.accounts.liveness import service

    data = task.get("data") if isinstance(task.get("data"), dict) else {}
    snapshot = data.get("config_snapshot") if isinstance(data.get("config_snapshot"), dict) else None
    unavailable = service.deployment_unavailable(
        force_refresh=False,
        driver=data.get("driver") or service._snapshot_value(snapshot, "live_check_driver"),
        config_snapshot=snapshot,
    )
    if unavailable:
        return unavailable
    return service.account_task_store.default_operation_retry(task)


def register_actions() -> None:
    """Register deployment-aware retries and durable stops without execution."""
    from core.accounts.liveness import service

    for task_type, retry in (
        ("live_check", service._retry_live_check_operation),
        ("token_refresh", service._retry_token_refresh_operation),
    ):
        service.account_task_store.register_operation_actions(
            task_type, retry_handler=retry,
            cancel_handler=service.account_task_store.default_operation_cancel,
            terminate_handler=service.account_task_store.default_operation_terminate,
        )


def register_operation_handlers() -> bool:
    """Register maintenance handlers; runtime owns starting the one dispatcher."""
    from core.accounts.liveness import service

    register = getattr(service.account_task_store, "register_operation_handler", None)
    if not callable(register):
        return False
    register(
        "live_check",
        service._handle_live_operation,
        source_systems=("native_operations",),
        config_allowlist=service.LIVE_CONFIG_ALLOWLIST,
        retry_handler=service._retry_live_check_operation,
    )
    register(
        "token_refresh",
        service._handle_live_operation,
        source_systems=("native_operations",),
        config_allowlist=service.LIVE_CONFIG_ALLOWLIST,
        retry_handler=service._retry_token_refresh_operation,
    )
    service.register_actions()
    return True


def start_dispatcher() -> bool:
    from core.accounts.liveness import service

    if not service.register_operation_handlers():
        return False
    starter = getattr(service.account_task_store, "start_dispatcher", None)
    return bool(starter()) if callable(starter) else False


def register_maintenance_operation_handlers() -> bool:
    """Runtime entrypoint for all maintenance handler registrations.

    B's runtime hook can call this one function during startup; each service
    remains the owner of its own handler implementation and no second
    dispatcher is created here.
    """
    from core.accounts.email_change import service as email_change_service
    from core.accounts.liveness import service
    from core.accounts.plans import service as plan_check_service

    registered = (
        service.register_operation_handlers(),
        plan_check_service.register_operation_handlers(),
        email_change_service.register_operation_handlers(),
    )
    return all(registered)


def start_maintenance_dispatcher() -> bool:
    from core.accounts.liveness import service

    if not service.register_maintenance_operation_handlers():
        return False
    starter = getattr(service.account_task_store, "start_dispatcher", None)
    return bool(starter()) if callable(starter) else False
