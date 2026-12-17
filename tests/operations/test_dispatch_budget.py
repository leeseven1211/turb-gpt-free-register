"""容量提示只减少无效准入，类型间保持独立，最终容量仍由事务裁决。"""
from types import SimpleNamespace

from config.concurrency import policy_values
from core.operations.operation_dispatch_budget import DispatchBudget


def test_global_full_does_not_send_candidates_to_claim():
    budget = DispatchBudget(policy_values({}), {("global", "deployment"): 100})
    assert not budget.available({"task_type": "plan_check"})


def test_type_full_does_not_hide_other_types():
    budget = DispatchBudget(policy_values({}), {("type", "plan_check"): 3})
    assert not budget.available({"task_type": "plan_check"})
    assert budget.available({"task_type": "token_refresh"})


def test_successful_claim_consumes_snapshot_hint():
    values = policy_values({})
    values.update(GLOBAL_TASK_WORKERS=50, ACCOUNT_PLAN_CHECK_WORKERS=50)
    budget = DispatchBudget(values, {("global", "deployment"): 49, ("type", "plan_check"): 49})
    assert budget.available({"task_type": "plan_check"})
    budget.admitted(SimpleNamespace(admission_scopes=[
        {"kind": "global", "key": "deployment", "limit": 50},
        {"kind": "type", "key": "plan_check", "limit": 50},
    ]))
    assert not budget.available({"task_type": "plan_check"})
    assert not budget.available({"task_type": "token_refresh"})
