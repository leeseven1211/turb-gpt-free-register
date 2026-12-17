"""减法仍保留旧批次即时投影，以及关闭准入后的恢复活性。"""
from unittest.mock import Mock, patch
from tests.storage_support.runtime_finish_projection import finish_projection_calls


def test_legacy_batch_inside_settlement_connection_keeps_synchronous_projection():
    observed = finish_projection_calls(settlement=True)
    assert observed["result"]["status"] == "success"
    assert observed["refresh"] == 1
    assert observed["log"] == observed["notify"] == 0


def test_ordinary_finish_preserves_synchronous_batch_projection_and_followups():
    observed = finish_projection_calls(settlement=False)
    assert observed["result"]["status"] == "success"
    assert observed["refresh"] == observed["log"] == observed["notify"] == 1


def test_dispatch_loop_resolves_pending_once_at_dispatch_entry(monkeypatch):
    from core.operations import managed_admission_recovery as recovery
    from core.operations import operation_run_dispatcher as dispatcher

    stop = Mock()
    stop.is_set.side_effect = [False, True]
    resolved = Mock()
    dispatched = Mock(return_value=0)
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_STOP", stop)
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_WAKE", Mock())
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_INTERVAL_SECONDS", 0)
    monkeypatch.setattr(recovery, "resolve_pending", resolved)
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda: False)
    monkeypatch.setattr("core.runtime.execution_access.execution_allowed", lambda: False)
    with patch("core.operations.task_gateway.dispatch_registered_once", dispatched):
        dispatcher._run_dispatch_loop()
    resolved.assert_not_called()
    dispatched.assert_called_once_with()


def test_closed_pending_gate_is_resolved_by_dispatch_entry_without_loop_duplication(monkeypatch):
    from core.operations import managed_admission_recovery as recovery
    from core.operations import operation_run_dispatcher as dispatcher, task_gateway

    stop = Mock()
    stop.is_set.side_effect = [False, True]
    state = {"open": False}
    def resolve():
        state["open"] = True
    resolved, snapshot = Mock(side_effect=resolve), Mock(return_value=({}, {}))
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_STOP", stop)
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_WAKE", Mock())
    monkeypatch.setattr(dispatcher, "_RUN_DISPATCH_INTERVAL_SECONDS", 0)
    monkeypatch.setattr(recovery, "resolve_pending", resolved)
    monkeypatch.setattr("core.runtime.execution_access.scoped_claim_allowed", lambda: state["open"])
    monkeypatch.setattr("core.runtime.execution_access.execution_allowed", lambda: False)
    monkeypatch.setattr(task_gateway, "_run_handler_snapshot", snapshot)
    monkeypatch.setattr(task_gateway, "dispatch_registered_once", dispatcher.dispatch_registered_once)
    dispatcher._run_dispatch_loop()
    resolved.assert_called_once_with()
    snapshot.assert_called_once_with()
