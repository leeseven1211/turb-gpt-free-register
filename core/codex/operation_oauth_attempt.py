"""Codex 授权预检、代理线路登记与实际驱动执行。"""
from __future__ import annotations

from core.codex.operation_execution_state import OAuthExecution
from core.codex.route_cleanup import _RouteCleanup
from core.operations import run_log as task_run_log, task_gateway
from core.operations.diagnostics.adapters import codex as diagnostics
from core.operations.proxy_resources import capture_proxy_pool_child
from core.operations.runtime import OperationCancelled
from core.storage import accounts as db
from core.storage.operations import runtime as operation_task_store


def perform_oauth(state: OAuthExecution, raw_data: dict, *, load_snapshot, deployment_unavailable, feature_ready) -> None:
    state.snapshot, state.driver, state.diagnostic_mode, protocol_driver = _preflight(
        state, raw_data, state.email, state.account_id,
        load_snapshot=load_snapshot, deployment_unavailable=deployment_unavailable, feature_ready=feature_ready,
    )
    route = _register_route(state, state.email, state.account_id, protocol_driver)
    _call_driver(state, route, state.email, protocol_driver)


def _preflight(state, raw_data, email, account_id, *, load_snapshot, deployment_unavailable, feature_ready):
    report = state.report
    token = state.token
    report(stage="preflight", message="开始执行统一配置预检", state="running")
    snapshot = dict(raw_data.get("config_snapshot") or {}) if isinstance(raw_data.get("config_snapshot"), dict) else load_snapshot()
    unavailable = deployment_unavailable(snapshot)
    if unavailable:
        error = RuntimeError(f"{unavailable['error_code']}：{unavailable['error']}")
        error.diagnostic_code = unavailable["error_code"]
        raise error
    enabled, reason = feature_ready(snapshot)
    if not enabled:
        report(stage="preflight", message=f"配置预检失败：{reason}", state="failed", level="ERROR")
        state.preflight_open = False
        error = RuntimeError(f"配置预检失败：{reason}")
        error.diagnostic_code = "codex_oauth_unavailable"
        raise error
    if not isinstance(raw_data.get("config_snapshot"), dict):
        # 存量任务没有冻结此开关，不能因升级后的全局设置新增远端写入。
        snapshot["auto_upload_sub2api"] = False
    from core.codex.reauthorization_target import resolve_reauthorization_target

    state.workspace_target = resolve_reauthorization_target(
        raw_data, db.get_account(account_id) or {"id": account_id}, email,
    )
    report(
        stage="preflight", message="配置与授权工作区预检通过", state="success",
        detail={"config_snapshot": snapshot, "workspace_target": state.workspace_target},
    )
    state.preflight_open = False
    token.checkpoint()

    driver = str(snapshot.get("oauth_driver") or "protocol")
    diagnostic_mode = snapshot.get("diagnostic_after_mfa") is True
    if diagnostic_mode and driver != "protocol":
        error = RuntimeError("MFA 诊断仅支持 protocol 驱动")
        error.diagnostic_code = "codex_oauth_diagnostic_driver_invalid"
        raise error
    protocol_driver = driver in {"protocol", "protocol_v2", "protocol_current", "protocol_direct"}
    return snapshot, driver, diagnostic_mode, protocol_driver



