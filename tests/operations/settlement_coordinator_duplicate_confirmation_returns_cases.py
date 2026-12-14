"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import threading
import time
from unittest.mock import patch
import pytest
from core.operations import settlement as coordinator
from core.operations.settlement_contracts import OperationSettlementConflict, OperationSettlementFenced, OperationSettlementPending, seal_intent, thaw
from tests.operations.settlement_coordinator_support import (
    execution,
    intent_for,
)


def test_duplicate_confirmation_returns_original_snapshot_and_conflict_never_submits(registry):
    job = execution("duplicate")
    ticket = {"permit_id": job.permit_id, "execution_id": job.execution_id}
    coordinator.register_execution(job, ticket)
    frozen = intent_for(job, status="success")
    calls = []

    def submit(intent, deadline):
        calls.append(intent)
        return {"transition_id": intent.transition_id, "result": {"status": "success"}}

    receipt = coordinator.settle(job, frozen, submit)
    receipt["result"]["status"] = "tampered"
    assert coordinator.settle(job, frozen, submit)["result"]["status"] == "success"
    assert len(calls) == 1
    with pytest.raises(OperationSettlementConflict):
        coordinator.settle(job, intent_for(job, status="failed"), submit)
    assert len(calls) == 1


def test_callback_exit_handoff_keeps_permit_until_exact_retry_is_confirmed(registry):
    job = execution("retry")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    coordinator.callback_started(job)
    frozen = intent_for(job, status="success", summary={"steps": [{"state": "done"}]})
    recovered = threading.Event()
    attempts = []

    def submit(intent, deadline):
        attempts.append(intent)
        if not recovered.is_set():
            raise OSError("database unavailable with private DSN")
        return {"transition_id": intent.transition_id, "result": thaw(intent.payload)}

    with pytest.raises(OperationSettlementPending):
        coordinator.settle(job, frozen, submit)
    coordinator.request_release(job)
    assert not coordinator.release_eligible(job)
    coordinator.callback_exited(job)
    assert not coordinator.release_eligible(job)
    facts = coordinator.active_counts()
    assert facts["settlement_pending"] == 1
    assert facts["unpersisted"] == 1
    assert facts["permit_pending"] == 0
    assert "private DSN" not in str(coordinator.runtime_status())
    # No release requested from the fixture's permit adapter: explicitly prove
    # the coordinator uses its local exact-release seam, not a business callback.
    with patch.object(coordinator, "_release_execution", side_effect=lambda item, reason, deadline: setattr(item, "released", True) or True):
        recovered.set()
        coordinator.start_runtime()
        assert coordinator.drain_runtime(time.monotonic() + 2)
    assert job.released
    assert all(item is frozen for item in attempts)
    assert coordinator.active_counts()["unpersisted"] == 0


def test_confirmed_terminal_does_not_release_while_callback_has_not_exited(registry):
    job = execution("active")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    coordinator.callback_started(job)
    coordinator.settle(job, intent_for(job, status="success"), lambda item, deadline: {"transition_id": item.transition_id})
    coordinator.request_release(job)
    assert not coordinator.release_eligible(job)
    assert not job.released
    coordinator.callback_exited(job)
    assert coordinator.release_eligible(job)


def test_status_and_stop_do_not_wait_for_uninterruptible_storage_io(registry):
    job = execution("blocked")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    entered = threading.Event()
    allow_exit = threading.Event()
    attempts = []

    def submit(item, deadline):
        attempts.append(deadline)
        if len(attempts) == 1:
            raise OSError("offline")
        entered.set()
        allow_exit.wait(2)
        return {"transition_id": item.transition_id}

    with pytest.raises(OperationSettlementPending):
        coordinator.settle(job, intent_for(job, status="success"), submit)
    coordinator.callback_exited(job)
    coordinator.start_runtime()
    assert entered.wait(1)
    started = time.monotonic()
    assert coordinator.active_counts()["compensation_inflight"] == 1
    assert coordinator.runtime_status()["thread_alive"]
    deadline = time.monotonic() + 0.02
    assert not coordinator.stop_runtime(deadline)
    assert time.monotonic() - started < 0.3
    assert not coordinator.stop_runtime(time.monotonic() + 1)
    allow_exit.set()
    # Join uses the original deadline on repeated stop. Wait for the real
    # carrier to finish without claiming that an expired join killed its I/O.
    worker = coordinator._THREAD
    worker.join(1)
    assert not worker.is_alive()


