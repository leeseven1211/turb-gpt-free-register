"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import threading
import time
from types import ModuleType
import sys
from unittest.mock import patch
import pytest
from core.operations import settlement as coordinator
from core.operations.settlement_contracts import OperationSettlementConflict
from tests.operations.settlement_coordinator_support import (
    domain_for,
    execution,
    intent_for,
)


def test_carrier_periodically_detects_lost_registry_without_status_poll(registry):
    blocked = threading.Event()

    class Gate:
        def block(self, reason):
            if reason == "settlement_registry_missing":
                blocked.set()

        def unblock(self, reason):
            pass

        def reasons(self):
            return ()

    coordinator.start_runtime(admission=Gate())
    original = execution("lost-periodic")
    coordinator.register_execution(original, {"permit_id": original.permit_id, "execution_id": original.execution_id})
    coordinator._REGISTRY.clear()
    assert blocked.wait(.2)
    assert coordinator.release_eligible(original) is False


def test_explicit_finalization_can_join_stopped_carrier_with_a_new_join_budget(registry):
    domain = domain_for("join_only")
    entered = threading.Event()
    let_exit = threading.Event()
    storage = ModuleType("core.storage.operations.settlements")
    storage.verify_domain = lambda *args, **kwargs: True

    def scan(**kwargs):
        entered.set()
        let_exit.wait(1)

    storage.run_cleanup_once = scan
    import core.storage.operations as storage_package
    with patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True):
        coordinator.start_runtime(domain=domain)
        assert entered.wait(.5)
        original = time.monotonic() + .01
        coordinator.begin_shutdown(original)
        assert coordinator.stop_runtime(original) is False
        assert coordinator._STOP is True
        assert coordinator.end_shutdown(original) is False
        next_deadline = time.monotonic() + .5
        coordinator.begin_finalization(next_deadline)
        assert coordinator._STOP is True
        let_exit.set()
        assert coordinator.stop_runtime(next_deadline) is True
        assert not coordinator._THREAD.is_alive()


def test_admission_reservation_prevents_claim_without_capacity(registry):
    with patch.object(coordinator, "_MAX_RESPONSIBILITIES", 1):
        with coordinator.reserve_admission() as granted:
            assert granted is True
            with coordinator.reserve_admission() as second:
                assert second is False
            job = execution("reserved")
            coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
        with coordinator.reserve_admission() as second:
            assert second is False


def test_status_does_not_acquire_a_lease_lock_held_during_database_io(registry):
    job = execution("lease-io")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    release_lock = threading.Lock()

    class Lease:
        _state = "held"

        @property
        def released(self):
            with release_lock:
                return self._state == "release_confirmed"

    coordinator.register_lease(job, Lease())
    coordinator.settle(job, intent_for(job, status="success"),
                       lambda item, deadline: {"transition_id": item.transition_id})
    with release_lock:
        checked = threading.Event()
        observer = threading.Thread(target=lambda: (coordinator.runtime_status(), checked.set()))
        observer.start()
        assert checked.wait(.1)
    observer.join(1)


def test_same_receipt_remains_confirmable_after_completed_index_is_reclaimed(registry):
    job = execution("history")
    ticket = {"permit_id": job.permit_id, "execution_id": job.execution_id}
    coordinator.register_execution(job, ticket)
    intent = intent_for(job, status="success")
    receipt = coordinator.settle(job, intent, lambda item, deadline: {"transition_id": item.transition_id})
    coordinator.callback_exited(job)
    coordinator.request_release(job)
    with patch.object(coordinator, "_release_execution", side_effect=lambda item, reason, deadline: setattr(item, "released", True) or True):
        coordinator.start_runtime()
        assert coordinator.drain_runtime(time.monotonic() + 1)
    other = execution("history-other")
    coordinator.register_execution(other, {"permit_id": other.permit_id, "execution_id": other.execution_id})
    assert coordinator.settle(job, intent, lambda item, deadline: pytest.fail("duplicate storage write")) == receipt


