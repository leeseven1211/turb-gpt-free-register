"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from core.operations import task_gateway as gateway


@pytest.fixture(autouse=True)
def offline_storage_guard():
    from core.storage import postgres
    with patch.object(postgres, "connect", side_effect=AssertionError("offline tests cannot connect")), \
         patch.object(postgres, "database_url", side_effect=AssertionError("offline tests cannot load config")):
        yield


class ResultStore:
    def __init__(self):
        self.calls = []
        self.failed = True

    def is_run_cancel_requested(self, *args):
        return False

    def finish_run(self, run_id, **kwargs):
        self.calls.append(kwargs)
        if self.failed:
            raise OSError("synthetic database unavailable")
        return {"id":run_id, "status":kwargs["status"], "result_summary":kwargs["result_summary"]}


@pytest.fixture
def participant_registry():
    import time
    from contextlib import ExitStack
    from core.operations import settlement
    from core.storage.operations import settlements
    previous_thread = settlement._THREAD
    assert previous_thread is None or not previous_thread.is_alive()
    assert settlement._CLEANUP_POOL is None and not settlement._CLEANUP_FUTURES
    assert all(value == 0 for value in settlement.active_counts().values()), settlement.runtime_status()
    assert not settlement._EXPECTED and not settlement._SCAN_BLOCKED
    assert settlement._RESERVATIONS == settlement._SCAN_INFLIGHT == 0
    assert settlement._RESERVATION.get() is None
    with ExitStack() as outer:
        # Preserve the idle caller's lifecycle before the real stop installs
        # its deadline and STOP flags, including when no carrier was created.
        for name in ("_DEADLINE", "_STOP", "_STARTED", "_STOP_WITH_PENDING",
                     "_REGISTRY_ERROR", "_CARRIER_ERROR"):
            outer.enter_context(patch.object(settlement, name, getattr(settlement, name)))
        assert settlement.stop_runtime(time.monotonic()+1)
        stack = outer.enter_context(ExitStack())
        for name, value in (
            ("_REGISTRY", {}), ("_EXPECTED", set()), ("_REGISTRY_ERROR", ""),
            ("_CARRIER_ERROR", ""), ("_DOMAINS", {}), ("_DEADLINE", None),
            ("_THREAD", None), ("_STARTED", False), ("_STOP", False),
            ("_CLEANUP_POOL", None), ("_CLEANUP_FUTURES", {}), ("_CLEANUP_STOPPING", False),
            ("_STOP_WITH_PENDING", False), ("_ADMISSION", None),
            ("_SCAN_NEXT", {}), ("_SCAN_FAILURES", {}), ("_SCAN_ERROR", ""),
            ("_SCAN_BLOCKED", {}), ("_SCAN_INFLIGHT", 0), ("_RESERVATIONS", 0),
        ):
            stack.enter_context(patch.object(settlement, name, value))
        yield settlement
        # Close each original synthetic responsibility through its real gate;
        # never erase pending tickets to make lifecycle counts look empty.
        def confirm(intent, **kwargs):
            return {"transition_id":intent.transition_id,"actual_result":gateway.settlement_thaw(intent.payload)}
        with patch.object(settlements,"submit_intent",side_effect=confirm), \
             patch.object(settlements,"mark_cleanup_handoff",return_value=True), \
             patch.object(settlements,"run_cleanup_once",return_value=None), \
             patch.object(settlements,"cleanup_blocks_permit",return_value=False), \
             patch.object(settlement,"_release_execution",side_effect=lambda item,reason,deadline:setattr(item,"released",True) or True):
            for item in list(settlement._REGISTRY.values()):
                assert not item.inflight
                if item.released:
                    continue
                settlement.callback_exited(item.execution)
                if item.intent is None:
                    frozen=gateway.seal_intent(kind="terminal",origin=gateway.settlement_thaw(item.ticket),
                        payload={"status":"attention_required","result_summary":{"synthetic_fixture_exit":True}})
                    settlement.settle(item.execution,frozen,lambda intent,deadline:confirm(intent))
                settlement.request_release(item.execution,reason="synthetic_fixture_exit")
            assert settlement.start_runtime()
            assert settlement.drain_runtime(time.monotonic()+1), settlement.runtime_status()
            assert all(value == 0 for value in settlement.active_counts().values())
            assert not settlement._EXPECTED
            assert settlement.stop_runtime(time.monotonic()+1)
            assert settlement._CLEANUP_POOL is None and not settlement._CLEANUP_FUTURES
            assert settlement._THREAD is not None and not settlement._THREAD.is_alive()
            assert not settlement._REGISTRY_ERROR and not settlement._CARRIER_ERROR
            assert not settlement._SCAN_BLOCKED
            assert settlement._RESERVATIONS == settlement._SCAN_INFLIGHT == 0


def participant(settlement, *, started=True):
    from core.operations.settlement_contracts import SettlementDomain
    execution = SimpleNamespace(permit_id="permit",execution_id="execution",execution_key="operation_run:7",
        claimed_run={"id":7,"task_id":8,"run_uuid":"run","account_id":9},released=False,
        settlement_domain=SettlementDomain("offline","synthetic","synthetic","original"),
        settlement_ticket={"ticket_id":"ticket","permit_id":"permit","execution_id":"execution",
            "run_id":7,"run_uuid":"run","task_id":8,"domain_id":"original"})
    settlement.register_execution(execution,execution.settlement_ticket)
    if started:
        assert settlement.callback_started(execution)
    return execution
