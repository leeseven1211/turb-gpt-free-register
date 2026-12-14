"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from core.operations import task_gateway as gateway
from tests.operations.settlement_gateway_support import (
    ResultStore,
    participant,
    participant_registry,
)


def test_native_finish_failure_freezes_first_result_and_forbids_replacement():
    store = ResultStore()
    with patch.object(gateway,"_operation", return_value=store):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8}, execution_id="original")
        summary = {"steps":[{"state":"done"}]}
        with pytest.raises(Exception):
            context.finish(gateway.OperationResult.success(summary))
        summary["steps"][0]["state"] = "mutated"
        with pytest.raises(Exception):
            context.finish(gateway.OperationResult.failed("late catch"))
        assert len(store.calls) == 1
        assert store.calls[0]["result_summary"]["steps"][0]["state"] == "done"


def test_duplicate_finish_is_pure_confirmation():
    store = ResultStore()
    store.failed = False
    with patch.object(gateway,"_operation", return_value=store):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8}, execution_id="original")
        result = gateway.OperationResult.success({"writeback":"done"})
        first = context.finish(result)
        assert context.finish(result) == first
        assert len(store.calls) == 1


def test_confirmed_actual_result_drives_context_success_hooks():
    store = ResultStore()
    store.failed = False
    store.finish_run = lambda *args, **kwargs: {
        "status":"attention_required", "result_summary":{"outcome":"request_unknown"},
        "error_message":"original remote receipt incomplete"}
    with patch.object(gateway,"_operation", return_value=store):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8}, execution_id="original")
        context.finish(gateway.OperationResult.success({"requested":"success"}))
        assert context.finished
        assert context.last_result.status == "request_unknown"
        assert not context.last_result.as_dict()["ok"]


def test_defer_failure_is_frozen_before_later_cancellation_and_no_terminal_write():
    store = ResultStore()
    calls = []
    def requeue(run_id, **kwargs):
        calls.append(kwargs)
        raise OSError("synthetic offline")
    store.requeue_claimed_run = requeue
    with patch.object(gateway,"_operation", return_value=store):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8}, execution_id="original")
        data = {"next":{"page":2}}
        with pytest.raises(gateway.OperationSettlementPending):
            context.defer(delay_seconds=3,reason="awaiting local receipt",data=data)
        data["next"]["page"] = 999
        context.cancellation.request_local()
        with pytest.raises(gateway.OperationSettlementConflict):
            context.finish(gateway.OperationResult.cancelled())
        assert context._settlement_intent.payload["data"]["next"]["page"] == 2
        assert len(calls) == 1
        assert store.calls == []


def test_obligation_declaration_freezes_nested_payload_and_rejects_late_append():
    store = ResultStore()
    store.failed = False
    with patch.object(gateway,"_operation", return_value=store):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8}, execution_id="original")
        payload = {"child":{"run_id":71}}
        context.add_settlement_obligation("completion_dependency",resource_identity="child:71",payload=payload)
        payload["child"]["run_id"] = 99
        context.finish(gateway.OperationResult.success())
        assert context._settlement_intent.obligations[0]["payload"]["child"]["run_id"] == 71
        with pytest.raises(gateway.OperationSettlementConflict):
            context.add_settlement_obligation("completion_dependency",resource_identity="child:99",payload={})


def test_execute_admitted_handoff_uses_callback_barrier_without_eager_permit_release():
    from contextlib import nullcontext
    from core.operations import concurrency, settlement
    from core.runtime import execution_access
    execution = SimpleNamespace(settlement_ticket={"ticket_id":"original"})
    events = []
    with patch.object(concurrency,"execution_scope",return_value=nullcontext()), \
         patch.object(concurrency,"release_execution",side_effect=lambda *a,**k:events.append("unsafe-release")), \
         patch.object(execution_access,"execution_allowed",return_value=True), \
         patch.object(settlement,"callback_started",side_effect=lambda item:events.append("started") or True), \
         patch.object(settlement,"callback_exited",side_effect=lambda item:events.append("exited")), \
         patch.object(settlement,"request_release",side_effect=lambda *a,**k:events.append("handoff")):
        assert gateway.execute_admitted(execution,lambda:events.append("business") or 42) == 42
    assert events == ["started","business","exited","handoff"]


def test_unstarted_rollback_failure_hands_off_and_does_not_release():
    from core.operations import concurrency, settlement
    from core.operations.settlement_contracts import SettlementDomain
    domain = SettlementDomain("offline", "synthetic", "synthetic", "original")
    execution = SimpleNamespace(permit_id="permit",execution_id="execution",execution_key="operation_run:7",
        claimed_run={"id":7,"task_id":8,"run_uuid":"run"},
        settlement_domain=domain,settlement_ticket={"ticket_id":"ticket","permit_id":"permit",
            "execution_id":"execution","run_id":7,"run_uuid":"run","domain_id":"original"})
    calls=[]
    def pending(item,intent,submit):
        calls.append(intent)
        raise gateway.OperationSettlementPending("synthetic offline")
    with patch.object(gateway,"_operation",return_value=ResultStore()), \
         patch.object(concurrency,"release_execution",side_effect=AssertionError("early release")), \
         patch.object(settlement,"settle",side_effect=pending), \
         patch.object(settlement,"callback_exited"), patch.object(settlement,"request_release") as release:
        with pytest.raises(gateway.OperationSettlementPending):
            gateway.rollback_admission(execution)
        assert calls[0].kind == "defer"
        assert calls[0].payload["subtype"] == "unstarted_rollback"
        assert calls[0].origin["permit_id"] == "permit"
        release.assert_called_once()