def test_durable_cleanup_is_exact_and_cannot_claim_before_physical_handoff(registry):
    job = execution("durable")
    job.settlement_domain = domain_for("durable")
    ticket = {"permit_id": job.permit_id, "execution_id": job.execution_id,
              "ticket_id": "original-ticket", "domain_id": job.settlement_domain.domain_id}
    coordinator.register_execution(job, ticket)
    coordinator.callback_started(job)
    coordinator.settle(job, intent_for(job, status="success"),
                       lambda item, deadline: {"transition_id": item.transition_id})
    assert not coordinator.cleanup_handoff_ready(ticket)
    assert not coordinator.cleanup_handoff_ready({**ticket, "ticket_id": "another-ticket"})
    durable_pending = threading.Event()
    durable_pending.set()
    cleanup_seen = threading.Event()
    storage = ModuleType("core.storage.operations.settlements")
    calls = []

    def run_cleanup_once(*, domain, deadline, permit_id=None, execution_id=None):
        if permit_id is None and execution_id is None:
            return None  # Domain scan has no original owned-item selection.
        assert coordinator.cleanup_handoff_ready(ticket)
        assert domain is job.settlement_domain
        assert (permit_id, execution_id) == (job.permit_id, job.execution_id)
        assert deadline > time.monotonic()
        calls.append("durable")
        cleanup_seen.set()

    def cleanup_blocks_permit(permit_id, execution_id, *, domain, deadline):
        return durable_pending.is_set()

    storage.run_cleanup_once = run_cleanup_once
    storage.cleanup_blocks_permit = cleanup_blocks_permit
    storage.mark_cleanup_handoff = lambda *args, **kwargs: {"handoff": "confirmed"}
    import core.storage.operations as storage_package
    coordinator.callback_exited(job)
    coordinator.request_release(job)
    with patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True):
        with patch.object(coordinator, "_release_execution", side_effect=lambda item, reason, deadline: calls.append("permit") or setattr(item, "released", True) or True):
            coordinator.start_runtime()
            assert cleanup_seen.wait(1)
            assert coordinator.active_counts()["resource_pending"] == 1
            assert not job.released
            durable_pending.clear()
            assert coordinator.drain_runtime(time.monotonic() + 1)
    assert calls[-1] == "permit"


def test_final_lease_thread_must_really_exit_before_permit_can_release(registry, monkeypatch):
    from core.storage import postgres
    import core.storage.operations as storage_package

    def forbidden_checkout(*args, **kwargs):
        raise AssertionError("租约线程离线用例禁止真实数据库连接")

    storage = ModuleType("core.storage.operations.settlements")
    storage.mark_cleanup_handoff = lambda *args, **kwargs: {"handoff": "confirmed"}
    storage.cleanup_blocks_permit = lambda *args, **kwargs: False
    storage.run_cleanup_once = lambda **kwargs: None
    monkeypatch.setitem(sys.modules, "core.storage.operations.settlements", storage)
    monkeypatch.setattr(storage_package, "settlements", storage, raising=False)
    monkeypatch.setattr(postgres, "connect", forbidden_checkout)
    monkeypatch.setattr(coordinator, "_scan_domains", lambda: None)
    job = execution("lease-thread")
    job.settlement_domain = domain_for("lease-thread")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    finish_thread = threading.Event()
    thread = threading.Thread(target=lambda: finish_thread.wait(3))
    thread.start()

    def release_original(found, reason, deadline):
        assert found is job and not thread.is_alive()
        found.released = True

    monkeypatch.setattr(coordinator, "_release_execution", release_original)

    class Lease:
        def __init__(self):
            self._state = "held"
            self._heartbeat_thread = thread

        def mark_release_confirmed(self, receipt=None):
            self._state = "release_confirmed"
            return True

    try:
        coordinator.register_lease(job, Lease())
        coordinator.settle(job, intent_for(job, status="success"),
                           lambda item, deadline: {"transition_id": item.transition_id})
        coordinator.callback_exited(job)
        coordinator.request_release(job)
        assert coordinator.start_runtime()
        deadline = time.monotonic() + .02
        assert not coordinator.drain_runtime(deadline)
        assert not coordinator.release_eligible(job)
        assert not job.released
        assert coordinator.end_shutdown(deadline)
        finish_thread.set()
        thread.join(1)
        assert not thread.is_alive()
        assert coordinator.drain_runtime(time.monotonic() + 1)
        assert job.released
    finally:
        finish_thread.set()
        thread.join(1)
        coordinator.stop_runtime(time.monotonic() + 1)
        coordinator._THREAD.join(1)
        assert not coordinator._THREAD.is_alive()


def test_mismatched_authoritative_receipt_is_a_conflict_and_preserves_intent(registry):
    job = execution("wrong-receipt")
    coordinator.register_execution(job, {"permit_id": job.permit_id, "execution_id": job.execution_id})
    intent = intent_for(job, status="success")
    with pytest.raises(OperationSettlementConflict):
        coordinator.settle(job, intent, lambda item, deadline: {"transition_id": "other-transition"})
    assert coordinator.responsibility(job).intent is intent
    assert coordinator.responsibility(job).receipt is None
