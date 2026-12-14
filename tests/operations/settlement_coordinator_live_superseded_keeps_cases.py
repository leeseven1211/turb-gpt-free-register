"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import threading
import time
from types import SimpleNamespace, ModuleType
import sys
from unittest.mock import patch
import pytest
from core.operations import settlement as coordinator
from core.operations.settlement_contracts import OperationSettlementFenced, OperationSettlementPending, seal_intent
from tests.operations.settlement_coordinator_support import (
    domain_for,
    execution,
    intent_for,
)


def test_live_superseded_keeps_original_intent_separate_from_authority_disposition(registry):
    job = execution("superseded")
    job.settlement_domain = domain_for("superseded")
    ticket = {"domain_id": job.settlement_domain.domain_id, "ticket_id": "original-ticket",
              "permit_id": job.permit_id, "execution_id": job.execution_id}
    coordinator.register_execution(job, ticket)
    coordinator.callback_started(job)
    original = seal_intent(kind="terminal", origin=ticket, payload={"status": "success"})
    local_actor_stopped = threading.Event()

    class Actor:
        before_transition = True

        def release(self, deadline=None):
            local_actor_stopped.set()
            return True

    class Lease:
        def __init__(self):
            self._state = "held"

        def mark_disposition_confirmed(self, disposition):
            assert disposition["original_intent_committed"] is False
            assert disposition["lease_disposition"] == "exact_original_token_absent"
            self._state = "release_confirmed"
            return True

    coordinator.register_lease(job, Lease())
    coordinator.register_cleanup(job, Actor(), key="actor", before_transition=True)
    with pytest.raises(OperationSettlementPending):
        coordinator.settle(job, original, lambda item, deadline: (_ for _ in ()).throw(OperationSettlementFenced("admin terminal")))
    coordinator.callback_exited(job)
    coordinator.request_release(job)
    storage = ModuleType("core.storage.operations.settlements")
    authority = {
        **ticket,
        "disposition_kind": "live_superseded", "original_intent_committed": False,
        "transition_id": original.transition_id, "request_digest": original.request_digest,
        "lease_disposition": "exact_original_token_absent",
        "result": {"status": "cancelled", "event_uuid": "authoritative-event",
                   "original_intent_committed": False, "resource_disposition": "no_blocking_resources"},
    }
    proofs = []

    def reconcile(item, *, domain, deadline):
        assert item is original
        assert local_actor_stopped.is_set()
        assert coordinator.superseded_handoff_ready(ticket)
        proofs.append(item)
        return authority

    storage.reconcile_superseded = reconcile
    storage.run_cleanup_once = lambda **kwargs: None
    storage.cleanup_blocks_permit = lambda *args, **kwargs: False
    import core.storage.operations as storage_package
    with patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True):
        with patch.object(coordinator, "_release_execution", side_effect=lambda item, reason, deadline: setattr(item, "released", True) or True):
            coordinator.start_runtime()
            assert coordinator.drain_runtime(time.monotonic() + 1), (coordinator.runtime_status(), proofs)
    state = coordinator.responsibility(job)
    assert state.intent is original
    assert state.receipt is None
    assert state.disposition["result"]["status"] == "cancelled"
    assert state.disposition["original_intent_committed"] is False
    assert proofs == [original]


def test_domain_scanner_keeps_durable_jobs_supervised_after_ticket_reclaimed(registry):
    domain = domain_for("durable")
    job = execution("released-nonblocking")
    job.settlement_domain = domain
    ticket = {"domain_id": domain.domain_id, "permit_id": job.permit_id, "execution_id": job.execution_id}
    coordinator.register_execution(job, ticket)
    coordinator.settle(job, intent_for(job, status="success"),
                       lambda item, deadline: {"transition_id": item.transition_id})
    coordinator.callback_exited(job)
    coordinator.request_release(job)
    handed = threading.Event()
    scanned_after_release = threading.Event()
    storage = ModuleType("core.storage.operations.settlements")

    def mark(ticket, *, domain, deadline):
        assert coordinator.cleanup_handoff_ready(ticket)
        handed.set()
        return {"handoff": "confirmed"}

    def scan(*, domain, deadline, permit_id=None, execution_id=None):
        if permit_id is None and job.released:
            assert handed.is_set()
            scanned_after_release.set()

    storage.mark_cleanup_handoff = mark
    storage.verify_domain = lambda value, **kwargs: True
    storage.run_cleanup_once = scan
    storage.cleanup_blocks_permit = lambda *args, **kwargs: False
    import core.storage.operations as storage_package
    with patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True):
        with patch.object(coordinator, "_release_execution", side_effect=lambda item, reason, deadline: setattr(item, "released", True) or True):
            coordinator.start_runtime(domain=domain)
            assert coordinator.drain_runtime(time.monotonic() + 1)
            other = execution("prune")
            coordinator.register_execution(other, {"permit_id": other.permit_id, "execution_id": other.execution_id})
            assert scanned_after_release.wait(1)
            assert all(item.execution is not job for item in coordinator._REGISTRY.values())


