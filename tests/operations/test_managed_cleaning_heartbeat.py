"""正常持久回执仅省略同步 cleaning 写入，原结算演员和嵌套路径保留。"""
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import concurrency, operation_handler_execution as handlers, runtime, task_gateway as gateway
from core.operations.operation_result import OperationResult
from tests.operations.settlement_coordinator_support import registry
from tests.operations.test_permit_handoff import handoff


@pytest.fixture
def normal_success(handoff, monkeypatch):
    execution, item, release, clear = handoff
    execution.claimed_run["batch_id"] = 5
    item.callback_exited = item.release_requested = item._release_inflight = item._handoff_release_inflight = False
    item.callback_active = True
    monkeypatch.setattr(gateway, "_current_settlement_execution", lambda *args: execution)
    context = gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
    context._settlement_intent = item.intent
    context._settlement_receipt = dict(item._receipt)
    context._finished = True
    context._last_result = OperationResult.success({"stored": "confirmed"})
    return SimpleNamespace(context=context, execution=execution, item=item, release=release, clear=clear)


def test_exact_normal_receipt_does_not_require_callback_or_actors_to_have_exited(normal_success):
    case = normal_success
    case.item._leases[0][0]._state = "held"
    case.item._cleanups[0].handle.release_confirmed = False
    assert handlers._confirmed_managed_success(case.context, case.execution)
    assert case.item.callback_active and not case.item.callback_exited and not case.item.release_requested
    assert not case.execution.released and case.item._durable_pending
    case.release.assert_not_called()
    case.clear.assert_not_called()


@pytest.mark.parametrize("field,value", [
    ("receipt_id", 6), ("receipt_id", True), ("receipt_uuid", "other"),
    ("transition_id", "other"), ("request_digest", "other"), ("actual_digest", "other"),
])
def test_cached_receipt_must_match_registry_exactly(normal_success, field, value):
    case = normal_success
    case.context._settlement_receipt[field] = value
    assert not handlers._confirmed_managed_success(case.context, case.execution)


@pytest.mark.parametrize("field,value", [
    ("inflight", True), ("error_code", "failed"), ("_blocked_error", "blocked"),
    ("_reconcile_required", True), ("_disposition", {"kind": "superseded"}),
    ("_resource_mutations", 1), ("_scope_error", "unproved"), ("released", True),
])
def test_unhealthy_responsibility_keeps_cleaning_write(normal_success, field, value):
    case = normal_success
    setattr(case.item, field, value)
    assert not handlers._confirmed_managed_success(case.context, case.execution)


@pytest.mark.parametrize("field,value", [
    ("parent_task_id", 9), ("source_job_id", 9), ("registration_run_id", 9),
    ("batch_id", None), ("account_id", None), ("task_type", "token_refresh"),
    ("source_system", "registration"), ("resource_family", "registration_completion"),
])
def test_special_or_nonmanaged_execution_keeps_cleaning_write(normal_success, field, value):
    case = normal_success
    case.execution.claimed_run[field] = value
    assert not handlers._confirmed_managed_success(case.context, case.execution)


@pytest.mark.parametrize("missing", ["finished", "receipt", "intent", "execution", "owner"])
def test_incomplete_or_foreign_local_ack_keeps_cleaning_write(normal_success, missing):
    case = normal_success
    if missing == "finished":
        case.context._finished = False
    elif missing == "receipt":
        case.context._settlement_receipt = None
    elif missing == "intent":
        case.context._settlement_intent = None
    elif missing == "execution":
        case.context._execution = None
    else:
        case.item.execution = None
    assert not handlers._confirmed_managed_success(case.context, case.execution)


@pytest.mark.parametrize("status", ["failed", "attention_required", "request_unknown", "queued"])
def test_nonsuccess_registry_receipt_keeps_cleaning_write(normal_success, status):
    case = normal_success
    case.item._receipt["status"] = status
    case.context._settlement_receipt["status"] = status
    assert not handlers._confirmed_managed_success(case.context, case.execution)


@pytest.mark.parametrize("mode", ["normal", "nested", "mismatch"])
def test_handler_finally_skips_only_exact_outer_success(normal_success, monkeypatch, mode):
    case = normal_success
    context = case.context
    context._finished = False
    context._settlement_receipt = None
    monkeypatch.setattr(context, "checkpoint", Mock())
    actor = context._token
    heartbeat = Mock(return_value=True)

    def handler(actual):
        assert actual is context and runtime.current_token() is actor
        actual._finished = True
        actual._settlement_receipt = dict(case.item._receipt)
        if mode == "mismatch":
            actual._settlement_receipt["receipt_id"] = 6

    monkeypatch.setattr(gateway, "_OPERATION_HANDLERS", {"plan_check": handler})
    monkeypatch.setattr(gateway, "OperationHandlerContext", lambda *args, **kwargs: context)
    monkeypatch.setattr(gateway, "_domain_scope", lambda *args, **kwargs: nullcontext())
    monkeypatch.setattr("core.operations.executor.operation_log_context", lambda *args: nullcontext())
    monkeypatch.setattr(concurrency, "current_execution", lambda: case.execution)
    monkeypatch.setattr(concurrency, "validate_execution", lambda *args: True)
    monkeypatch.setattr(concurrency, "set_execution_state", heartbeat)
    outer = runtime.CancellationToken(8, "outer", lambda *args: False)
    with runtime.operation_context(outer) if mode == "nested" else nullcontext():
        result = handlers._execute_operation_handler("plan_check", 1)
        assert runtime.current_token() is (outer if mode == "nested" else None)
    assert result["status"] == "success"
    if mode == "normal":
        heartbeat.assert_not_called()
    else:
        heartbeat.assert_called_once_with(case.execution, "cleaning")
    assert case.item.callback_active and not case.item.callback_exited and not case.item.release_requested
    assert not case.execution.released and case.item._durable_pending
    case.release.assert_not_called()
    case.clear.assert_not_called()
