"""离线验证调度拒收后的公平性与不同执行器的容量边界。"""
from concurrent.futures import Future
from contextlib import ExitStack
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.operations import concurrency, operation_run_dispatcher, task_gateway
from core.operations.operation_dispatch_budget import DispatchBudget
from core.runtime import execution_access
from core.storage import postgres


class DispatchCarrier:
    def __init__(self, slots, *, reject_first=False, on_submit=None):
        self.slots = slots
        self.reject_first = reject_first
        self.on_submit = on_submit
        self.attempted = []
        self.accepted = []
        self.futures = []

    def available_slots(self):
        return self.slots

    def try_submit(self, callback, run_id):
        self.attempted.append(run_id)
        if self.on_submit is not None:
            self.on_submit(run_id)
        if self.reject_first and len(self.attempted) == 1:
            return None
        self.slots -= 1
        future = Future()
        self.futures.append(future)
        self.accepted.append(run_id)
        return future

    def finish(self):
        for future in self.futures:
            future.set_result(None)


@pytest.fixture
def dispatch_state():
    state = SimpleNamespace(allowed=True, claimed=[], rolled_back=[])
    rows = [
        {"id": 71, "task_type": "account_setup_retry", "source_system": "native_operations"},
        {"id": 72, "task_type": "account_setup_retry", "source_system": "native_operations"},
    ]

    def admit(row, capacity_handler):
        state.claimed.append(row["id"])
        execution = SimpleNamespace(claimed_run=row)
        return SimpleNamespace(admitted=True, context=execution)

    with ExitStack() as stack:
        stack.enter_context(patch.object(DispatchBudget, "read", return_value=SimpleNamespace(
            available=lambda run: True, admitted=lambda execution: None,
        )))
        stack.enter_context(patch.object(postgres, "connect", side_effect=AssertionError("离线测试禁止连接数据库")))
        stack.enter_context(patch.object(postgres, "database_url", side_effect=AssertionError("离线测试禁止读取配置")))
        stack.enter_context(patch.object(execution_access, "scoped_claim_allowed", side_effect=lambda: state.allowed))
        stack.enter_context(patch.object(concurrency, "order_dispatch_candidates", side_effect=lambda rows: rows))
        stack.enter_context(patch.object(operation_run_dispatcher, "_RUN_DISPATCHED", set()))
        stack.enter_context(patch.object(task_gateway, "_operation", return_value=SimpleNamespace(
            list_dispatchable_runs=lambda **kwargs: rows,
        )))
        stack.enter_context(patch.object(task_gateway, "admit_operation_run", side_effect=admit))
        stack.enter_context(patch.object(task_gateway, "rollback_admission", side_effect=lambda execution:
            state.rolled_back.append(execution.claimed_run["id"])))
        stack.enter_context(patch.object(task_gateway, "_handoff_execution"))
        stack.enter_context(patch.object(task_gateway, "observe_operation_runs"))
        state.rows = rows
        yield state


def dispatch(pool):
    return task_gateway._dispatch_registered_group(
        {"account_setup_retry": (lambda run_id: None, None)}, {}, pool,
    )


def test_transient_submit_rejection_does_not_hide_later_candidate(dispatch_state):
    pool = DispatchCarrier(2, reject_first=True)
    try:
        assert dispatch(pool) == 1
        assert pool.accepted == [72]
        assert dispatch_state.claimed == [71, 72]
        assert dispatch_state.rolled_back == [71]
    finally:
        pool.finish()
    assert not operation_run_dispatcher._RUN_DISPATCHED


def test_global_pause_after_submit_stops_before_next_claim(dispatch_state):
    pool = DispatchCarrier(2, on_submit=lambda run_id: setattr(dispatch_state, "allowed", False))
    try:
        assert dispatch(pool) == 1
        assert dispatch_state.claimed == [71]
        assert pool.accepted == [71]
        assert dispatch_state.rolled_back == []
    finally:
        pool.finish()


def test_rollback_closing_gate_stops_before_next_claim(dispatch_state):
    pool = DispatchCarrier(2, reject_first=True)

    def rollback(execution):
        dispatch_state.rolled_back.append(execution.claimed_run["id"])
        dispatch_state.allowed = False

    with patch.object(task_gateway, "rollback_admission", side_effect=rollback):
        assert dispatch(pool) == 0
    assert dispatch_state.claimed == [71]
    assert dispatch_state.rolled_back == [71]
    assert not operation_run_dispatcher._RUN_DISPATCHED


def test_full_executor_after_scan_stops_claiming_its_candidates(dispatch_state):
    pool = DispatchCarrier(2, reject_first=True, on_submit=lambda run_id: setattr(pool, "slots", 0))
    assert dispatch(pool) == 0
    assert dispatch_state.claimed == [71]
    assert dispatch_state.rolled_back == [71]
    assert not operation_run_dispatcher._RUN_DISPATCHED


@pytest.mark.parametrize("reason", ["not_claimable", "account_busy", "batch_capacity"])
def test_busy_scan_yields_until_real_notification(dispatch_state, reason):
    wake = Event()
    pool = DispatchCarrier(2)
    denied = SimpleNamespace(admitted=False, blocked_by=(reason,))
    with patch.object(operation_run_dispatcher, "_RUN_DISPATCH_WAKE", wake):
        with patch.object(task_gateway, "admit_operation_run", return_value=denied) as admit:
            assert dispatch(pool) == 0
            assert admit.call_count == len(dispatch_state.rows)
            assert not operation_run_dispatcher._RUN_DISPATCHED
            assert not wake.is_set()
        try:
            assert dispatch(pool) == 2
        finally:
            pool.finish()
        assert wake.is_set()


def test_busy_scan_keeps_external_wake_and_checks_next_candidate(dispatch_state):
    wake = Event()
    pool = DispatchCarrier(1)
    admit = task_gateway.admit_operation_run

    def skip_first(row, capacity):
        if row["id"] == 71:
            operation_run_dispatcher.notify_dispatch()
            return SimpleNamespace(admitted=False, blocked_by=("not_claimable",))
        return admit(row, capacity)

    with patch.object(operation_run_dispatcher, "_RUN_DISPATCH_WAKE", wake), patch.object(
            task_gateway, "admit_operation_run", side_effect=skip_first):
        try:
            assert dispatch(pool) == 1
            assert pool.accepted == [72]
            assert wake.is_set()
        finally:
            pool.finish()


def test_full_permit_budget_observes_candidates_without_claims(dispatch_state):
    from config.concurrency import policy_values

    values = policy_values({})
    values["GLOBAL_TASK_WORKERS"] = 50
    budget = DispatchBudget(values, {("global", "deployment"): 50})
    pool = DispatchCarrier(50)
    with patch.object(DispatchBudget, "read", return_value=budget), patch.object(
            task_gateway, "observe_operation_runs") as observe:
        assert dispatch(pool) == 0
        assert dispatch_state.claimed == []
        assert pool.attempted == []
        observe.assert_called_once_with(dispatch_state.rows, {})