def test_blocking_actor_cleanup_happens_after_callback_exit_before_storage(registry):
    job = execution("actor")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    coordinator.callback_started(job)
    order = []
    released = threading.Event()

    class Cleanup:
        before_transition = True

        def release(self, deadline=None):
            order.append("actor_stop")
            released.set()
            return True

    cleanup = Cleanup()
    coordinator.register_cleanup(job, cleanup, key="actor:original")
    coordinator.register_cleanup(job, cleanup, key="actor:original")
    with pytest.raises(OperationSettlementConflict):
        coordinator.register_cleanup(job, Cleanup(), key="actor:original")

    def submit(item, deadline):
        assert released.is_set()
        order.append("persist")
        return {"transition_id": item.transition_id}

    with pytest.raises(OperationSettlementPending):
        coordinator.settle(job, intent_for(job, status="success"), submit)
    assert order == []
    coordinator.request_release(job)
    coordinator.callback_exited(job)
    with patch.object(coordinator, "_release_execution", side_effect=lambda item, reason, deadline: order.append("permit") or setattr(item, "released", True) or True):
        coordinator.start_runtime()
        assert coordinator.drain_runtime(time.monotonic() + 1)
    assert order == ["actor_stop", "persist", "permit"]


def test_failed_cleanup_stays_pending_without_persist_or_permit_release(registry):
    job = execution("cleanup-failed")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    coordinator.callback_started(job)
    cleanup_attempt = threading.Event()

    class Cleanup:
        before_transition = True

        def release(self, deadline=None):
            cleanup_attempt.set()
            return False

    coordinator.register_cleanup(job, Cleanup(), key="actor:failed")
    persisted = []
    with pytest.raises(OperationSettlementPending):
        coordinator.settle(job, intent_for(job, status="success"),
                           lambda item, deadline: persisted.append(item) or {"transition_id": item.transition_id})
    coordinator.callback_exited(job)
    coordinator.request_release(job)
    coordinator.start_runtime()
    assert cleanup_attempt.wait(1)
    assert not coordinator.drain_runtime(time.monotonic() + .03)
    assert persisted == []
    assert not job.released
    assert coordinator.active_counts()["resource_pending"] == 1


def test_unstarted_rollback_and_callback_start_share_one_barrier(registry):
    job = execution("rollback")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    intent = seal_intent(kind="defer", origin={"permit_id": job.permit_id, "execution_id": job.execution_id},
                         payload={"subtype": "unstarted_rollback"})
    coordinator.settle(job, intent, lambda item, deadline: {"transition_id": item.transition_id})
    assert coordinator.callback_started(job) is False
    other = execution("started")
    coordinator.register_execution(other, {"permit_id": other.permit_id, "execution_id": other.execution_id})
    assert coordinator.callback_started(other) is True
    with pytest.raises(OperationSettlementConflict):
        coordinator.settle(other, seal_intent(kind="defer",
                           origin={"permit_id": other.permit_id, "execution_id": other.execution_id},
                           payload={"subtype": "unstarted_rollback"}),
                           lambda item, deadline: {"transition_id": item.transition_id})


def test_deadline_is_published_without_waiting_and_never_extended(registry):
    coordinator.start_runtime()
    deadline = time.monotonic() + .04
    before = time.monotonic()
    coordinator.begin_shutdown(deadline)
    coordinator.begin_shutdown(deadline + 20)
    assert coordinator._attempt_deadline() <= deadline
    assert time.monotonic() - before < .02


def test_completed_drain_lifts_only_its_matching_background_deadline(registry):
    coordinator.start_runtime()
    deadline = time.monotonic() + .01
    coordinator.begin_shutdown(deadline)
    assert coordinator.end_shutdown(deadline + 1) is False
    assert coordinator._attempt_deadline() <= deadline
    assert coordinator.end_shutdown(deadline) is True
    assert coordinator._attempt_deadline() > deadline
    assert coordinator.runtime_status()["stopping"] is False
    assert coordinator.end_shutdown(deadline) is False


def test_missing_original_registry_prevents_new_reservation_and_another_ticket(registry):
    original = execution("lost")
    coordinator.register_execution(original, {"permit_id": original.permit_id, "execution_id": original.execution_id})
    coordinator._REGISTRY.clear()
    with coordinator.reserve_admission() as granted:
        assert granted is False
    another = execution("another")
    with pytest.raises(OperationSettlementFenced):
        coordinator.register_execution(another, {"permit_id": another.permit_id, "execution_id": another.execution_id})
    assert coordinator.responsibility(original) is None
    assert coordinator.active_counts()["registered"] >= 1
