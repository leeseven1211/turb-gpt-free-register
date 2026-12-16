"""新建登录会话的本地初始化必须先于全部网络认证步骤。"""
from unittest.mock import Mock

import pytest

from core.auth.protocol import login_steps
from tests.auth.protocol_session_initializer_support import (
    EMAIL, ROUTE, configure_preflight, control_signal, fake_session, no_external_io,
)


def test_initializer_runs_before_warmup_csrf_and_signin_on_every_network_attempt(monkeypatch):
    first, second, events = fake_session(), fake_session(), []
    create = configure_preflight(monkeypatch, [first, second], events)
    initializer = Mock(side_effect=lambda session: events.append((session, "initialize")))
    network_error = RuntimeError("synthetic proxy failure")

    def warm(session):
        events.append((session, "warm"))
        if session is first:
            raise network_error

    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", warm)
    observer = Mock()
    session, authorize = login_steps._network_preflight_with_retry(
        EMAIL, ROUTE, session_initializer=initializer, on_preflight_failure=observer,
    )

    assert (session, authorize) == (second, "authorize")
    assert events == [(first, "initialize"), (first, "warm"), (second, "initialize"),
                      (second, "warm"), (second, "csrf"), (second, "probe"), (second, "signin")]
    assert create.call_count == initializer.call_count == 2
    observer.assert_called_once_with(network_error)
    first.session.close.assert_called_once()
    second.session.close.assert_not_called()


@pytest.mark.parametrize("primary_kind", ["value", "runtime", "cancelled", "cancellation", "lease_lost",
                                         "pending", "conflict", "fenced", "cleanup"])
@pytest.mark.parametrize("cleanup_kind", [None, "value", "runtime", "pending", "lease_lost"])
def test_initializer_failure_keeps_existing_cleanup_control_priority_without_network_retry(
    monkeypatch, primary_kind, cleanup_kind,
):
    session, events = fake_session(), []
    create = configure_preflight(monkeypatch, [session], events)
    primary = (ValueError("synthetic reset cookie validation") if primary_kind == "value"
               else RuntimeError("synthetic reset initialization") if primary_kind == "runtime"
               else control_signal(primary_kind))
    cleanup = None
    if cleanup_kind:
        cleanup = (ValueError("synthetic reset cleanup") if cleanup_kind == "value"
                   else RuntimeError("synthetic cleanup") if cleanup_kind == "runtime"
                   else control_signal(cleanup_kind))
        session.session.close.side_effect = cleanup
    cleanup_controls = cleanup_kind in {"pending", "lease_lost"}
    primary_controls = primary_kind not in {"value", "runtime"}
    expected = primary if primary_controls or not cleanup_controls else cleanup
    initializer, observer = Mock(side_effect=primary), Mock()
    retry = Mock(return_value=True)
    monkeypatch.setattr(login_steps, "_is_retryable_network_error", retry)

    with pytest.raises(type(expected)) as caught:
        login_steps._network_preflight_with_retry(
            EMAIL, ROUTE, session_initializer=initializer, on_preflight_failure=observer,
        )

    assert caught.value is expected
    create.assert_called_once()
    initializer.assert_called_once_with(session)
    session.session.close.assert_called_once()
    observer.assert_not_called()
    retry.assert_not_called()
    login_steps.time.sleep.assert_not_called()
    assert events == []


def test_default_initializer_keeps_existing_login_sequence(monkeypatch):
    session, events = fake_session(), []
    configure_preflight(monkeypatch, [session], events)

    actual, _ = login_steps._network_preflight_with_retry(EMAIL, ROUTE)

    assert actual is session
    assert events == [(session, step) for step in ("warm", "csrf", "probe", "signin")]


@pytest.mark.parametrize("kind", ["cancelled", "cancellation", "lease_lost", "pending", "conflict", "fenced", "cleanup"])
def test_wrapped_initializer_control_survives_cleanup_control(monkeypatch, kind):
    session, events = fake_session(), []
    create = configure_preflight(monkeypatch, [session], events)
    primary = control_signal(kind)
    wrapped = RuntimeError("synthetic initializer wrapper")
    wrapped.__cause__ = primary
    session.session.close.side_effect = control_signal("conflict")
    observer = Mock()

    with pytest.raises(type(primary)) as caught:
        login_steps._network_preflight_with_retry(
            EMAIL, ROUTE, session_initializer=Mock(side_effect=wrapped), on_preflight_failure=observer,
        )

    assert caught.value is primary
    create.assert_called_once()
    session.session.close.assert_called_once()
    observer.assert_not_called()
    assert events == []
