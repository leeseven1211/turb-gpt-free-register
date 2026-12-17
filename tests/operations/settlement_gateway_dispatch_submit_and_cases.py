"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from core.operations import task_gateway as gateway
from core.operations import permit_lifecycle
from tests.operations.settlement_gateway_support import (
    ResultStore,
    participant,
    participant_registry,
)


@pytest.mark.parametrize("mode",["cancelled","rejected","submit_error","completed"])
def test_dispatch_submit_and_future_boundaries_share_original_responsibility(mode,participant_registry):
    from core.operations import concurrency
    from concurrent.futures import Future
    settlement = participant_registry
    execution = participant(settlement,started=False)
    # This case models admission before any worker callback starts.
    row = {"id":7,"task_type":"synthetic","source_system":"native_operations"}
    future = Future()
    if mode == "cancelled":
        future.cancel()
    elif mode == "completed":
        future.set_result(None)
    class Executor:
        def available_slots(self): return 1
        def try_submit(self,*args):
            if mode == "rejected": return None
            if mode == "submit_error": raise RuntimeError("synthetic executor rejection")
            return future
    store = SimpleNamespace(list_dispatchable_runs=lambda **kwargs:[row])
    with patch.object(gateway,"_operation",return_value=store), \
         patch("core.operations.operation_dispatch_budget.DispatchBudget.read", return_value=None), \
         patch.object(gateway,"_executor",return_value=Executor()), \
         patch.object(gateway,"admit_operation_run",return_value=SimpleNamespace(admitted=True,context=execution)), \
         patch.object(concurrency,"order_dispatch_candidates",side_effect=lambda rows:rows), \
         patch.object(gateway,"rollback_admission") as rollback, \
         patch.object(gateway,"_handoff_execution") as handoff, \
         patch.object(concurrency,"release_execution",side_effect=AssertionError("eager release forbidden")):
        try:
            gateway._dispatch_registered_group({"synthetic":(lambda run_id:None,("native_operations",))},{},None)
        finally:
            gateway.release_dispatch(7)
        if mode == "completed":
            handoff.assert_called_once_with(execution,reason="future_completed")
            rollback.assert_not_called()
        else:
            assert rollback.call_count == 1
            assert rollback.call_args.args == (execution,)
            handoff.assert_not_called()


def test_obligation_is_sanitized_once_before_freeze_and_duplicate_identity():
    store = ResultStore()
    with patch.object(gateway,"_operation",return_value=store):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8},execution_id="original")
        first = context.add_settlement_obligation("completion_dependency",resource_identity="child:71",
            payload={"child_run_id":71,"access_token":"synthetic-private", "password_setup":{"ok":True,"password":"private"}})
        again = context.add_settlement_obligation("completion_dependency",resource_identity="child:71",
            payload={"child_run_id":71,"access_token":"different-private", "password_setup":{"ok":True,"password":"other"}})
        assert first == again
        assert first["payload"] == {"child_run_id":71,"password_setup":{"ok":True}}


def test_defer_uses_authoritative_terminal_receipt_instead_of_claiming_queued():
    store = ResultStore()
    store.requeue_claimed_run = lambda *args,**kwargs:{"status":"cancelled","result_summary":{"cancelled":True}}
    with patch.object(gateway,"_operation",return_value=store):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8},execution_id="original")
        result = context.defer(delay_seconds=1,reason="requested defer")
    assert result["status"] == "cancelled"
    assert context.finished
    assert not context.deferred
    assert context.last_result.status == "cancelled"


def test_participant_failed_step_delete_transfers_exact_handle_before_conservative_submit(participant_registry):
    import time
    from contextlib import nullcontext
    from core.storage.operations import settlements
    from tests.operations.test_settlement_leases import LeaseStore
    settlement = participant_registry
    execution = participant(settlement)
    store = LeaseStore()
    events = []
    def delete(*args):
        events.append("delete")
        if store.failure: raise OSError("unknown step DELETE ACK")
        return True
    store.release_account_lease = delete
    def submit(intent, **kwargs):
        assert store.failure is False
        assert intent.origin["lease_requirement"] == "step_release_unconfirmed"
        events.append("submit")
        return {"actual_result":{"status":"attention_required","result_summary":{
            "reason":"step_lease_release_unconfirmed"}},"transition_id":intent.transition_id}
    with patch.object(gateway,"_current_settlement_execution",return_value=execution), \
         patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_domain_scope",return_value=nullcontext()), \
         patch.object(settlements,"submit_intent",side_effect=submit), \
         patch.object(settlements,"mark_cleanup_handoff",return_value=True), \
         patch.object(settlements,"run_cleanup_once",return_value=None), \
         patch.object(settlements,"cleanup_blocks_permit",return_value=False), \
         patch.object(settlement,"_release_execution",side_effect=lambda item,reason,deadline:setattr(item,"released",True) or True):
        context = gateway.OperationHandlerContext(execution.claimed_run,execution_id=execution.execution_id)
        with pytest.raises(gateway.OperationSettlementPending):
            with context.lease(scope_kind="step"):
                events.append("business-step")
        frozen = context._settlement_intent
        assert frozen is not None
        assert events == ["business-step","delete"]
        assert settlement.responsibility(execution).intent is frozen
        settlement.start_runtime()
        # Active callback still owns the original handle; carrier cannot DELETE.
        assert events == ["business-step","delete"]
        store.failure = False
        settlement.callback_exited(execution)
        gateway._handoff_execution(execution)
        assert settlement.drain_runtime(time.monotonic()+2)
        assert events == ["business-step","delete","delete","submit"]
        assert execution.released