def test_native_participant_pending_retries_only_frozen_storage_and_final_token(participant_registry):
    import time
    from core.storage.operations import settlements
    from tests.operations.test_settlement_leases import LeaseStore
    settlement = participant_registry
    execution = participant(settlement)
    store = LeaseStore()
    calls = []
    healthy = False
    original_observation = {"actions":[{"operation":"mfa_activate","submission":"not_submitted"}]}
    actual_diagnostic = {"primary":None,"schema_version":1}

    def submit(intent, **kwargs):
        calls.append((intent,kwargs["domain"]))
        if not healthy:
            raise OSError("synthetic unavailable")
        return {"actual_result":{"status":"success","result_summary":{"stored":"actual"},
                                 "diagnostic":actual_diagnostic,"diagnostic_revision":1},
                "transition_id":intent.transition_id}
    with patch.object(gateway,"_current_settlement_execution",return_value=execution), \
         patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_domain_scope",return_value=__import__('contextlib').nullcontext()), \
         patch.object(settlements,"submit_intent",side_effect=submit), \
         patch.object(settlements,"mark_cleanup_handoff",return_value=True), \
         patch.object(settlements,"run_cleanup_once",return_value=None), \
         patch.object(settlements,"cleanup_blocks_permit",return_value=False), \
         patch.object(settlement,"_release_execution",side_effect=lambda item,reason,deadline:setattr(item,"released",True) or True):
        context = gateway.OperationHandlerContext(execution.claimed_run,execution_id=execution.execution_id)
        with context.lease(scope_kind="final") as lease:
            pass
        original = {"steps":[{"done":True}]}
        with pytest.raises(gateway.OperationSettlementPending):
            context.finish(gateway.OperationResult.success(original, diagnostic=original_observation))
        original["steps"][0]["done"] = False
        original_observation["actions"][0]["submission"] = "submitted"
        assert not context.release_lease()
        assert not lease.released
        assert store.deletes == 0
        frozen = context._settlement_intent
        assert frozen.origin["lease_token"] == lease.token
        assert frozen.payload["result_summary"]["steps"][0]["done"] is True
        assert frozen.payload["diagnostic"]["actions"][0]["submission"] == "not_submitted"
        settlement.callback_exited(execution)
        gateway._handoff_execution(execution)
        healthy = True
        settlement.start_runtime()
        assert settlement.drain_runtime(time.monotonic()+2)
        assert execution.released and lease.released
        assert store.deletes == 0
        assert all(item is frozen and domain is execution.settlement_domain for item,domain in calls)
        # Retry from context is a pure receipt read; actual row determines result.
        context.finish(gateway.OperationResult.success({"steps":[{"done":True}]},
                                                       diagnostic=gateway.settlement_thaw(frozen.payload["diagnostic"])))
        assert context.last_result.summary == {"stored":"actual"}
        assert context.last_result.as_dict()["diagnostic"] == actual_diagnostic
        assert context.last_result.as_dict()["diagnostic_revision"] == 1


def test_started_callback_can_never_be_unstarted_rollback_even_after_exit(participant_registry):
    settlement = participant_registry
    execution = participant(settlement)
    settlement.callback_exited(execution)
    with pytest.raises(gateway.OperationSettlementConflict):
        gateway.rollback_admission(execution)
    assert settlement.responsibility(execution).intent is None


@pytest.mark.parametrize("late_error", [
    gateway.OperationCancelled("late cancellation"),
    gateway.OperationLeaseLost("late heartbeat"),
    gateway.OperationAccountDeactivated("late account status"),
    PermissionError("late permission"), RuntimeError("late generic catch"),
])
def test_native_handler_late_exception_cannot_replace_frozen_success(late_error):
    from core.operations import concurrency
    store = ResultStore()
    execution = SimpleNamespace(execution_id="original",claimed_run={"id":7,"task_id":8})
    def handler(context):
        try:
            context.finish(gateway.OperationResult.success({"writeback":"confirmed"}))
        except gateway.OperationSettlementPending:
            raise late_error
    with patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_OPERATION_HANDLERS",{"synthetic":handler}), \
         patch.object(concurrency,"current_execution",return_value=execution), \
         patch.object(concurrency,"validate_execution",return_value=True), \
         patch.object(concurrency,"set_execution_state",return_value=True):
        with pytest.raises(gateway.OperationSettlementPending):
            gateway._execute_operation_handler("synthetic",7)
    assert len(store.calls) == 1
    assert store.calls[0]["status"] == "success"


def test_native_handler_preserves_actual_confirmed_success_after_late_cleanup_error():
    from core.operations import concurrency
    store = ResultStore()
    store.failed = False
    execution = SimpleNamespace(execution_id="original",claimed_run={"id":7,"task_id":8})
    def handler(context):
        context.finish(gateway.OperationResult.success({"writeback":"confirmed"}))
        raise RuntimeError("late cleanup failure")
    with patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_OPERATION_HANDLERS",{"synthetic":handler}), \
         patch.object(concurrency,"current_execution",return_value=execution), \
         patch.object(concurrency,"validate_execution",return_value=True), \
         patch.object(concurrency,"set_execution_state",return_value=True):
        result = gateway._execute_operation_handler("synthetic",7)
    assert result["status"] == "success"
    assert result["ok"]
    assert len(store.calls) == 1
