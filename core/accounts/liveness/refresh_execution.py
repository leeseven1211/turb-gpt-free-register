"""按已冻结的驱动和线路策略发起账号 AT 刷新。"""
from __future__ import annotations

from types import ModuleType


def execute_primary_refresh(
    entry: ModuleType, *, selected_refresh_driver, routes, proxy, email, trigger,
    reporter, operation_context, auth_context_recorder, refresh_authenticated_hook,
    invoke_refresh, protocol_identity, account_id, reuse_session, force_refresh,
    completion_auth, publish_result,
):
    """沿用每个驱动的请求参数和回调，统一经当前 Run 的刷新入口执行。"""
    if selected_refresh_driver == "browser_roxy":
        refresh_access_token = entry._refresh_execution_runner(selected_refresh_driver)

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

        result = invoke_refresh(
            run_browser_refresh,
            driver_name="browser_roxy",
        )
        publish_result(result)
        if isinstance(result, dict):
            result.setdefault("live_check_driver", "browser_roxy")
            result.setdefault("auth_method", "roxy_browser")
    elif proxy is None:
        # WebUI 默认调用由账号代理配置选路，重试时允许真正轮换线路。
        entry._append_log(email, f"[查活] 开始后台执行 trigger={trigger}，网络预检失败时将轮换代理")
        if selected_refresh_driver in {"protocol_v2", "protocol_v3", "rust"}:
            refresh_access_token = entry._refresh_execution_runner(selected_refresh_driver)

            entry._checkpoint(operation_context, "刷新 AT 前检查取消状态")
            result = invoke_refresh(
                lambda on_remote_request_started: refresh_access_token(
                    email,
                    proxy=None,
                    proxy_supplier=routes.acquire_retry,
                    identity=protocol_identity,
                    context_recorder=auth_context_recorder,
                    on_remote_request_started=on_remote_request_started,
                    **({"account_id": account_id} if selected_refresh_driver in {"protocol_v3", "rust"} else {}),
                    **({"country": routes.refresh_country} if selected_refresh_driver == "rust" else {}),
                    **({"reuse_session": reuse_session}
                       if reuse_session is not None and selected_refresh_driver in {"protocol_v3", "rust"} else {}),
                    **({"callback_recovery": True, "callback_checkpoint": lambda: entry._checkpoint(operation_context, "AT 回调恢复前检查任务状态")}
                       if selected_refresh_driver == "protocol_v2" and force_refresh and not completion_auth else {}),
                    **({"on_authenticated": refresh_authenticated_hook} if callable(refresh_authenticated_hook) else {}),
                ),
                driver_name=selected_refresh_driver,
            )
        else:
            entry._checkpoint(operation_context, "邮箱登录刷新 AT 前检查取消状态")
            result = invoke_refresh(
                lambda on_remote_request_started: entry.check_account_liveness(
                    email,
                    proxy=None,
                    clear_log=False,
                    proxy_supplier=routes.acquire_retry,
                    **({"on_remote_request_started": on_remote_request_started} if on_remote_request_started else {}),
                    **({"on_authenticated": refresh_authenticated_hook} if callable(refresh_authenticated_hook) else {}),
                ),
                driver_name=selected_refresh_driver or "legacy_email_otp",
            )
    else:
        # 有效显式线路继续复用调用方租约；空字符串按未提供线路走统一代理池。
        entry._append_log(
            email,
            "[查活] 开始后台执行 "
            f"trigger={trigger} network_route={routes.view.get('network_route')} "
            f"proxy_mode={routes.view.get('proxy_mode')} proxy_used={routes.view.get('proxy_used') or '-'} "
            f"fallback_reason={routes.view.get('proxy_fallback_reason') or '-'}",
        )
        if selected_refresh_driver in {"protocol_v2", "protocol_v3", "rust"}:
            refresh_access_token = entry._refresh_execution_runner(selected_refresh_driver)

            entry._checkpoint(operation_context, "刷新 AT 前检查取消状态")
            def run_explicit_refresh(on_remote_request_started):
                selected_proxy = routes.acquire_explicit()
                return refresh_access_token(
                    email, proxy=selected_proxy, identity=protocol_identity,
                    context_recorder=auth_context_recorder,
                    on_remote_request_started=on_remote_request_started,
                    **({"account_id": account_id} if selected_refresh_driver in {"protocol_v3", "rust"} else {}),
                    **({"country": routes.refresh_country} if selected_refresh_driver == "rust" else {}),
                    **({"reuse_session": reuse_session}
                       if reuse_session is not None and selected_refresh_driver in {"protocol_v3", "rust"} else {}),
                    **({"callback_recovery": True, "callback_checkpoint": lambda: entry._checkpoint(operation_context, "AT 回调恢复前检查任务状态")}
                       if selected_refresh_driver == "protocol_v2" and force_refresh and not completion_auth else {}),
                    **({"on_authenticated": refresh_authenticated_hook} if callable(refresh_authenticated_hook) else {}),
                )

            result = invoke_refresh(
                run_explicit_refresh,
                driver_name=selected_refresh_driver,
            )
        else:
            entry._checkpoint(operation_context, "邮箱登录刷新 AT 前检查取消状态")
            def run_explicit_email_refresh(on_remote_request_started):
                selected_proxy = routes.acquire_explicit()
                return entry.check_account_liveness(
                    email, proxy=selected_proxy, clear_log=False,
                    **({"on_remote_request_started": on_remote_request_started} if on_remote_request_started else {}),
                    **({"on_authenticated": refresh_authenticated_hook} if callable(refresh_authenticated_hook) else {}),
                )

            result = invoke_refresh(
                run_explicit_email_refresh,
                driver_name=selected_refresh_driver or "legacy_email_otp",
            )
    return result


def bind_refresh_runner(entry: ModuleType, driver: str):
    """只绑定已经解析的刷新选择；旧 v1 继续接受领域公开 probe 的替换。"""
    if driver == "legacy":
        return entry.check_account_liveness
    from contracts.kernel_catalog import operation_binding
    from core.kernels import registry

    if driver == "browser_roxy":
        binding = operation_binding("refresh_at", "browser_roxy")
    elif driver == "rust":
        binding = operation_binding("refresh_at", "rust")
    else:
        binding = operation_binding(
            "refresh_at", "protocol", protocol_version=entry._REFRESH_AT_VERSIONS_BY_INTERNAL_DRIVER[driver],
        )
    return registry.resolve_operation_runner(binding)
