"""结算放行只通知持久派发线程，唤醒后仍由运行门禁决定能否认领。"""

from threading import Event, Thread
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import operation_run_dispatcher as dispatcher
from core.operations import settlement_admission, task_gateway
from core.runtime import execution_access
from core.runtime.context import AdmissionGate


@pytest.fixture
def owner(monkeypatch):
    gate = AdmissionGate()
    gate.unblock("startup")
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_WAKE", Event())
    return SimpleNamespace(
        _ADMISSION=gate, _THREAD=None, _EXPECTED=set(), _RESERVATIONS=0, _MAX_RESPONSIBILITIES=4,
        _check_carrier_health=lambda: True, _overdue_operation=lambda: False, _blocking_scans=lambda: 0,
        _pending_tails=Mock(return_value=[]), _scope_is_proven=Mock(return_value=False),
    )


@pytest.mark.parametrize("scoped", [False, True])
def test_wake_once_per_relaxation_preserves_heartbeat_subscription(owner, scoped):
    gate = owner._ADMISSION
    wake = dispatcher._RUN_DISPATCH_WAKE
    owner._pending_tails.return_value = [object()]
    settlement_admission._update_admission(owner)
    assert "settlement" in gate.reasons()
    heartbeat = Mock()
    gate.notify_once_when_unblocked("settlement", heartbeat)
    settlement_admission._update_admission(owner)
    assert not wake.is_set()
    heartbeat.assert_not_called()

    if scoped:
        owner._scope_is_proven.return_value = True
        settlement_admission._update_admission(owner)
        assert gate.reasons() == ("settlement_scope",)
        assert wake.is_set()
        wake.clear()
        settlement_admission._update_admission(owner)
        assert not wake.is_set()

    owner._pending_tails.return_value = []
    settlement_admission._update_admission(owner)
    heartbeat.assert_called_once_with()
    assert gate.is_open()
    assert wake.is_set()
    wake.clear()
    settlement_admission._update_admission(owner)
    assert not wake.is_set()


@pytest.mark.parametrize("reason", ["draining", "owner_lost", "startup", "owner_probe_paused"])
def test_other_blocker_suppresses_dispatch_wake(owner, reason):
    gate = owner._ADMISSION
    gate.block("settlement")
    gate.block(reason)
    settlement_admission._update_admission(owner)
    assert gate.reasons() == (reason,)
    assert not dispatcher._RUN_DISPATCH_WAKE.is_set()


def test_dispatch_rechecks_gate_after_recovery_signal(owner, monkeypatch):
    gate = owner._ADMISSION
    gate.block("settlement")
    settlement_admission._update_admission(owner)
    assert dispatcher._RUN_DISPATCH_WAKE.is_set()
    # 通知已发出，但派发线程处理前又收到排空指令。
    gate.block("draining")
    monkeypatch.setattr(execution_access, "scoped_claim_allowed", gate.is_open)
    snapshot = Mock()
    monkeypatch.setattr(task_gateway, "_run_handler_snapshot", snapshot)
    assert dispatcher.dispatch_registered_once() == 0
    snapshot.assert_not_called()


def test_sleeping_dispatcher_resumes_before_poll_timeout(owner, monkeypatch):
    gate = owner._ADMISSION
    gate.block("settlement")
    sleeping, stop, resumed = Event(), Event(), Event()

    class WakeSignal(Event):
        def wait(self, timeout=None):
            sleeping.set()
            return super().wait(timeout)

    wake = WakeSignal()
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_STOP", stop)
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_WAKE", wake)
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_INTERVAL_SECONDS", 30)
    monkeypatch.setattr(execution_access, "scoped_claim_allowed", gate.is_open)
    monkeypatch.setattr(execution_access, "execution_allowed", lambda: False)
    monkeypatch.setattr(task_gateway, "dispatch_registered_once", lambda: resumed.set() if gate.is_open() else 0)
    thread = Thread(target=dispatcher._run_dispatch_loop, daemon=True)
    thread.start()
    try:
        assert sleeping.wait(2)
        assert not resumed.is_set()
        settlement_admission._update_admission(owner)
        assert resumed.wait(2)
    finally:
        stop.set()
        wake.set()
        thread.join(2)
    assert not thread.is_alive()


@pytest.mark.parametrize("draining", [False, True])
def test_releasing_one_of_two_scoped_permits_wakes_only_when_allowed(owner, draining):
    gate = owner._ADMISSION
    owner._scope_is_proven.return_value = True
    owner._pending_tails.return_value = [object(), object()]
    settlement_admission._update_admission(owner)
    assert gate.reasons() == ("settlement_scope",)
    if draining:
        gate.block("draining")
    wake = dispatcher._RUN_DISPATCH_WAKE
    wake.clear()
    owner._pending_tails.return_value.pop()
    settlement_admission._update_admission(owner, permit_released=True)
    assert wake.is_set() is not draining
    wake.clear()
    settlement_admission._update_admission(owner)
    assert not wake.is_set()
