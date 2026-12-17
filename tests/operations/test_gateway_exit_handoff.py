"""仅正常原回调已完成责任交接时，Future 完成通知省去重复交接。"""
from concurrent.futures import Future
from contextlib import contextmanager, nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import concurrency, operation_run_admission as admission
from core.operations import operation_run_dispatcher as dispatcher, settlement, task_gateway
from core.operations.execution_context import AdmissionResult, ExecutionContext
from core.operations.executor import ScopedClaimWork


def execution(*, managed=True):
    context = ExecutionContext("permit", "execution", "operation_run:7", "plan_check", {"id": 7},
                               domain_schema="test_handoff", _domain_url="postgresql://handoff.invalid/offline")
    if managed:
        context.settlement_ticket = {"permit_id": "permit", "execution_id": "execution"}
        context._settlement_responsibility = SimpleNamespace(execution=context, release_requested=False,
                                                             ticket=context.settlement_ticket)
    return context


@pytest.fixture
def allowed(monkeypatch):
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda *args: True)
    monkeypatch.setattr(concurrency, "execution_scope", lambda execution: nullcontext())
    monkeypatch.setattr(settlement, "callback_started", lambda execution: True)
    monkeypatch.setattr(settlement, "callback_exited", Mock())
    monkeypatch.setattr(task_gateway, "notify_dispatch", Mock())


def test_normal_managed_exit_records_successful_handoff_even_when_permit_is_not_released(allowed, monkeypatch):
    context = execution()
    def requested(context, **kwargs):
        context._settlement_responsibility.release_requested = True
        return False
    monkeypatch.setattr(settlement, "request_release", requested)
    assert admission.execute_admitted(context, lambda: 42) == 42
    assert context._gateway_exit_handed_off is True


def test_handoff_without_original_release_request_does_not_claim_confirmation(allowed, monkeypatch):
    context = execution()
    monkeypatch.setattr(settlement, "request_release", lambda *args, **kwargs: False)
    assert admission.execute_admitted(context, lambda: 42) == 42
    assert not getattr(context, "_gateway_exit_handed_off", False)


@pytest.mark.parametrize("fault", ["handoff", "callback", "scope_exit", "unentered", "legacy"])
def test_legacy_and_failed_or_unentered_exit_keeps_future_fallback(allowed, monkeypatch, fault):
    context = execution(managed=fault != "legacy")
    if fault == "unentered":
        monkeypatch.setattr(settlement, "callback_started", lambda execution: False)
    if fault == "scope_exit":
        @contextmanager
        def broken_scope(execution):
            yield
            raise RuntimeError("合成执行范围退出失败")
        monkeypatch.setattr(concurrency, "execution_scope", broken_scope)
    def requested(context, **kwargs):
        context._settlement_responsibility.release_requested = True
        return False
    monkeypatch.setattr(settlement, "request_release", requested)
    monkeypatch.setattr(concurrency, "release_execution", Mock())
    if fault == "handoff":
        monkeypatch.setattr(task_gateway, "_handoff_execution", Mock(side_effect=RuntimeError("合成交接失败")))
    callback = Mock(side_effect=RuntimeError("合成业务失败")) if fault == "callback" else Mock(return_value=1)
    if fault in {"handoff", "callback", "scope_exit"}:
        with pytest.raises(RuntimeError):
            admission.execute_admitted(context, callback)
    else:
        admission.execute_admitted(context, callback)
    assert not getattr(context, "_gateway_exit_handed_off", False)


@pytest.mark.parametrize("mode", ["normal", "unconfirmed", "legacy", "cancelled", "failed"])
def test_future_only_skips_confirmed_normal_managed_handoff(allowed, monkeypatch, mode):
    context = execution(managed=mode != "legacy")
    if mode in {"normal", "legacy", "cancelled"}:
        context._gateway_exit_handed_off = True
    future = Future()
    pool = SimpleNamespace(available_slots=lambda: 1, try_submit=lambda *args: future)
    run = {"id": 7, "task_type": "plan_check", "source_system": "synthetic"}
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCHED", set())
    monkeypatch.setattr(task_gateway, "_operation", lambda: SimpleNamespace(list_dispatchable_runs=lambda **kwargs: [run]))
    monkeypatch.setattr(task_gateway, "admit_operation_run", lambda *args: AdmissionResult(context))
    monkeypatch.setattr(concurrency, "order_dispatch_candidates", lambda runs: runs)
    monkeypatch.setattr("core.operations.operation_dispatch_budget.DispatchBudget.read", lambda: None)
    monkeypatch.setattr(ScopedClaimWork, "for_execution", lambda callback, execution: ScopedClaimWork(callback))
    handoff, rollback = Mock(), Mock()
    monkeypatch.setattr(task_gateway, "_handoff_execution", handoff)
    monkeypatch.setattr(task_gateway, "rollback_admission", rollback)
    assert dispatcher._dispatch_registered_group({"plan_check": (Mock(), None)}, {}, pool) == 1
    if mode == "cancelled":
        assert future.cancel()
        rollback.assert_called_once_with(context, reason="submission_cancelled")
        handoff.assert_not_called()
    else:
        future.set_exception(RuntimeError("合成未进入回调失败")) if mode == "failed" else future.set_result(None)
        rollback.assert_not_called()
        if mode == "normal":
            handoff.assert_not_called()
        else:
            handoff.assert_called_once_with(context, reason="future_completed")
