"""移交逐次套餐请求仍拥有的线路及其已观察事实。"""
from __future__ import annotations


def release_before_at_refresh(account_route, result: dict, account_id: int) -> None:
    from core.accounts.operation_results import AccountRouteCleanup
    if isinstance(account_route, AccountRouteCleanup):
        account_route.record_cleanup_facts({
            "operation_stage": "plan_before_at_refresh",
            "completed_steps": [],
            "observed_steps": [{"step": "plan_check", "ok": bool(result.get("ok")),
                                "http_status": result.get("http_status"),
                                "local_business_writeback_confirmed": False}],
            "unexecuted_steps": ["at_refresh", "plan_recheck"],
        })
    account_route.release(reason=f"plan-check-before-refresh-{account_id}")


def release_after_plan_check(account_route, result: dict | None, account_id: int) -> None:
    from core.accounts.operation_results import AccountRouteCleanup
    if isinstance(account_route, AccountRouteCleanup) and not account_route._cleanup_facts:
        account_route.record_cleanup_facts({
            "operation_stage": "plan_check_cleanup",
            "completed_steps": ["plan_check"] if result is not None else [],
            "observed_steps": [],
            "unexecuted_steps": ["plan_check"] if result is None else [],
        })
    if result and result.get("proxy_transport_failure") is True:
        account_route.release(reason=f"plan-check-{account_id}", fault=True)
    else:
        account_route.release(reason=f"plan-check-{account_id}")
