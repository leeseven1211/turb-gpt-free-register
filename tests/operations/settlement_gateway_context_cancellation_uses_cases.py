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


def test_context_cancellation_uses_original_domain_even_outside_handler_scope():
    from contextlib import nullcontext
    store=ResultStore()
    original=object()
    observed=[]
    with patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_domain_scope",side_effect=lambda domain,**kwargs:observed.append(domain) or nullcontext()):
        context=gateway.OperationHandlerContext({"id":7,"task_id":8},execution_id="original")
        context._domain=original
        assert context.is_cancel_requested(force=True) is False
    assert observed == [original]


def test_registered_midflow_cleanup_failure_freezes_technical_exit_without_business_retry(participant_registry):
    import time
    from contextlib import nullcontext
    from core.operations import concurrency
    from core.storage.operations import settlements
    from tests.operations.test_settlement_leases import LeaseStore
    settlement=participant_registry
    execution=participant(settlement)
    store=LeaseStore()
    store.failure=False
    observed=[]
    healthy=False
    class Cleanup:
        release_confirmed=False
        def release(self, *, deadline=None):
            observed.append("cleanup")
            if not healthy:
                error_type=getattr(gateway,"OperationResourceCleanupPending",gateway.OperationSettlementPending)
                if error_type is gateway.OperationSettlementPending:
                    raise error_type("registered cleanup unavailable")
                raise error_type(cleanup=self,resource_identity="route:original",facts={
                    "operation_stage":"plan_country", "observed_steps":[{"country":"US","ok":True}],
                    "unexecuted_steps":["CA"],"local_business_writeback_confirmed":False})
            self.release_confirmed=True
            return True
    cleanup=Cleanup()
    calls=[]
    def submit(intent,**kwargs):
        calls.append(intent)
        return {"actual_result":{"status":intent.payload["status"],
            "result_summary":gateway.settlement_thaw(intent.payload["result_summary"])},"transition_id":intent.transition_id}
    captured=[]
    def handler(context):
        captured.append(context)
        with context.lease(scope_kind="final"):
            context.register_cleanup(cleanup,key="route:original",blocking=True)
            observed.append("country-US")
            cleanup.release()
            observed.append("country-CA-forbidden")
    with patch.object(concurrency,"current_execution",return_value=execution), \
         patch.object(concurrency,"validate_execution",return_value=True), \
         patch.object(concurrency,"set_execution_state",return_value=True), \
         patch.object(gateway,"_OPERATION_HANDLERS",{"synthetic":handler}), \
         patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_domain_scope",return_value=nullcontext()), \
         patch.object(settlements,"submit_intent",side_effect=submit), \
         patch.object(settlements,"mark_cleanup_handoff",return_value=True), \
         patch.object(settlements,"run_cleanup_once",return_value=None), \
         patch.object(settlements,"cleanup_blocks_permit",return_value=False), \
         patch.object(settlement,"_release_execution",side_effect=lambda item,reason,deadline:setattr(item,"released",True) or True):
        try:
            gateway._execute_operation_handler("synthetic",7)
        except gateway.OperationSettlementPending:
            pass
        context=captured[0]
        assert context._settlement_intent is not None
        frozen=context._settlement_intent
        assert frozen.payload["status"] == "attention_required"
        summary=frozen.payload["result_summary"]
        assert summary["outcome"] == "resource_cleanup_pending"
        assert summary["cause_code"] == "resource_release_unconfirmed"
        assert summary["observed_steps"][0]["country"] == "US"
        assert summary["unexecuted_steps"] == ("CA",)
        assert summary["automatic_business_retry"] is False
        assert "request_unknown" not in str(summary)
        assert "country-CA-forbidden" not in observed
        assert len(captured) == 1
        settlement.callback_exited(execution)
        gateway._handoff_execution(execution)
        healthy=True
        settlement.start_runtime()
        assert settlement.drain_runtime(time.monotonic()+2)
        assert execution.released and cleanup.release_confirmed
        assert len(calls) == 1 and calls[0] is frozen
        assert observed.count("country-US") == 1


def test_unregistered_cleanup_signal_cannot_create_terminal_authority():
    error_type=getattr(gateway,"OperationResourceCleanupPending",None)
    assert error_type is not None
    with patch.object(gateway,"_operation",return_value=ResultStore()):
        context=gateway.OperationHandlerContext({"id":7,"task_id":8},execution_id="original")
        error=error_type(cleanup=object(),resource_identity="not-owned",facts={})
        with pytest.raises(gateway.OperationSettlementFenced):
            context.finish_cleanup_failure(error)
        assert context._settlement_intent is None