def test_owner_lost_prevents_foreign_domain_cleanup_scan(registry):
    class Gate:
        def reasons(self):
            return ("owner_lost",)

        def block(self, reason):
            pass

        def unblock(self, reason):
            pass

    domain = domain_for("startup")
    storage = ModuleType("core.storage.operations.settlements")
    foreign = threading.Event()
    storage.verify_domain = lambda value, **kwargs: True
    storage.run_cleanup_once = lambda **kwargs: foreign.set()
    import core.storage.operations as storage_package
    with patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True):
        coordinator.start_runtime(domain=domain, admission=Gate())
        assert not foreign.wait(.1)


def test_domain_version_is_verified_before_any_carrier_starts(registry):
    gate = SimpleNamespace(blocked=set())
    gate.block = gate.blocked.add
    gate.unblock = gate.blocked.discard
    domain = SimpleNamespace(domain_id="unsupported-version")
    storage = ModuleType("core.storage.operations.settlements")

    def verify(value, *, deadline):
        assert value is domain
        assert deadline > time.monotonic()
        raise OperationSettlementFenced("unsupported schema version")

    storage.verify_domain = verify
    import core.storage.operations as storage_package
    with patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True):
        with pytest.raises(OperationSettlementFenced):
            coordinator.start_runtime(domain=domain, admission=gate)
    assert "settlement_version" in gate.blocked
    assert coordinator.runtime_status()["alive"] is False


@pytest.mark.parametrize("boundary", ["stopped", "dead", "draining", "owner_lost"])
def test_blocked_domain_rearm_never_revives_or_clears_lifecycle_boundary(boundary):
    domain = domain_for("blocked_lifecycle")
    blocked = {domain.domain_id: "settlement_storage_permission_denied"}
    reasons = (boundary,) if boundary in ("draining", "owner_lost") else ()
    gate = SimpleNamespace(reasons=lambda: reasons)
    carrier = SimpleNamespace(is_alive=lambda: boundary != "dead")
    storage = ModuleType("core.storage.operations.settlements")
    storage.verify_domain = lambda *args, **kwargs: pytest.fail("lifecycle rejection must precede checkout")
    import core.storage.operations as storage_package
    with patch.object(coordinator, "_CARRIER_ERROR", ""), patch.object(
            coordinator, "_STARTED", False), patch.object(coordinator, "_STOP_WITH_PENDING", False), patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True), patch.object(
            coordinator, "_SCAN_BLOCKED", blocked), patch.object(
            coordinator, "_THREAD", carrier), patch.object(
            coordinator, "_STOP", boundary == "stopped"), patch.object(coordinator, "_ADMISSION", gate):
        assert coordinator.start_runtime(domain=domain) is False
        assert blocked == {domain.domain_id: "settlement_storage_permission_denied"}


def test_blocked_domain_rearm_rechecks_lifecycle_after_capability_probe():
    domain = domain_for("blocked_probe_race")
    blocked = {domain.domain_id: "settlement_storage_permission_denied"}
    gate = SimpleNamespace(reasons=lambda: ())
    carrier = SimpleNamespace(is_alive=lambda: True)
    storage = ModuleType("core.storage.operations.settlements")
    def verify(*args, **kwargs):
        coordinator._STOP = True
    storage.verify_domain = verify
    import core.storage.operations as storage_package
    with patch.object(coordinator, "_CARRIER_ERROR", ""), patch.object(
            coordinator, "_STARTED", False), patch.object(coordinator, "_STOP_WITH_PENDING", False), patch.dict(sys.modules, {"core.storage.operations.settlements": storage}), patch.object(
            storage_package, "settlements", storage, create=True), patch.object(
            coordinator, "_SCAN_BLOCKED", blocked), patch.object(
            coordinator, "_THREAD", carrier), patch.object(
            coordinator, "_STOP", False), patch.object(coordinator, "_ADMISSION", gate):
        assert coordinator.start_runtime(domain=domain) is False
        assert blocked == {domain.domain_id: "settlement_storage_permission_denied"}


def test_stop_remembers_unverified_scan_even_without_local_registry():
    with patch.object(coordinator, "_REGISTRY", {}), patch.object(
            coordinator, "_EXPECTED", set()), patch.object(coordinator, "_REGISTRY_ERROR", ""), patch.object(
            coordinator, "_SCAN_BLOCKED", {"blocked-domain": "settlement_storage_permission_denied"}), patch.object(
            coordinator, "_SCAN_INFLIGHT", 0), patch.object(coordinator, "_THREAD", None), patch.object(
            coordinator, "_DEADLINE", None), patch.object(coordinator, "_STOP", False), patch.object(
            coordinator, "_STOP_WITH_PENDING", False):
        assert coordinator.stop_runtime(time.monotonic()) is False
        assert coordinator._STOP_WITH_PENDING is True
