"""只聚合原顺序相邻候选，整组责任登记先于任何执行器提交。"""
from concurrent.futures import Future
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import managed_admission_recovery as recovery, operation_run_dispatcher as dispatcher
from core.operations import settlement, task_gateway
from core.operations.execution_context import AdmissionResult
from core.operations.operation_dispatch_batch import ManagedDispatchClaims
from tests.operations.managed_admission_support import environment


def run(index, **changes):
    return {"id": index, "batch_id": 12, "task_type": "plan_check", "source_system": "accounts",
            "task_id": index, "account_id": index, "resource_family": "openai_interactive",
            "status": "queued", "started_at": None,
            "data": {"bulk_target_round_id": index}, **changes}


@pytest.fixture
def dispatch(monkeypatch):
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCHED", set())
    multi = Mock(side_effect=lambda group: [AdmissionResult(SimpleNamespace(permit_id=f"p-{item['id']}")) for item in group])
    scalar = Mock(return_value=AdmissionResult())
    monkeypatch.setattr(task_gateway, "admit_operation_runs", multi)
    monkeypatch.setattr(task_gateway, "admit_operation_run", scalar)
    return SimpleNamespace(multi=multi, scalar=scalar, handlers={"plan_check": (Mock(), None)})


@pytest.mark.parametrize(("available", "expected"), [(50, 50), (80, 64)])
def test_groups_respect_fifty_available_slots_and_sixty_four_internal_limit(dispatch, available, expected):
    runs = [run(index) for index in range(1, 81)]
    grouped = ManagedDispatchClaims(runs, dispatch.handlers, {}, None)
    dispatcher.reserve_dispatch(1)
    assert grouped.claim(0, available).admitted
    assert [item["id"] for item in dispatch.multi.call_args.args[0]] == list(range(1, expected + 1))
    assert dispatcher._RUN_DISPATCHED == set(range(1, expected + 1))
    assert set(grouped.pending) == set(range(2, expected + 1))


@pytest.mark.parametrize("count", [1, 12, 63])
def test_ordinary_prefix_is_submitted_without_waiting_for_sixty_four(dispatch, count):
    grouped = ManagedDispatchClaims([run(index) for index in range(1, count + 1)], dispatch.handlers, {}, None)
    grouped.claim(0, 80)
    if count == 1:
        dispatch.scalar.assert_called_once()
        dispatch.multi.assert_not_called()
    else:
        assert [item["id"] for item in dispatch.multi.call_args.args[0]] == list(range(1, count + 1))


def test_special_first_candidate_keeps_original_eight_item_group(dispatch):
    runs = [run(index, started_at="earlier") for index in range(1, 13)]
    grouped = ManagedDispatchClaims(runs, dispatch.handlers, {}, None)
    grouped.claim(0, 50)
    assert [item["id"] for item in dispatch.multi.call_args.args[0]] == list(range(1, 9))


@pytest.mark.parametrize("changes", [
    {"batch_id": 13}, {"task_type": "token_refresh"}, {"data": {}}, {"source_system": "other"},
    {"resource_family": "another_family"}, {"started_at": "earlier"}, {"account_id": None},
    {"account_id": 1}, {"task_id": 1}, {"data": {"bulk_target_round_id": 1}},
    {"resource_family": "registration_completion", "data": {"bulk_target_round_id": 2, "registration_completion": True}},
])
def test_group_never_skips_incompatible_middle_candidate(dispatch, changes):
    handlers = {"plan_check": (Mock(), {"accounts"}), "token_refresh": (Mock(), None)}
    grouped = ManagedDispatchClaims([run(1), run(2, **changes), run(3)], handlers, {}, None)
    grouped.claim(0, 50)
    dispatch.multi.assert_not_called()
    dispatch.scalar.assert_called_once()
    assert 3 not in dispatcher._RUN_DISPATCHED


def test_custom_capacity_and_reserved_middle_candidate_stop_group(dispatch):
    grouped = ManagedDispatchClaims([run(1), run(2), run(3)], dispatch.handlers, {"plan_check": object()}, None)
    grouped.claim(0, 50)
    dispatch.multi.assert_not_called()
    dispatcher.reserve_dispatch(2)
    grouped = ManagedDispatchClaims([run(1), run(2), run(3)], dispatch.handlers, {}, None)
    grouped.claim(0, 50)
    dispatch.multi.assert_not_called()
    assert 3 not in dispatcher._RUN_DISPATCHED


def test_local_and_scope_capacity_bound_group_without_reordering(dispatch):
    budget = SimpleNamespace(values={"GLOBAL_TASK_WORKERS": 50, "ACCOUNT_PLAN_CHECK_WORKERS": 50},
                             counts={("global", "deployment"): 48})
    grouped = ManagedDispatchClaims([run(index) for index in range(1, 6)], dispatch.handlers, {}, budget)
    grouped.claim(0, 4)
    assert [item["id"] for item in dispatch.multi.call_args.args[0]] == [1, 2]


