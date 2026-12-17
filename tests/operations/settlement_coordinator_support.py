"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations
import time
import hashlib
import json
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from core.operations import settlement as coordinator
from core.operations.settlement_contracts import SettlementDomain, seal_intent


def execution(name):
    return SimpleNamespace(permit_id=f"p-{name}", execution_id=f"e-{name}", released=False)


def intent_for(execution, **payload):
    return seal_intent(kind="terminal",
                       origin={"permit_id": execution.permit_id, "execution_id": execution.execution_id},
                       payload=payload, transition_id=execution.execution_id)


def domain_for(name):
    url = f"postgresql://{name}.invalid/not-contacted"
    operation_schema = f"test_{name}"
    permit_schema = f"permit_{name}"
    domain_id = hashlib.sha256(json.dumps(
        [url, operation_schema, permit_schema], ensure_ascii=True, separators=(",", ":")
    ).encode()).hexdigest()
    return SettlementDomain(url, operation_schema, permit_schema, domain_id)


@pytest.fixture
def registry():
    # Swap process-global ownership only while no test carrier is running.
    previous_thread = coordinator._THREAD
    assert previous_thread is None or not previous_thread.is_alive()
    assert all(value == 0 for value in coordinator.active_counts().values()), coordinator.runtime_status()
    assert not coordinator._EXPECTED and not coordinator._SCAN_BLOCKED
    assert coordinator._RESERVATIONS == coordinator._SCAN_INFLIGHT == 0
    assert coordinator._RESERVATION.get() is None
    with ExitStack() as outer:
        # stop_runtime also installs a deadline on an idle Thread=None runtime.
        # Capture every lifecycle/error global it may mutate before calling it.
        for name in ("_DEADLINE", "_STOP", "_STARTED", "_STOP_WITH_PENDING",
                     "_REGISTRY_ERROR", "_CARRIER_ERROR"):
            outer.enter_context(patch.object(coordinator, name, getattr(coordinator, name)))
        assert coordinator.stop_runtime(time.monotonic() + 1)
        with ExitStack() as isolated:
            for name, value in (
                ("_REGISTRY", {}), ("_EXPECTED", set()), ("_REGISTRY_ERROR", ""),
                ("_CARRIER_ERROR", ""), ("_DOMAINS", {}), ("_DEADLINE", None),
                ("_THREAD", None), ("_STARTED", False), ("_STOP", False),
                ("_CLEANUP_POOL", None), ("_CLEANUP_FUTURES", {}), ("_CLEANUP_STOPPING", False),
                ("_HANDOFF_BATCH_STATE", None),
                ("_STOP_WITH_PENDING", False), ("_ADMISSION", None),
                ("_SCAN_NEXT", {}), ("_SCAN_FAILURES", {}), ("_SCAN_ERROR", ""),
                ("_SCAN_BLOCKED", {}), ("_SCAN_INFLIGHT", 0), ("_RESERVATIONS", 0),
            ):
                isolated.enter_context(patch.object(coordinator, name, value))
            yield
            # Pending fixtures deliberately have no real permit repository. Remove
            # their isolated ownership only after ensuring no carrier is in I/O.
            worker = coordinator._THREAD
            assert worker is None or not worker.is_alive() or not any(
                row.inflight for row in coordinator._REGISTRY.values())
            assert not coordinator._CLEANUP_FUTURES, "结算工作线程仍持有原责任"
            coordinator._REGISTRY.clear()
            coordinator._EXPECTED.clear()
            coordinator._REGISTRY_ERROR = ""
            coordinator.stop_runtime(time.monotonic() + 1)
            if worker is not None:
                worker.join(1)
                assert not worker.is_alive()
