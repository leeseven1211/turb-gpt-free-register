"""账号查活和刷新 AT 的单号任务受理。"""
from __future__ import annotations

from core.storage.operations.account_stage_work import account_stage_work

from types import ModuleType


def _captured_proxy_source(entry: ModuleType, purpose: str) -> str | None:
    """Resolve a route mode once; never put the selected URL in task data."""
    try:
        from core.proxy.account_routes import account_action_proxy_mode

        return str(account_action_proxy_mode(purpose) or "").strip() or None
    except Exception:
        entry.logger.exception("[查活] 读取账号动作线路配置失败: purpose=%s", purpose)
        return None


def _cancel_unclaimed_native_run(entry: ModuleType, run_id: int | None, reason: str) -> None:
    if not run_id:
        return
    try:
        from core.storage.operations import runtime as operation_runtime_store

        operation_runtime_store.request_run_cancel(int(run_id), reason=reason)
    except Exception:
        entry.logger.exception("[查活] 取消孤立 durable run 失败: run_id=%s", run_id)


def _submit_native_live(
    entry: ModuleType,
    *, account_id: int, email: str, trigger: str, task_type: str,
    force_refresh: bool, driver: str | None, refresh_driver: str | None,
    explicit_proxy_requested: bool, batch_id: str | None, idempotency_key: str | None,
    resource_family: str = "openai_interactive",
    allow_missing_token: bool = False,
    config_snapshot: dict | None = None,
    account_request_key: str | None = None,
) -> dict:
    entry.register_operation_handlers()
    key = str(idempotency_key or "").strip() or None
    source_id = (
        f"maintenance:{task_type}:{account_id}:{key}"
        if key else f"maintenance:{task_type}:{account_id}:{entry.uuid.uuid4().hex}"
    )
    return entry.account_task_store.submit_durable_operation(
        task_type=task_type,
        account_id=account_id,
        email=email,
        trigger=trigger,
        source_system="native_operations",
        source_id=source_id,
        idempotency_key=key,
        **({
            "account_request_key": account_request_key,
            "claim_before_create": lambda conn: account_stage_work(conn).claim_live_check(
                acc_id=account_id, trigger=trigger,
            ),
        } if account_request_key else {}),
        batch_id=entry._numeric_batch_id(batch_id),
        resource_family=str(resource_family or "openai_interactive"),
        data=entry.submission.operation_data(
            force_refresh=force_refresh, driver=driver, refresh_driver=refresh_driver,
            proxy_source=entry._captured_proxy_source("token-refresh" if force_refresh else "live-check"),
            explicit_proxy_requested=explicit_proxy_requested, allow_missing_token=allow_missing_token,
        ),
        **({"config_snapshot": config_snapshot, "config_allowlist": (*entry.LIVE_CONFIG_ALLOWLIST, "config_snapshot_revision")}
           if config_snapshot is not None else {
               "config_snapshot_provider": entry.get_config_snapshot, "config_allowlist": entry.LIVE_CONFIG_ALLOWLIST,
           }),
        dispatch=True,
    )