def test_dispatch_submits_only_after_entire_group_is_registered(environment, monkeypatch):
    runs = [run(index) for index in (1, 2, 3)]
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCHED", set())
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda: environment.gate.is_open())
    monkeypatch.setattr("core.operations.operation_dispatch_budget.DispatchBudget.read", lambda: None)
    monkeypatch.setattr(task_gateway, "_operation", lambda: SimpleNamespace(list_dispatchable_runs=lambda **kwargs: runs))
    submissions = []

    def submit(callback, run_id):
        assert settlement.register_execution.call_count == 3
        submissions.append(run_id)
        return Future()

    pool = SimpleNamespace(available_slots=lambda: 3, try_submit=submit)
    assert dispatcher._dispatch_registered_group({"plan_check": (Mock(), None)}, {}, pool) == 3
    assert submissions == [1, 2, 3]


def test_close_retains_failed_compensation_and_still_closes_remaining_reservations(environment, monkeypatch):
    grouped = ManagedDispatchClaims([run(1), run(2), run(3)], {}, {}, None)
    contexts = [SimpleNamespace(permit_id=f"p-{index}") for index in (2, 3)]
    grouped.pending = {index: AdmissionResult(context) for index, context in zip((2, 3), contexts)}
    monkeypatch.setattr(task_gateway, "rollback_admission", Mock(side_effect=[RuntimeError, None]))
    retain = Mock()
    monkeypatch.setattr(recovery, "retain_contexts", retain)
    dispatcher.reserve_dispatch(2)
    dispatcher.reserve_dispatch(3)
    grouped.close()
    retain.assert_called_once_with([contexts[0]])
    assert task_gateway.rollback_admission.call_count == 2
    assert not grouped.pending
    assert 2 not in dispatcher._RUN_DISPATCHED and 3 not in dispatcher._RUN_DISPATCHED


@pytest.mark.parametrize("fatal_type", [KeyboardInterrupt, SystemExit])
def test_group_fatal_clears_only_additional_local_reservations_and_preserves_contexts(dispatch, fatal_type):
    fatal = fatal_type("合成准入中断")
    context = SimpleNamespace(permit_id="already-committed")
    fatal.execution_contexts = (context,)
    dispatch.multi.side_effect = fatal
    grouped = ManagedDispatchClaims([run(index) for index in range(1, 51)], dispatch.handlers, {}, None)
    dispatcher.reserve_dispatch(1)
    with pytest.raises(fatal_type) as raised:
        grouped.claim(0, 50)
    assert raised.value is fatal
    assert fatal.execution_contexts == (context,)
    assert dispatcher._RUN_DISPATCHED == {1}
    assert not grouped.pending


@pytest.mark.parametrize("fatal_type", [KeyboardInterrupt, SystemExit])
def test_dispatch_fatal_clears_first_reservation_without_submitting_or_compensating(dispatch, monkeypatch, fatal_type):
    runs = [run(index) for index in range(1, 51)]
    fatal = fatal_type("合成准入中断")
    context = SimpleNamespace(permit_id="already-committed")
    fatal.execution_contexts = (context,)
    dispatch.multi.side_effect = fatal
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda: True)
    monkeypatch.setattr("core.operations.operation_dispatch_budget.DispatchBudget.read", lambda: None)
    monkeypatch.setattr(task_gateway, "_operation", lambda: SimpleNamespace(list_dispatchable_runs=lambda **kwargs: runs))
    rollback = Mock()
    monkeypatch.setattr(task_gateway, "rollback_admission", rollback)
    pool = SimpleNamespace(available_slots=lambda: 50, try_submit=Mock())
    with pytest.raises(fatal_type) as raised:
        dispatcher._dispatch_registered_group(dispatch.handlers, {}, pool)
    assert raised.value is fatal
    assert fatal.execution_contexts == (context,)
    assert not dispatcher._RUN_DISPATCHED
    pool.try_submit.assert_not_called()
    rollback.assert_not_called()


def test_dispatch_ordinary_admission_exception_keeps_logging_and_continuing(dispatch, monkeypatch):
    runs = [run(index) for index in range(1, 4)]
    dispatch.multi.side_effect = RuntimeError("合成普通准入失败")
    dispatch.scalar.side_effect = RuntimeError("合成普通准入失败")
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda: True)
    monkeypatch.setattr("core.operations.operation_dispatch_budget.DispatchBudget.read", lambda: None)
    monkeypatch.setattr(task_gateway, "_operation", lambda: SimpleNamespace(list_dispatchable_runs=lambda **kwargs: runs))
    report = Mock()
    monkeypatch.setattr(dispatcher.logger, "exception", report)
    pool = SimpleNamespace(available_slots=lambda: 3, try_submit=Mock())
    assert dispatcher._dispatch_registered_group(dispatch.handlers, {}, pool) == 0
    assert report.call_count == 3
    assert not dispatcher._RUN_DISPATCHED
    pool.try_submit.assert_not_called()
