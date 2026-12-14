"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import time
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from core.operations import settlement as coordinator
from core.operations.settlement_contracts import OperationSettlementFenced, OperationSettlementPending
from tests.operations.settlement_coordinator_support import (
    execution,
    intent_for,
)


@pytest.mark.parametrize("healthy", [False, True])
def test_same_intent_can_retry_blocked_superseded_cleanup_once_without_receipt(registry, healthy):
    job = execution("superseded_blocked")
    ticket = {"permit_id": job.permit_id, "execution_id": job.execution_id}
    item = coordinator.register_execution(job, ticket)
    frozen = intent_for(job, status="success")
    item.intent = frozen
    item._disposition = coordinator._freeze({
        "disposition_kind": "live_superseded", "original_intent_committed": False,
        "result": {"original_intent_committed": False}})
    item.callback_exited = True
    item.error_code = item._blocked_error = "settlement_storage_permission_denied"
    item.next_attempt = time.monotonic() + 3600
    calls = []
    class PermissionDenied(Exception):
        sqlstate = "42501"
    def release(**kwargs):
        calls.append(kwargs)
        if not healthy:
            raise PermissionDenied("private synthetic text")
        return True
    coordinator.register_cleanup(job, SimpleNamespace(release=release), key="exact-original")
    with pytest.raises(OperationSettlementFenced, match="settlement_original_intent_superseded"):
        coordinator.settle(job, frozen, lambda *args: pytest.fail("superseded intent must never resubmit"))
    assert len(calls) == 1
    assert item.intent is frozen
    assert item.receipt is None
    assert item.disposition["original_intent_committed"] is False
    assert bool(item._blocked_error) is not healthy


@pytest.mark.parametrize("healthy", [False, True])
def test_same_intent_rearms_pretransition_cleanup_once_and_retains_original_submit(registry, healthy):
    job = execution("pretransition_blocked")
    item = coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    frozen = intent_for(job, status="success")
    calls, submits = [], []
    repaired = [False]
    class PermissionDenied(Exception):
        sqlstate = "42501"
    def release(**kwargs):
        calls.append(kwargs)
        if not repaired[0]:
            raise PermissionDenied("private synthetic text")
        return True
    def submit(intent, deadline):
        submits.append(intent)
        return {"transition_id": intent.transition_id}
    coordinator.register_cleanup(job, SimpleNamespace(release=release),
                                 key="exact-original-before", before_transition=True)
    coordinator.callback_started(job)
    with pytest.raises(OperationSettlementPending):
        coordinator.settle(job, frozen, submit)
    coordinator.callback_exited(job)
    coordinator._progress(item)
    assert len(calls) == 1 and not submits
    assert item._blocked_error == "settlement_storage_permission_denied"
    repaired[0] = healthy
    with pytest.raises(OperationSettlementPending):
        coordinator.settle(job, frozen, lambda *args: pytest.fail("must preserve original submit adapter"))
    assert len(calls) == 2 and not submits
    assert item.intent is frozen
    if healthy:
        assert item.error_code == "" and item._blocked_error == ""
        coordinator._progress(item)
        assert submits == [frozen]
        assert item.receipt["transition_id"] == frozen.transition_id
    else:
        assert item.error_code == item._blocked_error == "settlement_storage_permission_denied"
        item.next_attempt = 0
        coordinator._progress(item)
        assert len(calls) == 2 and not submits


def test_initial_unmanaged_reservation_and_callback_remain_compatible(registry):
    with coordinator.reserve_admission() as granted:
        assert granted is True
    job = execution("unmanaged")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    assert coordinator.callback_started(job) is True


def test_unexpected_carrier_exit_is_sticky_even_without_local_registry(registry):
    gate = SimpleNamespace(blocked=set())
    gate.block = gate.blocked.add
    gate.unblock = gate.blocked.discard
    gate.reasons = lambda: tuple(gate.blocked)
    with patch.object(coordinator, "_STARTED", True), patch.object(
            coordinator, "_THREAD", SimpleNamespace(is_alive=lambda: False)), patch.object(
            coordinator, "_ADMISSION", gate):
        with coordinator.reserve_admission() as granted:
            assert granted is False
        status = coordinator.runtime_status()
        assert status["error_code"] == "settlement_carrier_unavailable"
        assert status["counts"]["registered"] >= 1
        assert "settlement_carrier_unavailable" in gate.blocked
        assert coordinator.start_runtime() is False


def test_actual_managed_carrier_death_blocks_claims_and_callbacks_with_intact_registry(registry):
    from core.runtime.context import AdmissionGate
    gate = AdmissionGate()
    job = execution("carrier_owned")
    item = coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    assert coordinator.callback_started(job)
    assert coordinator.start_runtime(admission=gate)
    gate.unblock("startup")
    assert gate.is_open()
    carrier = coordinator._THREAD
    with coordinator._CONDITION:
        coordinator._STOP = True
        coordinator._CONDITION.notify_all()
    carrier.join(.5)
    assert not carrier.is_alive()
    assert set(coordinator._REGISTRY) == coordinator._EXPECTED
    with coordinator.reserve_admission() as granted:
        assert granted is False
    assert not gate.is_open()
    assert coordinator.callback_started(execution("new_callback")) is False
    status = coordinator.runtime_status()
    assert status["error_code"] == "settlement_carrier_unavailable"
    assert status["counts"]["registered"] == 1
    assert coordinator.drain_runtime(time.monotonic()) is False
    assert coordinator.stop_runtime(time.monotonic()) is False
    assert coordinator.start_runtime() is False
    assert coordinator.responsibility(job) is item and not job.released
    frozen = intent_for(job, status="success")
    # Only the exact admitted owner may confirm its original local settlement.
    receipt = coordinator.settle(job, frozen,
        lambda intent, deadline: {"transition_id": intent.transition_id})
    assert receipt["transition_id"] == frozen.transition_id
    assert coordinator._CARRIER_ERROR == "settlement_carrier_unavailable"
