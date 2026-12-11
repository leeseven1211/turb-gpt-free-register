"""单次查活的 AT 恢复预算、换线决策及网络证据。"""
from __future__ import annotations

from dataclasses import dataclass, field
from types import ModuleType


@dataclass
class RecoveryState:
    """协议与浏览器兜底共用本次执行的恢复预算和证据。"""

    started_at: float | None = None
    deadline: float | None = None
    route_retries: int = 0
    attempts: int = 0
    same_route_retries: int = 0
    exhausted: bool = False
    timed_out: bool = False
    history: list[dict] = field(default_factory=list)
    final_failure: dict | None = None


def invoke_refresh(
    entry: ModuleType, state: RecoveryState, call, *,
    driver_name, operation_context, force_refresh, config_snapshot, proxy, reporter,
    invoke_refresh_once, current_boundary, release_failed_route, clear_route_view,
):
    """在原请求范围内恢复已证实的网络故障，线路的持有和释放交调用方。"""
    from core.network.at_transport_recovery import (
        AtRecoveryScope, AtRecoveryTimeout, network_failure, result_network_failure,
    )

    if not force_refresh:
        return invoke_refresh_once(call, driver_name=driver_name)
    retry_limit, timeout_seconds = entry._at_network_recovery_policy(config_snapshot)
    if state.started_at is None:
        state.started_at = entry.time.monotonic()
        state.deadline = state.started_at + timeout_seconds

    def snapshot():
        return {
            "same_route_retries": state.same_route_retries, "route_retries": state.route_retries,
            "attempts": state.attempts,
            "elapsed_seconds": round(max(0, entry.time.monotonic() - state.started_at), 3),
            "exhausted": state.exhausted, "timeout": state.timed_out,
            "history": list(state.history),
        }

    def safe_failure(failure):
        return {key: failure[key] for key in (
            "failure_kind", "exception_type", "curl_error_code", "http_status", "network_error",
            "transport_kind", "response_observed", "operation",
        ) if key in failure}

    def retry_event(event):
        detail = {"attempt": state.attempts, **safe_failure(event)}
        reporter.note(
            stage="authenticate", level="WARNING", message="AT 网络请求失败，沿原线路和当前步骤重试一次",
            detail={**detail, "same_route_retry": True},
        )
        state.history.append({**detail, "event": "same_route_retry"})
        del state.history[:-24]

    while True:
        state.final_failure = None
        scope = AtRecoveryScope(
            checkpoint=lambda: entry._checkpoint(operation_context, "AT 网络恢复前检查任务状态"),
            on_event=retry_event, deadline=state.deadline,
        )
        state.attempts += 1
        try:
            with scope.activate():
                attempt_result = invoke_refresh_once(call, driver_name=driver_name)
                if isinstance(attempt_result, dict) and attempt_result.get("ok") and str(attempt_result.get("access_token") or "").strip():
                    # 后置套餐/落库回调耗时不能把已拿到的 AT 改写为网络超时。
                    entry._checkpoint(operation_context, "AT 已获取，写回前检查任务状态")
                else:
                    scope.check()
                failure = result_network_failure(attempt_result)
        except AtRecoveryTimeout:
            state.same_route_retries += scope.same_route_retries
            if scope.pending_network_failure:
                state.final_failure = safe_failure(scope.pending_network_failure)
            state.exhausted = state.timed_out = True
            attempt_result = {
                "ok": False, "status": "failed", "error": "at_refresh_network_budget_exhausted",
                "error_category": "network", "live_check_driver": driver_name,
                "roxy_fallback_allowed": False,
            }
            if current_boundary() is not None:
                entry._record_refresh_receipt(operation_context, current_boundary(), "unknown", {
                    "response_observed": False, "network_recovery_timeout": True,
                })
                attempt_result = entry._mark_refresh_reconcile_required(attempt_result)
            else:
                attempt_result.update(mutation_submitted=False, action_dispatched=False)
            attempt_result["network_recovery"] = snapshot()
            return attempt_result
        except (entry.OperationCancelled, entry.account_task_store.OperationLeaseLost):
            raise
        except (
            entry.account_task_store.OperationSettlementPending,
            entry.account_task_store.OperationSettlementConflict,
            entry.account_task_store.OperationSettlementFenced,
        ):
            raise
        except Exception as exc:
            failure = network_failure(error=exc)
            if failure is None:
                raise
            attempt_result = {
                "ok": False, "status": "failed", "error": "refresh_driver_exception",
                "error_category": "network", "live_check_driver": driver_name,
                "auth_diagnostics": {"operation": "protocol_v3_auth" if driver_name == "protocol_v3" else "protocol_v2_auth",
                                     **failure},
            }
            if current_boundary() is not None:
                attempt_result = entry._mark_refresh_reconcile_required(attempt_result)
        state.same_route_retries += scope.same_route_retries
        if failure is None:
            state.final_failure = None
            if isinstance(attempt_result, dict):
                attempt_result["network_recovery"] = snapshot()
            return attempt_result
        state.final_failure = safe_failure(failure)
        # 通用驱动包装不能覆盖底层已确证的网络证据，耗尽后的错误分类也需要这份诊断。
        diagnostics = attempt_result.get("auth_diagnostics")
        diagnostics = dict(diagnostics) if isinstance(diagnostics, dict) else {}
        diagnostics.update({key: value for key, value in state.final_failure.items() if key != "operation"})
        if not diagnostics.get("operation"):
            diagnostics["operation"] = {
                "protocol_v3": "protocol_v3_auth", "browser_roxy": "roxy_login", "roxy_browser": "roxy_login",
            }.get(driver_name, "protocol_v2_auth")
        if diagnostics.get("cause_operation") or "cause_failure_kind" in diagnostics:
            diagnostics["cause_failure_kind"] = state.final_failure["failure_kind"]
        attempt_result["auth_diagnostics"] = diagnostics
        state.history.append({
            "event": "route_failure", "attempt": state.attempts, **state.final_failure,
        })
        del state.history[:-24]
        release_failed_route(attempt_result)
        if str(proxy or "").strip() or state.route_retries >= retry_limit:
            state.exhausted = True
            attempt_result["network_recovery"] = snapshot()
            return attempt_result
        state.route_retries += 1
        reporter.note(
            stage="authenticate", level="WARNING", message="AT 网络恢复仍失败，隔离原线路并换新线路重新登录",
            detail={"attempt": state.attempts, "route_retry": state.route_retries,
                    "restart_login": True, **state.final_failure},
        )
        clear_route_view()
