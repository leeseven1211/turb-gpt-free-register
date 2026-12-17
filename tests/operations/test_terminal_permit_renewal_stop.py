"""原调用者终态提交前非阻塞停止自身心跳，真实在途演员仍须退出。"""
from threading import Event, Thread
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.operations import permit_lifecycle, settlement, settlement_transitions, terminal_submit_batch
from core.operations.native_terminal_submit import NativeTerminalSubmit
from core.operations.settlement_contracts import OperationSettlementPending
from tests.operations.settlement_coordinator_support import registry
from tests.operations.test_permit_handoff import handoff


@pytest.fixture
def terminal_renewal(handoff, monkeypatch):
    execution, item, release, clear = handoff
    execution.claimed_run["batch_id"] = 5
    item._submit = NativeTerminalSubmit.for_execution(execution, domain=execution.settlement_domain)
    item.callback_exited = item.release_requested = item._release_inflight = item._handoff_release_inflight = False
    item.callback_active = item.inflight = True
    item._receipt = None
    stop, entered, leave = Event(), Event(), Event()
    calls = []

    def heartbeat_inflight():
        calls.append("heartbeat")
        entered.set()
        leave.wait(2)

    thread = Thread(target=heartbeat_inflight)
    handle = permit_lifecycle._PermitRenewal(execution, stop, thread)
    execution._permit_renewal = handle
    cleanup = settlement._Cleanup(handle, f"permit_heartbeat:{execution.permit_id}", True, False)
    item._cleanups.append(cleanup)
    monkeypatch.setattr(permit_lifecycle, "_PERMIT_RENEWALS", {handle.identity: handle})
    token = permit_lifecycle._CURRENT.set(execution)
    handle.start()
    assert entered.wait(1)
    try:
        yield SimpleNamespace(execution=execution, item=item, handle=handle, cleanup=cleanup,
            release=release, clear=clear, leave=leave, calls=calls)
    finally:
        leave.set()
        thread.join(1)
        assert handle.release()
        assert not permit_lifecycle._PERMIT_RENEWALS
        permit_lifecycle._CURRENT.reset(token)


def test_inflight_heartbeat_does_not_delay_terminal_or_fake_actor_exit(terminal_renewal, monkeypatch):
    case = terminal_renewal
    expected = set(settlement._EXPECTED)
    original = case.item.intent
    release_handle = case.handle.release

    def stop_without_owner_locks():
        acquired = []
        def check_locks():
            for lock in (settlement._LOCK, permit_lifecycle._RELEASE_LOCK):
                locked = lock.acquire(timeout=.2)
                acquired.append(locked)
                if locked:
                    lock.release()
        probe = Thread(target=check_locks)
        probe.start()
        probe.join(1)
        assert acquired == [True, True]
        return release_handle()

    def submit(owner, item, *, deadline):
        assert case.handle.stop.is_set() and case.handle.thread.is_alive()
        assert not case.handle.release_confirmed and not settlement._cleanup_confirmed(case.cleanup)
        assert permit_lifecycle._PERMIT_RENEWALS[case.handle.identity] is case.handle
        return {"transition_id": original.transition_id, "request_digest": original.request_digest}

    monkeypatch.setattr(terminal_submit_batch, "submit", submit)
    with monkeypatch.context() as mutation:
        mutation.setattr(case.handle, "release", stop_without_owner_locks)
        receipt = settlement_transitions._submit_once(settlement, case.item)
    assert receipt["transition_id"] == original.transition_id
    assert case.item.intent is original and not case.item.inflight
    assert case.item.callback_active and not case.item.callback_exited and not case.item.release_requested
    assert not case.execution.released and settlement._EXPECTED == expected
    assert case.cleanup in case.item._cleanups and case.calls == ["heartbeat"]
    case.release.assert_not_called()
    case.clear.assert_not_called()
    case.leave.set()
    case.handle.thread.join(1)
    assert case.handle.release()
    assert settlement._cleanup_confirmed(case.cleanup)
    assert case.calls == ["heartbeat"] and settlement._EXPECTED == expected
    assert not case.execution.released


@pytest.mark.parametrize("mismatch", ["caller", "submit", "identity", "cleanup", "before", "registration", "exited"])
def test_missing_exact_caller_or_renewal_proof_keeps_old_terminal_path(terminal_renewal, monkeypatch, mismatch):
    case = terminal_renewal
    with monkeypatch.context() as mutation:
        if mismatch == "caller":
            mutation.setattr("core.operations.concurrency.current_execution", lambda: None)
        elif mismatch == "submit":
            mutation.setattr(case.item, "_submit", lambda *args: None)
        elif mismatch == "identity":
            mutation.setattr(case.handle, "identity", ("other", *case.handle.identity[1:]))
        elif mismatch == "cleanup":
            mutation.setattr(case.cleanup, "key", "other")
        elif mismatch == "before":
            mutation.setattr(case.cleanup, "before_transition", True)
        elif mismatch == "registration":
            mutation.setattr(permit_lifecycle, "_PERMIT_RENEWALS", {})
        else:
            mutation.setattr(case.item, "callback_exited", True)
        settlement_transitions._stop_terminal_renewal(settlement, case.item)
        assert not case.handle.stop.is_set() and not case.handle.release_confirmed
    case.release.assert_not_called()


@pytest.mark.parametrize("error", [OSError("模拟停止失败"), KeyboardInterrupt(), SystemExit(1)])
def test_stop_error_preserves_original_terminal_and_control_semantics(terminal_renewal, monkeypatch, error):
    case = terminal_renewal
    original = case.item.intent
    terminal = Mock(return_value={"transition_id": original.transition_id, "request_digest": original.request_digest})
    monkeypatch.setattr(terminal_submit_batch, "submit", terminal)
    with monkeypatch.context() as mutation:
        mutation.setattr(case.handle, "release", Mock(side_effect=error))
        if isinstance(error, Exception):
            assert settlement_transitions._submit_once(settlement, case.item)["transition_id"] == original.transition_id
            terminal.assert_called_once()
        else:
            with pytest.raises(type(error)):
                settlement_transitions._submit_once(settlement, case.item)
            terminal.assert_not_called()
    assert case.item.intent is original and not case.execution.released
    assert case.cleanup in case.item._cleanups and not case.handle.release_confirmed
    assert settlement._key(case.execution) in settlement._EXPECTED
    assert not case.item.inflight


def test_terminal_unknown_after_stop_keeps_permit_and_does_not_restart_renewal(terminal_renewal, monkeypatch):
    case = terminal_renewal
    original = case.item.intent
    monkeypatch.setattr(terminal_submit_batch, "submit", Mock(side_effect=OSError("模拟提交应答未知")))
    with pytest.raises(OperationSettlementPending):
        settlement_transitions._submit_once(settlement, case.item)
    assert case.handle.stop.is_set() and case.handle.thread.is_alive() and not case.handle.release_confirmed
    assert case.item.intent is original and case.item._receipt is None and not case.item.inflight
    assert case.cleanup in case.item._cleanups and not case.execution.released
    assert settlement._key(case.execution) in settlement._EXPECTED
    assert case.calls == ["heartbeat"]
    case.release.assert_not_called()
