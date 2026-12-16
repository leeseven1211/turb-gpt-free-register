"""严格候选认证透传被包装的结算控制，清理不覆盖主因。"""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.auth.protocol.auth_steps import ProtocolAuthError
from core.operations import task_gateway
from core.operations.operation_context_settlement import OperationResourceCleanupPending


def _control(kind):
    if kind == "cleanup":
        return OperationResourceCleanupPending(cleanup=lambda: None, resource_identity="fixture-resource")
    return {
        "pending": task_gateway.OperationSettlementPending,
        "conflict": task_gateway.OperationSettlementConflict,
        "fenced": task_gateway.OperationSettlementFenced,
    }[kind]("fixture-control")


@pytest.mark.parametrize("kind", ["pending", "conflict", "fenced", "cleanup"])
@pytest.mark.parametrize("close_fails", [False, True])
def test_wrapped_settlement_keeps_same_control_and_always_attempts_close(monkeypatch, kind, close_fails):
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import refresh

    original = _control(kind)
    wrapped = ProtocolAuthError("password_sentinel_failed")
    wrapped.__cause__ = original
    close = Mock(side_effect=RuntimeError("fixture-close") if close_fails else None)
    session = SimpleNamespace(close=close)
    monkeypatch.setattr(replay_auth, "preflight_replayed_session", lambda *_a, **_k: (session, "authorize"))
    monkeypatch.setattr(refresh, "_authenticate", Mock(side_effect=wrapped))
    with pytest.raises(type(original)) as caught:
        replay_auth.authenticate_replayed_password(
            "replay@example.test", "candidate", account={"email": "replay@example.test"},
            snapshot={}, proxy="fixture-route",
        )
    assert caught.value is original
    close.assert_called_once_with()


def test_direct_control_keeps_main_error_if_close_raises_base_exception(monkeypatch):
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import refresh

    original = task_gateway.OperationSettlementFenced("fixture-control")
    close = Mock(side_effect=KeyboardInterrupt("fixture-close"))
    monkeypatch.setattr(replay_auth, "preflight_replayed_session",
                        lambda *_a, **_k: (SimpleNamespace(close=close), "authorize"))
    monkeypatch.setattr(refresh, "_authenticate", Mock(side_effect=original))
    with pytest.raises(task_gateway.OperationSettlementFenced) as caught:
        replay_auth.authenticate_replayed_password(
            "replay@example.test", "candidate", account={"email": "replay@example.test"},
            snapshot={}, proxy="fixture-route",
        )
    assert caught.value is original
    close.assert_called_once_with()


def test_close_failure_without_main_error_remains_visible(monkeypatch):
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import refresh

    original = RuntimeError("fixture-close")
    close = Mock(side_effect=original)
    error = ProtocolAuthError("password_rejected")
    monkeypatch.setattr(replay_auth, "preflight_replayed_session",
                        lambda *_a, **_k: (SimpleNamespace(close=close), "authorize"))
    monkeypatch.setattr(refresh, "_authenticate", Mock(side_effect=error))
    with pytest.raises(RuntimeError) as caught:
        replay_auth.authenticate_replayed_password(
            "replay@example.test", "candidate", account={"email": "replay@example.test"},
            snapshot={}, proxy="fixture-route",
        )
    assert caught.value is original
    close.assert_called_once_with()


def test_stage_timeout_still_escapes_without_at_recovery_scope():
    from core.accounts.device_replay.authentication import _reraise_control
    from core.auth.state_machine import StageTimeout

    original = StageTimeout("fixture-stage")
    wrapped = ProtocolAuthError("password_sentinel_failed")
    wrapped.__cause__ = original
    with pytest.raises(StageTimeout) as caught:
        _reraise_control(wrapped)
    assert caught.value is original


def test_preflight_keeps_control_when_closing_original_session_fails(monkeypatch):
    from core.accounts.device_replay import session as replay_session
    from core.auth.protocol import login_steps

    original = task_gateway.OperationSettlementPending("fixture-control")
    close = Mock(side_effect=RuntimeError("fixture-close"))
    session = SimpleNamespace(_check=lambda: None, close=close)
    monkeypatch.setattr(replay_session, "open_replayed_session", lambda *_a, **_k: session)
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", Mock(side_effect=original))
    with pytest.raises(task_gateway.OperationSettlementPending) as caught:
        replay_session.preflight_replayed_session(
            "replay@example.test", "fixture-route", {}, account={"email": "replay@example.test"},
        )
    assert caught.value is original
    close.assert_called_once_with()
