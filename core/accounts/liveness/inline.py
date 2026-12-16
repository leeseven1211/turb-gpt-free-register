"""同步查活入口、队列配置和持久化状态查询。"""
from __future__ import annotations


def run_account_live_check_inline(
    *,
    account_id: int,
    email: str,
    trigger: str,
    force_refresh: bool = False,
    proxy: str | None = None,
    driver: str | None = None,
    operation_context=None,
    config_snapshot: dict | None = None,
    on_authenticated=None,
    result_writer=None,
    allow_missing_token: bool = False,
    parent_step_id: str | None = None,
    reuse_session: bool | None = None,
) -> dict:
    """在调用方线程同步查活，已有持久 Run 时沿用它持有的账号租约。"""
    # 原有调用入口可替换 worker 与配置；内联路径共用 service 维护的许可。
    from core.accounts.liveness import service

    account_id = int(account_id)
    email = str(email or "").strip()
    if not email:
        return {"accepted": False, "busy": False, "error": "email 为空"}

    if force_refresh:
        from core.accounts.liveness.settings import migrate_refresh_snapshot, retired_refresh_snapshot

        if operation_context is not None:
            run = getattr(operation_context, "run", None)
            data = run.get("data", {}) if isinstance(run, dict) else {}
            raw_snapshot = data.get("config_snapshot") if isinstance(data, dict) else None
            frozen_driver = data.get("refresh_driver") if isinstance(data, dict) else None
            if (retired_refresh_snapshot(raw_snapshot, frozen_driver)
                    or retired_refresh_snapshot(config_snapshot, driver)):
                return {
                    "accepted": False, "busy": False, "retired_snapshot": True,
                    "error_code": "refresh_protocol_snapshot_retired",
                    "error": "旧任务所选的刷新协议已退役，请创建新的刷新任务",
                }
        if config_snapshot is not None:
            config_snapshot = migrate_refresh_snapshot(config_snapshot)
    effective_live_check_driver = None
    effective_refresh_driver = None
    if not force_refresh:
        try:
            effective_live_check_driver = service.resolve_driver(
                driver or service._snapshot_value(config_snapshot, "live_check_driver")
            )
        except service.LiveCheckDriverError as exc:
            return {"accepted": False, "busy": False, "error": str(exc)}
    else:
        try:
            effective_refresh_driver = service._resolve_refresh_driver(driver, config_snapshot=config_snapshot)
        except ValueError as exc:
            return {"accepted": False, "busy": False, "error_code": "refresh_driver_invalid", "error": str(exc)}

    unavailable = service.deployment_unavailable(
        force_refresh=force_refresh,
        driver=effective_refresh_driver if force_refresh else effective_live_check_driver,
        config_snapshot=config_snapshot,
    )
    if unavailable:
        return unavailable

    account = service.db.get_account(account_id)
    if not account:
        return {"accepted": False, "busy": False, "error": "账号不存在"}
    if service.db.account_is_deactivated(account):
        return {
            "accepted": False, "busy": False, "deactivated": True,
            "error": "账号已标记为封号，停止查活/刷新 AT",
        }
    if force_refresh and not allow_missing_token and not str(account.get("access_token") or "").strip():
        return {"accepted": False, "busy": False, **service._missing_access_token_error(account)}

    native_inline = operation_context is not None
    if not native_inline and not service._QUEUE_SLOTS.acquire(blocking=False):
        return {"accepted": False, "busy": False, "queue_full": True, "error": "查活队列已满，请稍后重试"}
    if not service.db.claim_account_live_check(acc_id=account_id, trigger=trigger):
        if not native_inline:
            service._QUEUE_SLOTS.release()
        return {"accepted": False, "busy": True, "error": "该账号正在查活"}

    task_type = "token_refresh" if force_refresh else "live_check"
    diagnostic = {}
    task_id = int(operation_context.task_id) if native_inline else None
    try:
        if not native_inline:
            task_id = service.account_task_store.create_task(
                task_type=task_type,
                account_id=account_id,
                email=email,
                trigger=str(trigger or "manual"),
            )
        result = service._run_live_check(
            account_id=account_id,
            email=email,
            proxy=proxy,
            trigger=str(trigger or "manual"),
            task_id=task_id,
            force_refresh=bool(force_refresh),
            driver=effective_live_check_driver,
            refresh_driver=service._refresh_driver_request(effective_refresh_driver),
            release_queue_slot=False,
            operation_context=operation_context,
            finish_operation=not native_inline,
            config_snapshot=config_snapshot,
            parent_step_id=parent_step_id,
            diagnostic_result=diagnostic,
            **({"on_authenticated": on_authenticated} if callable(on_authenticated) else {}),
            **({"result_writer": result_writer} if callable(result_writer) else {}),
            **({"reuse_session": reuse_session}
               if reuse_session is not None and effective_refresh_driver in {"protocol", "rust"} else {}),
        )
    except service.account_task_store.OperationLeaseLost:
        # 交给网关收口父 Run，避免把租约丢失降为普通的认证失败。
        raise
    except (
        service.account_task_store.OperationSettlementPending,
        service.account_task_store.OperationSettlementConflict,
        service.account_task_store.OperationSettlementFenced,
    ):
        raise
    except Exception as exc:
        result = {
            "ok": False, "status": "failed",
            "error": f"查活内联执行异常: {type(exc).__name__}: {str(exc)[:300]}",
        }
        try:
            result_writer(result) if callable(result_writer) else service.db.update_account_liveness(account_id, result)
        except (
            service.account_task_store.OperationSettlementPending,
            service.account_task_store.OperationSettlementConflict,
            service.account_task_store.OperationSettlementFenced,
        ):
            raise
        except Exception:
            service.logger.exception("[查活] 内联异常状态写回失败: account_id=%s", account_id)
        diagnostic = service.accounts_health.liveness_observation(
            result, status="failed", refresh=force_refresh, exception=exc,
        )
        if not native_inline and task_id:
            service.account_task_store.finish_task(
                task_id, status="failed", message="查活内联执行异常", error=result["error"], diagnostic=diagnostic,
            )
    finally:
        if not native_inline:
            service._QUEUE_SLOTS.release()
    return {
        "accepted": True,
        "busy": False,
        "account_id": account_id,
        "task_id": task_id,
        "task_type": task_type,
        "result": result,
        **({"diagnostic": diagnostic} if diagnostic else {}),
    }


def queue_settings() -> dict:
    from core.accounts.liveness import service

    return {"workers": service.configured_workers(), "queue_limit": service._QUEUE_LIMIT}


def is_checking(email: str) -> bool:
    from core.accounts.liveness import service

    acc = service.db.get_account_by_email(email)
    if not acc:
        return False
    return str(acc.get("live_check_status") or "") in {"queued", "running"}