@pytest.mark.parametrize("identity,payload",[("x"*1001,{}),("valid",[])])
def test_invalid_typed_obligation_is_rejected_before_intent_freeze(identity,payload):
    with patch.object(gateway,"_operation",return_value=ResultStore()):
        context = gateway.OperationHandlerContext({"id":7,"task_id":8},execution_id="original")
        with pytest.raises((ValueError,TypeError)):
            context.add_settlement_obligation("completion_dependency",resource_identity=identity,payload=payload)
        assert not context._settlement_obligations
        assert context._settlement_intent is None


@pytest.mark.parametrize("failed_stage",["released","initial_heartbeat_exception","initial_heartbeat_false"])
def test_scope_entry_failure_seals_unstarted_rollback_and_recovers_without_callback(participant_registry,failed_stage):
    import time
    from core.operations import concurrency
    from core.storage.operations import settlements
    settlement = participant_registry
    execution = participant(settlement,started=False)
    events=[]
    healthy=False
    execution.domain_schema="synthetic"
    execution._domain_url="offline"
    def submit(intent, **kwargs):
        events.append("local-requeue")
        assert intent.kind == "defer"
        assert intent.payload["subtype"] == "unstarted_rollback"
        if not healthy: raise OSError("synthetic persistence offline")
        return {"actual_result":{"status":"queued"},"transition_id":intent.transition_id}
    with patch.object(permit_lifecycle,"validate_execution",side_effect=AssertionError("outer scope must use its heartbeat proof")), \
         patch.object(concurrency.permits,"heartbeat",side_effect=OSError("initial heartbeat ACK unavailable") if failed_stage == "initial_heartbeat_exception" else None,return_value=failed_stage != "initial_heartbeat_false"), \
         patch.object(concurrency,"release_execution",side_effect=AssertionError("early release")), \
         patch.object(settlements,"submit_intent",side_effect=submit), \
         patch.object(settlements,"mark_cleanup_handoff",return_value=True), \
         patch.object(settlements,"run_cleanup_once",return_value=None), \
         patch.object(settlements,"cleanup_blocks_permit",return_value=False), \
         patch.object(settlement,"_release_execution",side_effect=lambda item,reason,deadline:setattr(item,"released",True) or events.append("permit-release") or True):
        # 本地拒绝仅覆盖入口；离开替身后继续核验原结算责任的持久失败与恢复。
        with patch.object(execution,"released",failed_stage == "released"), pytest.raises(Exception):
            gateway.execute_admitted(execution,lambda:events.append("business"))
        owned=settlement.responsibility(execution)
        assert owned.intent is not None
        assert owned.intent.payload["subtype"] == "unstarted_rollback"
        assert owned.callback_exited
        assert "business" not in events
        assert not execution.released
        healthy=True
        settlement.start_runtime()
        assert settlement.drain_runtime(time.monotonic()+2)
        assert execution.released
        assert "business" not in events
        assert events[-1] == "permit-release"


@pytest.mark.parametrize("late_error",[
    PermissionError("late permission"), gateway.OperationLeaseUnavailable("late acquisition"),
])
def test_confirmed_receipt_wins_over_late_permission_or_lease_business_catch(late_error):
    from core.operations import concurrency
    store=ResultStore()
    store.failed=False
    execution=SimpleNamespace(execution_id="original",claimed_run={"id":7,"task_id":8})
    def handler(context):
        context.finish(gateway.OperationResult.success({"writeback":"confirmed"}))
        raise late_error
    with patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_OPERATION_HANDLERS",{"synthetic":handler}), \
         patch.object(concurrency,"current_execution",return_value=execution), \
         patch.object(concurrency,"validate_execution",return_value=True), \
         patch.object(concurrency,"set_execution_state",return_value=True):
        result=gateway._execute_operation_handler("synthetic",7)
    assert result["status"] == "success"
    assert result["ok"]
    assert len(store.calls) == 1


def test_legacy_runtime_starts_owned_settlement_before_recovery_without_implicit_owner():
    from webui import runtime
    from core.operations import settlement
    from core.runtime import process,execution_access
    from core.storage import c2a
    from core.storage.operations import bulk
    events=[]
    def recovery(logger):
        events.append("recovery")
        raise RuntimeError("stop synthetic startup before unrelated workers")
    with patch.object(process,"get_runtime_context",return_value=None), \
         patch.object(execution_access,"component_start_allowed",return_value=True), \
         patch.object(runtime,"_runtime_started",False), \
         patch.object(runtime,"_legacy_settlement_started",False), \
         patch.object(runtime,"_legacy_settlement_atexit_registered",False), \
         patch.object(runtime.operation_task_store,"init",side_effect=lambda:events.append("storage")), \
         patch.object(bulk,"init",side_effect=lambda:events.append("bulk")), \
         patch.object(c2a,"init",side_effect=lambda:events.append("c2a")), \
         patch("core.sales.store.init"), \
         patch.object(settlement,"start_runtime",side_effect=lambda:events.append("settlement") or True), \
         patch.object(runtime.reconciliation,"recover_before_handlers",side_effect=recovery), \
         patch("atexit.register"):
        with pytest.raises(RuntimeError,match="stop synthetic"):
            runtime.start_runtime()
    assert events == ["storage","bulk","c2a","settlement","recovery"]


def test_legacy_runtime_stop_never_reports_clean_while_legacy_producers_remain():
    from webui import runtime
    from core.integrations.c2a import monitor
    from core.runtime import process
    with patch.object(process,"get_runtime_context",return_value=None), \
         patch.object(runtime,"_runtime_started",True), \
         patch.object(monitor, "stop_periodic_monitor", return_value=True) as stop_monitor:
        assert runtime.stop_runtime(timeout=0.01) is False
        stop_monitor.assert_called_once_with(timeout=0.01)