def enqueue_account_live_check(
    entry: ModuleType,
    *,
    account_id: int,
    email: str,
    trigger: str = "manual",
    proxy: str | None = None,
    batch_id: str | None = None,
    force_refresh: bool = False,
    driver: str | None = None,
    idempotency_key: str | None = None,
    resource_family: str = "openai_interactive",
    allow_missing_token: bool = False,
    config_snapshot: dict | None = None,
    account_request_key: str | None = None,
) -> dict:
    account_id = int(account_id)
    email = str(email or "").strip()
    trigger = str(trigger or "manual")
    if not email:
        return {"accepted": False, "busy": False, "error": "email 为空"}
    snapshot = (dict(config_snapshot) if config_snapshot is not None else
                entry.account_task_store.normalize_config_snapshot(entry.get_config_snapshot(), allowlist=entry.LIVE_CONFIG_ALLOWLIST))
    if force_refresh:
        from core.accounts.liveness.settings import migrate_refresh_snapshot

        snapshot = migrate_refresh_snapshot(snapshot)
    effective_live_check_driver = None
    effective_refresh_driver = None
    if not force_refresh:
        try:
            effective_live_check_driver = entry.resolve_driver(driver or snapshot.get("live_check_driver") if config_snapshot is not None else driver)
        except entry.LiveCheckDriverError as exc:
            return {"accepted": False, "busy": False, "error": str(exc)}
    else:
        try:
            effective_refresh_driver = entry._resolve_refresh_driver(driver, config_snapshot=snapshot)
        except ValueError as exc:
            return {"accepted": False, "busy": False, "error_code": "refresh_driver_invalid", "error": str(exc)}
    unavailable = entry.deployment_unavailable(
        force_refresh=force_refresh, driver=effective_refresh_driver if force_refresh else effective_live_check_driver,
        config_snapshot=snapshot,
    )
    if unavailable:
        return unavailable
    account = entry.db.get_account(account_id)
    if not account:
        return {"accepted": False, "busy": False, "error": "账号不存在"}
    if entry.db.account_is_deactivated(account):
        return {
            "accepted": False, "busy": False, "deactivated": True,
            "error": "账号已标记为封号，停止查活/刷新 AT",
        }
    if force_refresh and allow_missing_token:
        from core.accounts.completion import active_registration_job

        if active_registration_job(account_id, email):
            return {
                "accepted": False, "busy": True, "error_code": "registration_in_progress",
                "error": "该账号仍有注册任务正在执行，请等待结束后补全账号",
            }
    if force_refresh and not allow_missing_token and not entry.submission.has_access_token(account):
        return {"accepted": False, "busy": False, **entry._missing_access_token_error(account)}

    if force_refresh:
        effective_refresh_driver = entry.submission.driver_for_account(account, effective_refresh_driver)

    task_type = "token_refresh" if force_refresh else "live_check"
    claimed = False
    key = str(idempotency_key or "").strip() or None
    if not key and not account_request_key:
        if not entry.db.claim_account_live_check(acc_id=account_id, trigger=trigger):
            return {"accepted": False, "busy": True, "error": "该账号正在查活"}
        claimed = True
    try:
        submitted = entry._submit_native_live(
            account_id=account_id, email=email, trigger=trigger, task_type=task_type,
            force_refresh=force_refresh, driver=effective_live_check_driver,
            refresh_driver=entry._refresh_driver_request(effective_refresh_driver),
            explicit_proxy_requested=proxy is not None,
            batch_id=batch_id, idempotency_key=key,
            resource_family=resource_family,
            config_snapshot=snapshot,
            **({"account_request_key": account_request_key} if account_request_key else {}),
            **({"allow_missing_token": True} if force_refresh and allow_missing_token else {}),
        )
    except Exception as exc:
        error = f"查活任务持久化失败: {type(exc).__name__}: {str(exc)[:300]}"
        if claimed:
            entry.db.update_account_liveness(account_id, {"ok": False, "status": "failed", "error": error})
        return {"accepted": False, "busy": False, "error": error}
    if not submitted.get("accepted"):
        if claimed and not submitted.get("busy"):
            entry.db.update_account_liveness(account_id, {"ok": False, "status": "failed", "error": submitted.get("error")})
        return entry._native_response(submitted, task_type=task_type, account_id=account_id, email=email, trigger=trigger)
    if key and not account_request_key and not submitted.get("reused"):
        if not entry.db.claim_account_live_check(acc_id=account_id, trigger=trigger):
            entry._cancel_unclaimed_native_run(submitted.get("run_id"), "账号查活业务状态已被其他请求占用")
            return {
                "accepted": False, "busy": True, "account_id": account_id,
                "email": email, "task_id": submitted.get("task_id"),
                "run_id": submitted.get("run_id"), "error": "该账号正在查活",
            }
    if not account_request_key or not submitted.get("reused"):
        entry._append_log(
            email,
            f"[{'刷新AT' if force_refresh else '查活'}] 已持久化 account_id={account_id} trigger={trigger}",
            clear=True,
        )
    response = entry._native_response(
        submitted, task_type=task_type, account_id=account_id, email=email, trigger=trigger,
    )
    if effective_live_check_driver:
        response["live_check_driver"] = effective_live_check_driver
    if force_refresh:
        response["token_refresh_driver"] = effective_refresh_driver
    return response
