"""按已冻结的驱动和线路策略发起账号 AT 刷新。"""
from __future__ import annotations

from types import ModuleType


def _protocol_arguments(
    entry, *, driver, account_id, routes, protocol_identity, auth_context_recorder,
    reuse_session, force_refresh, completion_auth, operation_context, refresh_authenticated_hook,
):
    arguments = {
        "account_id": account_id,
        "identity": protocol_identity,
        "context_recorder": auth_context_recorder,
    }
    if reuse_session is not None:
        arguments["reuse_session"] = reuse_session
    if driver == "rust":
        arguments["country"] = routes.refresh_country
    elif force_refresh and not completion_auth:
        arguments.update(
            callback_recovery=True,
            callback_checkpoint=lambda: entry._checkpoint(operation_context, "AT 回调恢复前检查任务状态"),
        )
    if callable(refresh_authenticated_hook):
        arguments["on_authenticated"] = refresh_authenticated_hook
    return arguments


def execute_primary_refresh(
    entry: ModuleType, *, selected_refresh_driver, routes, proxy, email, trigger,
    reporter, operation_context, auth_context_recorder, refresh_authenticated_hook,
    invoke_refresh, protocol_identity, account_id, reuse_session, force_refresh,
    completion_auth, publish_result,
):
    """沿用各驱动线路和回调；Python 认证只调用统一协议入口。"""
    if selected_refresh_driver not in {"protocol", "rust", "browser_roxy"}:
        raise ValueError("刷新 AT 驱动尚未规范化或已退役")
    refresh_access_token = entry._refresh_execution_runner(selected_refresh_driver)
    if selected_refresh_driver == "browser_roxy":
        entry._append_log(email, "[查活][Roxy] 开始浏览器登录刷新 AT")
        entry._checkpoint(operation_context, "Roxy 登录刷新 AT 前检查取消状态")

        def run_browser_refresh(on_remote_request_started):
            selected_proxy = routes.acquire_retry(1) if not str(proxy or "").strip() else routes.acquire_explicit()
            reporter.stage("browser", "running", "正在启动 Roxy 浏览器", detail={"child_step_id": "browser"})
            return refresh_access_token(
                email, proxy=selected_proxy,
                **({"context_recorder": auth_context_recorder} if auth_context_recorder is not None else {}),
                on_remote_request_started=on_remote_request_started,
                **({"on_authenticated": refresh_authenticated_hook} if callable(refresh_authenticated_hook) else {}),
            )

        result = invoke_refresh(run_browser_refresh, driver_name="browser_roxy")
        publish_result(result)
        if isinstance(result, dict):
            result.setdefault("live_check_driver", "browser_roxy")
            result.setdefault("auth_method", "roxy_browser")
        return result

    arguments = _protocol_arguments(
        entry, driver=selected_refresh_driver, account_id=account_id, routes=routes,
        protocol_identity=protocol_identity, auth_context_recorder=auth_context_recorder,
        reuse_session=reuse_session, force_refresh=force_refresh, completion_auth=completion_auth,
        operation_context=operation_context, refresh_authenticated_hook=refresh_authenticated_hook,
    )
    if proxy is None:
        # WebUI 默认调用由账号代理配置选路，重试时允许真正轮换线路。
        entry._append_log(email, f"[查活] 开始后台执行 trigger={trigger}，网络预检失败时将轮换代理")
        entry._checkpoint(operation_context, "刷新 AT 前检查取消状态")
        return invoke_refresh(
            lambda on_remote_request_started: refresh_access_token(
                email, proxy=None, proxy_supplier=routes.acquire_retry,
                on_remote_request_started=on_remote_request_started, **arguments,
            ),
            driver_name=selected_refresh_driver,
        )

    # 有效显式线路继续复用调用方租约；空字符串按未提供线路走统一代理池。
    entry._append_log(
        email,
        "[查活] 开始后台执行 "
        f"trigger={trigger} network_route={routes.view.get('network_route')} "
        f"proxy_mode={routes.view.get('proxy_mode')} proxy_used={routes.view.get('proxy_used') or '-'} "
        f"fallback_reason={routes.view.get('proxy_fallback_reason') or '-'}",
    )
    entry._checkpoint(operation_context, "刷新 AT 前检查取消状态")

    def run_explicit_refresh(on_remote_request_started):
        return refresh_access_token(
            email, proxy=routes.acquire_explicit(),
            on_remote_request_started=on_remote_request_started, **arguments,
        )

    return invoke_refresh(run_explicit_refresh, driver_name=selected_refresh_driver)


def bind_refresh_runner(entry: ModuleType, driver: str):
    """只绑定规范驱动；历史版本不能进入新的运行分发。"""
    if driver not in {"protocol", "rust", "browser_roxy"}:
        raise ValueError("刷新 AT 驱动尚未规范化或已退役")
    from contracts.kernel_catalog import operation_binding
    from core.kernels import registry

    return registry.resolve_operation_runner(operation_binding("refresh_at", driver))