def _register_route(state, email, account_id, protocol_driver):
    report = state.report
    run_id, execution_id = state.run_id, state.execution_id
    settlement_context = state.settlement_context
    from core.proxy.account_routes import acquire_account_proxy

    state.network_open = True
    report(stage="network", message="正在申请账号 OAuth 网络线路", state="running")
    route = acquire_account_proxy(account_id=account_id, email=email, purpose="codex-oauth")
    state.route_cleanup = _RouteCleanup(
        route, run_id, None, domain=settlement_context.settlement_domain,
    )
    settlement_context.register_cleanup(state.route_cleanup, key=f"codex-route:{run_id}", blocking=True)
    state.route_cleanup.proxy_pool_child = capture_proxy_pool_child(
        route, settlement_context,
        actor_scope="owner_process" if protocol_driver else "external",
    )
    public = route.public_dict()
    resource_detail = {
        "execution_id": execution_id,
        "proxy_mode": route.mode,
        "proxy_region": route.region,
        "network_route": public.get("network_route"),
    }
    if state.route_cleanup.proxy_pool_child is not None:
        resource_detail["proxy_pool_child"] = dict(state.route_cleanup.proxy_pool_child)
    resource = operation_task_store.register_resource(
        run_id,
        resource_type="proxy_lease",
        provider=str(route.provider or ""),
        external_id=f"codex-route:{execution_id}",
        detail=resource_detail,
    )
    route_resource_id = int(resource["id"])
    state.route_cleanup.resource_id = route_resource_id
    resource_payload = {
        "resource_id": route_resource_id, "resource_uuid": str(resource["resource_uuid"]),
        "run_id": run_id, "execution_id": execution_id,
    }
    if state.route_cleanup.proxy_pool_child is not None:
        resource_payload["external_id"] = f"codex-route:{execution_id}"
        resource_payload["proxy_pool_child"] = dict(state.route_cleanup.proxy_pool_child)
    settlement_context.add_settlement_obligation(
        "resource_release", resource_identity=f"operation-resource:{resource['resource_uuid']}",
        payload=resource_payload,
        blocks_permit=True,
    )
    report(
        stage="network", message="账号 OAuth 网络线路已就绪", state="success",
        detail={
            "proxy_mode": route.mode,
            "proxy_provider": route.provider,
            "proxy_region": route.region,
            "network_route": public.get("network_route"),
        },
    )
    state.network_open = False
    return route



def _call_driver(state, route, email, protocol_driver):
    report = state.report
    run_id, execution_id = state.run_id, state.execution_id
    driver, diagnostic_mode = state.driver, state.diagnostic_mode
    snapshot, lease_token = state.snapshot, state.lease_token
    oauth_observer = state.oauth_observer
    task_trigger = state.task_trigger
    if protocol_driver:
        # 协议链路没有浏览器生命周期；明确 skipped，避免保留一个
        # 永远 running 的 browser scope。
        report(
            stage="browser", message="协议 OAuth 跳过浏览器启动", state="skipped",
            detail={"oauth_driver": driver, "reason": "protocol_flow"},
        )
    else:
        state.browser_open = True
        report(stage="browser", message=f"启动 {driver} OAuth 驱动", state="running", detail={"oauth_driver": driver})
    from core.codex.oauth import run_codex_oauth

    state.remote_intent_started = not diagnostic_mode
    operation_task_store.record_remote_intent(
        run_id,
        execution_id=execution_id,
        lease_token=lease_token,
        action="codex_mfa_session_diagnostic" if diagnostic_mode else "codex_oauth",
        intent_kind="read" if diagnostic_mode else "remote_write",
        request_id=f"codex-oauth:{run_id}",
        detail={"checkpoint": "oauth_request_dispatched", "driver": driver},
    )

    allow_password_reset = not diagnostic_mode and task_trigger == "manual_sub2api_repair"

    def _checkpoint_password_reset(value: str) -> None:
        if not db.update_account_login_password(email, value, source="password_reset"):
            raise RuntimeError("密码重置提交后写入账号检查点失败")
        report(
            stage="login_password",
            message="邮箱重置新密码提交后已写入本地检查点，等待页面确认",
            state="running",
            detail={"saved": True, "checkpoint": "password_reset_submitted"},
        )

    try:
        state.result = diagnostics.observe_oauth(
            oauth_observer, run_codex_oauth,
            email,
            proxy=route.proxy_url if route is not None else None,
            force=True,
            driver_override=driver,
            phone_enabled=snapshot.get("phone_enabled"),
            allow_password_reset=allow_password_reset,
            on_password_reset_submitted=(_checkpoint_password_reset if allow_password_reset else None),
            workspace_target=state.workspace_target,
            **({"diagnostic_after_mfa": True} if diagnostic_mode else {}),
        )
    except (OperationCancelled, task_gateway.OperationLeaseLost):
        raise
    except Exception as exc:
        failed_stage = task_run_log.current_context().get("stage") or "auth_url"
        oauth_observer.failure(exc, stage="browser" if state.browser_open else None)
        report(
            stage=failed_stage, message="OAuth 驱动执行失败", state="failed", level="ERROR",
            detail={"error": f"{type(exc).__name__}: {str(exc)[:180]}"},
        )
        state.browser_open = False
        raise
    if state.browser_open:
        report(
            stage="browser", message="OAuth 驱动执行完成", state="success",
            detail={"oauth_driver": driver, "protocol_flow": protocol_driver},
        )
        state.browser_open = False
