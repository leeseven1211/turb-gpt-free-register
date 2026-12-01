"""离线验证调度拒收后的公平性与不同执行器的容量边界。"""
from concurrent.futures import Future
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

import pytest

from core.operations import concurrency, task_gateway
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
        stack.enter_context(patch.object(postgres, "connect", side_effect=AssertionError("离线测试禁止连接数据库")))
        stack.enter_context(patch.object(postgres, "database_url", side_effect=AssertionError("离线测试禁止读取配置")))
        stack.enter_context(patch.object(execution_access, "scoped_claim_allowed", side_effect=lambda: state.allowed))
        stack.enter_context(patch.object(concurrency, "order_dispatch_candidates", side_effect=lambda rows: rows))
        stack.enter_context(patch.object(task_gateway, "_RUN_DISPATCHED", set()))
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
    assert not task_gateway._RUN_DISPATCHED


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
    assert not task_gateway._RUN_DISPATCHED


def test_full_executor_after_scan_stops_claiming_its_candidates(dispatch_state):
    pool = DispatchCarrier(2, reject_first=True, on_submit=lambda run_id: setattr(pool, "slots", 0))
    assert dispatch(pool) == 0
    assert dispatch_state.claimed == [71]
    assert dispatch_state.rolled_back == [71]
    assert not task_gateway._RUN_DISPATCHED


def test_full_account_executor_keeps_extract_executor_dispatchable(dispatch_state):
    dispatch_state.rows.append(
        {"id": 73, "task_type": "extract_link", "source_system": "native_operations"},
    )
    accounts = DispatchCarrier(2, reject_first=True, on_submit=lambda run_id: setattr(accounts, "slots", 0))
    extracts = DispatchCarrier(1)
    handlers = {
        "account_setup_retry": (lambda run_id: None, None),
        "extract_link": (lambda run_id: None, None),
    }
    with patch.object(task_gateway, "_executor", return_value=accounts), \
            patch.object(task_gateway, "_extract_executor", return_value=extracts):
        try:
            assert task_gateway._dispatch_registered_group(handlers, {}, None) == 1
            assert dispatch_state.claimed == [71, 73]
            assert accounts.accepted == []
            assert extracts.accepted == [73]
        finally:
            accounts.finish()
            extracts.finish()
    assert not task_gateway._RUN_DISPATCHED
