"""协调一次查活执行的认证、写回以及租约收尾。"""
from __future__ import annotations

from types import ModuleType

from core.accounts.liveness import network_recovery, refresh_receipts, writeback
from core.accounts.liveness.execution_auth_context import authenticated_hook, prepare_auth_context
from core.accounts.liveness.execution_failures import _finish_cancelled_execution, _finish_failed_execution
from core.accounts.liveness.execution_preflight import ExecutionPreflight
from core.accounts.liveness.execution_reporting import attach_execution_result, report_execution_finished
from core.accounts.liveness.execution_routes import ExecutionRoutes
from core.accounts.liveness.ordinary_probe import _probe_saved_access_token
from core.accounts.liveness.refresh_execution import execute_primary_refresh
from core.accounts.liveness.refresh_fallback import execute_browser_fallback


def run_live_check(
    entry: ModuleType,
    *,
    account_id: int,
    email: str,
    proxy: str | None,
    trigger: str,
    task_id: int | None = None,
    force_refresh: bool = False,
    driver: str | None = None,
    refresh_driver: str | None = None,
    release_queue_slot: bool = False,
    operation_context=None,
    finish_operation: bool = True,
    config_snapshot: dict | None = None,
    proxy_source: str | None = None,
    on_authenticated=None,
    result_writer=None,
    completion_auth: bool = False,
    parent_step_id: str | None = None,
    diagnostic_result: dict | None = None,
    reuse_session: bool | None = None,
) -> dict:
    credential_reference = None

    def save_result(account_id, result):
        from core.storage.accounts.credential_results import bind_result

        original_result = result
        if credential_reference is not None:
            result = bind_result(result, credential_reference, refresh=force_refresh)
        saved = writeback._save_live_result(
            entry, account_id, result, email=email, operation_context=operation_context,
            result_writer=result_writer,
        )
        # 凭据引用只属于内存包装；独立邮箱事实必须回到最终业务结果。
        marker = result.get("email_invalid_marking")
        if result is not original_result and isinstance(marker, dict):
            original_result["email_invalid_marking"] = {
                key: marker[key] for key in ("status", "cause_code", "exception_type") if key in marker
            }
        return saved

    refresh_authenticated_hook = authenticated_hook(
        entry, force_refresh=force_refresh, on_authenticated=on_authenticated, operation_context=operation_context,
    )

    result = None
    reporter = entry._reporter(
        task_id,
        operation_context,
        finish_operation=finish_operation,
        parent_step_id=parent_step_id,
    )
    refresh_boundary: dict | None = None
    last_unsubmitted_boundary = None

    def observe(value, status, *, stage=None, exception=None, writeback_ok=False, probe=None):
        observation = entry._live_observation(
            value, status, refresh=force_refresh, boundary=refresh_boundary or last_unsubmitted_boundary,
            stage=stage, exception=exception, writeback_ok=writeback_ok, probe=probe,
            observation_for=entry.accounts_health.liveness_observation, diagnostics_for=entry._safe_refresh_auth_diagnostics,
        )
        if diagnostic_result is not None:
            diagnostic_result.update(observation)
        return observation

    def publish_result(next_result: dict) -> None:
        # 后续写回或上报抛错时，资源收尾仍读取已经得到的结果。
        nonlocal result
        result = next_result

    preflight = ExecutionPreflight(entry, reporter, operation_context, config_snapshot)
    debug_cancelled = False
    recovery = network_recovery.RecoveryState()
    routes = ExecutionRoutes(
        entry, account_id=account_id, email=email, proxy=proxy, force_refresh=force_refresh,
        config_snapshot=config_snapshot, proxy_source=proxy_source, operation_context=operation_context,
        reporter=reporter, recovery=recovery,
    )
    try:
        entry._checkpoint(operation_context)
        with entry._LOCK:
            entry._RUNNING.add(int(account_id))
        if not entry.db.mark_account_live_check_running(account_id):
            entry._append_log(email, "[查活] 账号已删除或查活状态已被重置，取消执行")
            reporter.finish(
                status="cancelled",
                message="账号已删除或查活状态已被重置",
                diagnostic=observe({}, "cancelled", stage="preflight"),
            )
            return {"ok": False, "status": "failed", "error": "账号已删除或查活状态已被重置"}
        selected_live_check_driver, selected_refresh_driver = preflight.prepare(
            account_id=account_id, email=email, proxy=proxy, force_refresh=force_refresh,
            driver=driver, refresh_driver=refresh_driver, routes=routes,
        )
        auth = prepare_auth_context(
            entry, account_id=account_id, task_id=task_id, force_refresh=force_refresh,
            selected_refresh_driver=selected_refresh_driver, selected_live_check_driver=selected_live_check_driver,
            config_snapshot=config_snapshot, operation_context=operation_context, reporter=reporter, routes=routes,
        )
        selected_refresh_driver = auth.selected_refresh_driver
        credential_reference = auth.credential_reference

        def invoke_refresh_once(call, *, driver_name: str):
            def publish_boundary(boundary):
                nonlocal refresh_boundary
                refresh_boundary = boundary

            def close_unsubmitted_boundary():
                nonlocal refresh_boundary, last_unsubmitted_boundary
                last_unsubmitted_boundary = refresh_boundary
                refresh_boundary = None

            return refresh_receipts.invoke_refresh_once(
                entry, call, driver_name=driver_name,
                operation_context=operation_context, trigger=trigger, force_refresh=force_refresh, reporter=reporter,
                current_boundary=lambda: refresh_boundary, publish_boundary=publish_boundary,
                close_unsubmitted_boundary=close_unsubmitted_boundary,
            )

        def invoke_refresh(call, *, driver_name: str):
            return network_recovery.invoke_refresh(
                entry, recovery, call, driver_name=driver_name,
                operation_context=operation_context, force_refresh=force_refresh,
                config_snapshot=config_snapshot, proxy=proxy, reporter=reporter,
                invoke_refresh_once=invoke_refresh_once, current_boundary=lambda: refresh_boundary,
                release_failed_route=routes.release_failed, clear_route_view=routes.clear_view,
            )

        probe_diagnostic = None
        if not force_refresh:
            result, probe_diagnostic = _probe_saved_access_token(
                entry, saved_access_token=auth.saved_access_token, saved_claims=auth.saved_claims,
                proxy=proxy, email=email, selected_live_check_driver=selected_live_check_driver,
                operation_context=operation_context, auth_context_recorder=auth.auth_context_recorder,
                reporter=reporter, acquire_retry_route=routes.acquire_retry,
                acquire_explicit_route=routes.acquire_explicit, current_route=lambda: routes.view,
                publish_result=publish_result,
            )

        if result is None:
            reporter.note(
                stage="authenticate" if force_refresh else "access_token",
                message=(
                    "按账号可用凭据重新登录刷新 AT"
                    if force_refresh
                    else "查活未通过；如需获取新 AT，请单独点击“刷新AT”"
                ),
            )

        if not force_refresh and result is not None:
            result.setdefault("live_check_driver", selected_live_check_driver)

        if result is None:
            result = execute_primary_refresh(
                entry, selected_refresh_driver=selected_refresh_driver, routes=routes,
                proxy=proxy, email=email, trigger=trigger, reporter=reporter,
                operation_context=operation_context, auth_context_recorder=auth.auth_context_recorder,
                refresh_authenticated_hook=refresh_authenticated_hook, invoke_refresh=invoke_refresh,
                protocol_identity=auth.protocol_identity, account_id=account_id, reuse_session=reuse_session,
                force_refresh=force_refresh, completion_auth=completion_auth, publish_result=publish_result,
            )
        if refresh_boundary is not None:
            entry._checkpoint(operation_context, "刷新 AT 请求完成后检查取消状态")
        result = execute_browser_fallback(
            entry, result, force_refresh=force_refresh, selected_refresh_driver=selected_refresh_driver,
            refresh_boundary=refresh_boundary, saved_access_token=auth.saved_access_token, completion_auth=completion_auth,
            config_snapshot=config_snapshot, activate_debug=preflight.activate_fallback_debug, reporter=reporter, email=email,
            routes=routes, auth_context_recorder=auth.auth_context_recorder,
            refresh_authenticated_hook=refresh_authenticated_hook, invoke_refresh=invoke_refresh,
        )
        if refresh_boundary is not None:
            entry._checkpoint(operation_context, "刷新 AT 最终结果写回前检查取消状态")
        attach_execution_result(
            entry, result, force_refresh=force_refresh, selected_refresh_driver=selected_refresh_driver, routes=routes,
        )
        writeback_ok = writeback._writeback_live_result(
            entry, account_id, result, operation_context=operation_context, current_boundary=lambda: refresh_boundary,
            save_result=save_result,
        )
        report_execution_finished(
            entry, result, email=email, reporter=reporter, routes=routes,
            selected_refresh_driver=selected_refresh_driver, force_refresh=force_refresh,
            writeback_ok=writeback_ok, probe_diagnostic=probe_diagnostic, observe=observe,
        )
        return result
    except (entry.account_task_store.OperationLeaseLost, entry.account_task_store.OperationAccountDeactivated):
        # The gateway owns lease-loss fencing and request-unknown conversion.
        # Do not turn a lost native fence into an ordinary service failure.
        debug_cancelled = True
        raise
    except entry.OperationCancelled as exc:
        debug_cancelled = True
        return _finish_cancelled_execution(
            entry, exc, account_id=account_id, force_refresh=force_refresh,
            refresh_boundary=refresh_boundary, operation_context=operation_context,
            preflight_open=preflight.open, network_open=routes.network_open, reporter=reporter,
            save_result=save_result, observe=observe, publish_result=publish_result,
        )
    except (entry.account_task_store.OperationSettlementPending, entry.account_task_store.OperationSettlementConflict, entry.account_task_store.OperationSettlementFenced):
        raise
    except Exception as exc:
        return _finish_failed_execution(
            entry, exc, account_id=account_id, force_refresh=force_refresh,
            refresh_boundary=refresh_boundary, operation_context=operation_context,
            preflight_open=preflight.open, network_open=routes.network_open, reporter=reporter,
            email=email, route=routes.view,
            save_result=save_result, observe=observe, publish_result=publish_result,
        )
    finally:
        entry._finish_execution_cleanup(
            entry, account_id=account_id, account_route=routes.held,
            result=result, force_refresh=force_refresh, final_network_failure=recovery.final_failure,
            release_queue_slot=release_queue_slot, debug_activation=preflight.debug_activation,
            debug_cancelled=debug_cancelled,
        )
