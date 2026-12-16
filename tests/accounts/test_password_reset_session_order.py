"""普通改密建立新事务；登录要求重置保留预检前恢复材料的顺序。"""
from unittest.mock import Mock

import pytest

from core.accounts.password_setup import reset, reset_session
from core.auth.protocol import login_steps, session_state_steps
from tests.accounts.password_reset_session_order_support import (
    AUTH, TransactionSession, cached_context, configure_transaction_preflight, reset_state,
)
from tests.auth.protocol_session_initializer_support import control_signal, no_external_io


@pytest.mark.parametrize("prime_login", [False, True])
def test_cached_transaction_a_is_restored_before_new_authorize_transaction_b(monkeypatch, prime_login):
    session = TransactionSession()
    configure_transaction_preflight(monkeypatch, session)
    prime = Mock()
    monkeypatch.setattr(reset, "_prime_login_required_reset", prime)
    state = reset_state(prime_login=prime_login)

    assert reset_session.prepare_reset_session(state) is None
    reset._send_reset_otp(state.session)

    assert session.events == [("warm", "transaction-A" if prime_login else None), "signin-B", "/authorize", "/reset-password", "send-otp"]
    assert session.transaction() == "transaction-B"
    assert "auth-transaction=transaction-B" in session.request_cookie(AUTH + "/api/accounts/password/send-otp")
    assert prime.call_count == int(prime_login)
    assert state.session is session if prime_login else state.session._base_session is session
    state.checkpoint.assert_called_once()


def test_synthetic_server_detects_old_post_signin_restore_as_invalid_state(monkeypatch):
    session = TransactionSession()
    configure_transaction_preflight(monkeypatch, session)
    current, authorize = login_steps._network_preflight_with_retry("synthetic@example.test", session.proxy)
    session_state_steps._restore_cookies(current, cached_context())
    current.get(authorize)

    with pytest.raises(reset.ProtocolPasswordResetError) as caught:
        reset._send_reset_otp(current)

    assert caught.value.cause_code == "invalid_state"
    assert session.events[-1] == "send-otp"


@pytest.mark.parametrize("prime_login", [False, True])
def test_reset_page_referer_follows_actual_authorize_landing(monkeypatch, prime_login):
    session = TransactionSession()
    monkeypatch.setattr(
        reset,
        "_network_preflight_with_retry",
        Mock(return_value=(session, AUTH + "/authorize?state=transaction-B")),
    )
    monkeypatch.setattr(reset, "_prime_login_required_reset", Mock())
    state = reset_state(cached={}, prime_login=prime_login)

    assert reset_session.prepare_reset_session(state) is None

    expected = AUTH + "/log-in/password" if prime_login else AUTH + "/"
    assert session.navigate_headers[-1]["referer"] == expected
    detail = state.note.call_args.kwargs
    assert detail["jar_initialized"] is False
    assert detail["jar_source"] == "none"


@pytest.mark.parametrize("cleanup_value_error", [False, True])
def test_malformed_cookie_validation_does_not_trigger_plain_identity_fallback(monkeypatch, cleanup_value_error):
    session = TransactionSession()
    create = configure_transaction_preflight(monkeypatch, session)
    source = cached_context()
    source["cookies"][0]["host_only"] = "invalid-boolean"
    state = reset_state(cached=source, prime_login=True)
    if cleanup_value_error:
        session.session.close.side_effect = ValueError("synthetic reset cleanup validation")

    with pytest.raises(reset.ProtocolPasswordResetError) as caught:
        reset_session.prepare_reset_session(state)

    assert caught.value.code == "password_reset_session_invalid"
    assert caught.value.cause_code == "cached_session_invalid"
    create.assert_called_once()
    session.session.close.assert_called_once()
    assert session.events == []


@pytest.mark.parametrize("kind", ["cancelled", "cancellation", "lease_lost", "pending", "conflict", "fenced", "cleanup"])
def test_wrapped_restore_control_keeps_original_and_does_not_retry_identity(monkeypatch, kind):
    session = TransactionSession()
    create = configure_transaction_preflight(monkeypatch, session)
    primary = control_signal(kind)
    wrapped = ValueError("synthetic malformed cookie wrapper")
    wrapped.__cause__ = primary
    monkeypatch.setattr(session_state_steps, "_restore_cookies", Mock(side_effect=wrapped))

    with pytest.raises(type(primary)) as caught:
        reset_session.prepare_reset_session(reset_state(prime_login=True))

    assert caught.value is primary
    create.assert_called_once()
    session.session.close.assert_called_once()
    assert session.events == []


@pytest.mark.parametrize("prime_login", [False, True])
def test_identity_compatibility_retry_keeps_same_initializer(monkeypatch, prime_login):
    session = TransactionSession()
    configure_transaction_preflight(monkeypatch, session)
    calls = []

    def preflight(*args, **kwargs):
        calls.append(kwargs)
        if len(calls) == 1:
            raise ValueError("synthetic identity incompatible")
        return login_steps._network_preflight_with_retry(*args, **kwargs)

    monkeypatch.setattr(reset, "_network_preflight_with_retry", preflight)
    state = reset_state(prime_login=prime_login)
    monkeypatch.setattr(reset, "_prime_login_required_reset", Mock())

    reset_session.prepare_reset_session(state)
    reset._send_reset_otp(state.session)

    assert len(calls) == 2
    assert "identity" in calls[0] and "identity" not in calls[1]
    assert callable(calls[0].get("session_initializer")) is prime_login
    assert calls[0]["session_initializer"] is calls[1]["session_initializer"]


def test_strict_replay_does_not_restore_old_cookies_or_use_ordinary_initializer(monkeypatch):
    from core.accounts import device_replay

    session = TransactionSession()
    source = cached_context()
    source["cookies"][0]["value"] = "transaction-B"
    session_state_steps._restore_cookies(session, source)
    ordinary = Mock(side_effect=AssertionError("严格重放不得进入普通预检"))
    monkeypatch.setattr(reset, "_network_preflight_with_retry", ordinary)
    replay = Mock(return_value=(session, AUTH + "/authorize?state=transaction-B"))
    monkeypatch.setattr(device_replay, "preflight_replayed_session", replay)
    restore = Mock(side_effect=AssertionError("严格重放不得恢复旧 Cookie"))
    monkeypatch.setattr(session_state_steps, "_restore_cookies", restore)
    state = reset_state(snapshot={"driver": "protocol"})

    reset_session.prepare_reset_session(state)
    reset._send_reset_otp(state.session)

    ordinary.assert_not_called()
    restore.assert_not_called()
    replay.assert_called_once()