def test_plain_pending_without_exact_cleanup_is_never_guessed_into_terminal():
    from core.operations import concurrency
    store=ResultStore()
    execution=SimpleNamespace(execution_id="original",claimed_run={"id":7,"task_id":8})
    captured=[]
    def handler(context):
        captured.append(context)
        raise gateway.OperationSettlementPending("untyped unavailable")
    with patch.object(gateway,"_operation",return_value=store), \
         patch.object(gateway,"_OPERATION_HANDLERS",{"synthetic":handler}), \
         patch.object(concurrency,"current_execution",return_value=execution), \
         patch.object(concurrency,"validate_execution",return_value=True), \
         patch.object(concurrency,"set_execution_state",return_value=True):
        with pytest.raises(gateway.OperationSettlementPending):
            gateway._execute_operation_handler("synthetic",7)
    assert captured[0]._settlement_intent is None
    assert store.calls == []


def test_cleanup_control_facts_are_frozen_and_sanitized_without_private_payload():
    handle=object()
    facts={"observed_steps":[{"country":"US","ok":True}],"access_token":"synthetic-private"}
    signal=gateway.OperationResourceCleanupPending(cleanup=handle,resource_identity="route:original",facts=facts)
    facts["observed_steps"][0]["ok"]=False
    assert signal.facts["observed_steps"][0]["ok"] is True
    assert "access_token" not in signal.facts
    assert "synthetic-private" not in str(signal)


def test_registered_key_with_wrong_cleanup_object_cannot_seal_or_release(participant_registry):
    from core.operations import settlement
    execution=participant(participant_registry)
    with patch.object(gateway,"_current_settlement_execution",return_value=execution), \
         patch.object(gateway,"_operation",return_value=ResultStore()):
        context=gateway.OperationHandlerContext(execution.claimed_run,execution_id=execution.execution_id)
        original=SimpleNamespace(release=lambda **kwargs:True)
        context.register_cleanup(original,key="route:original")
        error=gateway.OperationResourceCleanupPending(cleanup=object(),resource_identity="route:original")
        with pytest.raises(gateway.OperationSettlementFenced):
            context.finish_cleanup_failure(error)
        assert context._settlement_intent is None
        assert not execution.released
        assert settlement.responsibility(execution).intent is None


@pytest.mark.parametrize("confirmed",[False,True])
def test_cleanup_control_preserves_preexisting_original_success_intent(confirmed):
    store=ResultStore()
    store.failed=not confirmed
    with patch.object(gateway,"_operation",return_value=store):
        context=gateway.OperationHandlerContext({"id":7,"task_id":8},execution_id="original")
        if confirmed:
            context.finish(gateway.OperationResult.success({"stored":"known"}))
        else:
            with pytest.raises(gateway.OperationSettlementPending):
                context.finish(gateway.OperationResult.success({"stored":"known"}))
        original=context._settlement_intent
        error=gateway.OperationResourceCleanupPending(cleanup=object(),resource_identity="unknown")
        if confirmed:
            result=context.finish_cleanup_failure(error)
            assert result["status"] == "success"
        else:
            with pytest.raises(gateway.OperationSettlementPending):
                context.finish_cleanup_failure(error)
        assert context._settlement_intent is original
        assert context._settlement_intent.payload["status"] == "success"
        assert len(store.calls) == 1


def test_cleanup_technical_exit_keeps_preexisting_stored_remote_safety_classification(participant_registry):
    settlement=participant_registry
    execution=participant(settlement)
    execution.claimed_run["result_summary"]={"outcome":"request_unknown","reconcile_required":True,
        "completed_steps":["saved-step"]}
    from core.storage.operations import settlements
    with patch.object(gateway,"_current_settlement_execution",return_value=execution), \
         patch.object(gateway,"_operation",return_value=ResultStore()), \
         patch.object(settlements,"submit_intent",side_effect=lambda intent,**kwargs:{
             "actual_result":{"status":intent.payload["status"],
                "result_summary":gateway.settlement_thaw(intent.payload["result_summary"])},
             "transition_id":intent.transition_id}):
        context=gateway.OperationHandlerContext(execution.claimed_run,execution_id=execution.execution_id)
        cleanup=SimpleNamespace(release=lambda **kwargs:True)
        context.register_cleanup(cleanup,key="route:original")
        context.finish_cleanup_failure(gateway.OperationResourceCleanupPending(
            cleanup=cleanup,resource_identity="route:original",facts={"unexecuted_steps":["next"]}))
        summary=context._settlement_intent.payload["result_summary"]
        assert summary["outcome"] == "request_unknown"
        assert summary["reconcile_required"] is True
        assert summary["completed_steps"] == ("saved-step",)
        assert summary["cause_code"] == "resource_release_unconfirmed"
