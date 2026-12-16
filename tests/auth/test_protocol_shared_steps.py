"""无版本登录步骤的离线回归；所有外部 I/O 均被阻断。"""
from contextlib import nullcontext
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.auth.protocol import auth_steps, login_steps, recent_login
from core.network.at_transport_recovery import AtRecoveryScope
from tests.storage_support.protocol_shared_steps import assert_no_database_io

EMAIL = "shared-step@example.test"
ROUTE = "http://synthetic-route.invalid:8080"


@pytest.fixture(autouse=True)
def no_external_io(monkeypatch):
    import socket
    import subprocess
    import requests
    from core.network import wreq_transport

    attempts = []

    def forbidden(*_args, **_kwargs):
        attempts.append(True)
        raise AssertionError("共享步骤测试禁止外部 I/O")

    for owner, name in (
        (socket, "create_connection"), (socket.socket, "connect"),
        (subprocess, "run"), (subprocess, "Popen"),
        (requests.sessions.Session, "request"), (wreq_transport.WreqHttpSession, "request"),
    ):
        monkeypatch.setattr(owner, name, forbidden)
    monkeypatch.setattr(login_steps, "wait_for_otp", forbidden)
    monkeypatch.setattr(login_steps, "mark_otp_failure", Mock())
    with assert_no_database_io():
        yield
    assert attempts == []


def fake_session(proxy=ROUTE):
    return SimpleNamespace(proxy=proxy, session=SimpleNamespace(close=Mock()))


def test_preflight_preserves_whole_identity_and_login_request_order(monkeypatch):
    identity = {"device_id": "synthetic-device", "browser_profile": {"screen_width": 1920}}
    before, events, session = deepcopy(identity), [], fake_session()
    create = Mock(return_value=session)
    monkeypatch.setattr(login_steps, "BrowserSession", create)
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", lambda _s: events.append("warm"))
    monkeypatch.setattr(login_steps, "get_csrf_token", lambda _s: events.append("csrf") or "csrf")
    monkeypatch.setattr(login_steps, "human_delay", lambda kind: events.append(kind))
    monkeypatch.setattr(login_steps, "probe_auth_session", lambda _s: events.append("probe"))
    monkeypatch.setattr(login_steps, "signin_openai", lambda *_a: events.append("signin") or "authorize")
    recorder = Mock()

    actual, authorize = login_steps._network_preflight_with_retry(
        EMAIL, ROUTE, identity=identity, context_recorder=recorder,
    )

    assert (actual, authorize) == (session, "authorize")
    assert events == ["warm", "csrf", "api", "probe", "signin"]
    create.assert_called_once_with(proxy=ROUTE, identity=identity)
    assert create.call_args.kwargs["identity"] is identity
    assert identity == before
    recorder.open_protocol_session.assert_called_once_with(session, route_attempt_no=1)
    session.session.close.assert_not_called()


@pytest.mark.parametrize("route,scoped", [("", False), (ROUTE, True)])
def test_direct_route_and_at_scope_never_repeat_failed_preflight(monkeypatch, route, scoped):
    session, error = fake_session(route), RuntimeError("synthetic proxy failure")
    create, supplier, sleeper = Mock(return_value=session), Mock(return_value=route), Mock()
    observer = Mock()
    monkeypatch.setattr(login_steps, "BrowserSession", create)
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", Mock(side_effect=error))
    monkeypatch.setattr(login_steps, "_is_retryable_network_error", lambda _e: True)
    monkeypatch.setattr(login_steps, "time", SimpleNamespace(sleep=sleeper))

    with AtRecoveryScope().activate() if scoped else nullcontext():
        with pytest.raises(RuntimeError) as caught:
            login_steps._network_preflight_with_retry(
                EMAIL, route, proxy_supplier=supplier, on_preflight_failure=observer,
            )

    assert caught.value is error
    assert create.call_count == 1
    supplier.assert_called_once_with(1)
    observer.assert_called_once_with(error)
    session.session.close.assert_called_once()
    sleeper.assert_not_called()


def test_retry_rotates_owned_route_without_changing_identity(monkeypatch):
    first, second = fake_session(), fake_session("http://second.invalid:8080")
    identity, error = {"device_id": "same-device"}, RuntimeError("synthetic proxy failure")
    create, supplier = Mock(side_effect=[first, second]), Mock(side_effect=[first.proxy, second.proxy])
    monkeypatch.setattr(login_steps, "BrowserSession", create)
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", Mock(side_effect=[error, None]))
    monkeypatch.setattr(login_steps, "_is_retryable_network_error", lambda _e: True)
    monkeypatch.setattr(login_steps, "get_csrf_token", lambda _s: "csrf")
    monkeypatch.setattr(login_steps, "human_delay", lambda _kind: None)
    monkeypatch.setattr(login_steps, "probe_auth_session", lambda _s: None)
    monkeypatch.setattr(login_steps, "signin_openai", lambda *_a: "authorize")
    monkeypatch.setattr(login_steps, "time", SimpleNamespace(sleep=Mock()))
    recorder = Mock()

    actual, _ = login_steps._network_preflight_with_retry(
        EMAIL, None, identity=identity, proxy_supplier=supplier, context_recorder=recorder,
    )

    assert actual is second
    assert [call.args for call in supplier.call_args_list] == [(1,), (2,)]
    assert all(call.kwargs["identity"] is identity for call in create.call_args_list)
    first.session.close.assert_called_once()
    second.session.close.assert_not_called()
    recorder.finish_session.assert_called_once_with(
        first, status="rotated", result_code="network_preflight_retry",
    )


def test_ordinary_otp_resend_keeps_source_and_original_post_send_window(monkeypatch):
    clock = {"now": 200.0}
    wait = Mock(side_effect=["synthetic-one", "synthetic-two"])
    validate = Mock(side_effect=[login_steps.EmailOtpInvalidError("synthetic invalid"), {"ok": True}])
    monkeypatch.setattr(login_steps, "wait_for_otp", wait)
    monkeypatch.setattr(login_steps, "validate_email_otp", validate)
    monkeypatch.setattr(login_steps, "send_email_otp", lambda _s: clock.update(now=222.0))
    monkeypatch.setattr(login_steps, "time", SimpleNamespace(time=lambda: clock["now"], sleep=Mock()))

    result = login_steps._validate_with_retry(
        object(), EMAIL, 100.0, max_otp_attempts=2, email_source="email_butler",
    )

    assert result == {"ok": True}
    assert [call.kwargs["after_ts"] for call in wait.call_args_list] == [100.0, 222.0]
    assert all(call.kwargs["email_source"] == "email_butler" for call in wait.call_args_list)
    assert all(call.kwargs["force_service"] is True for call in wait.call_args_list)
    assert validate.call_args.kwargs == {"sentinel_header": None, "so_header": None}


def test_at_otp_timeout_uses_pre_send_window_and_retains_final_butler_cause(monkeypatch):
    timeout = login_steps.EmailButlerClientError(
        "synthetic no mail", status_code=408, error_code="inbound_code_timeout",
    )
    clock, wait, resend = {"now": 200.0}, Mock(side_effect=timeout), Mock()
    resend.side_effect = lambda *_a, **_k: clock.update(now=222.0)
    monkeypatch.setattr(login_steps, "wait_for_otp", wait)
    monkeypatch.setattr(login_steps, "_ensure_at_otp_sent", lambda *_a, **_k: 101.0)
    monkeypatch.setattr(login_steps, "_resend_at_otp", resend)
    monkeypatch.setattr(login_steps, "validate_email_otp", Mock())
    monkeypatch.setattr(login_steps, "time", SimpleNamespace(time=lambda: clock["now"], sleep=Mock()))

    with AtRecoveryScope().activate(), pytest.raises(login_steps.EmailButlerClientError) as caught:
        login_steps._validate_with_retry(object(), EMAIL, 100.0, max_otp_attempts=5)

    assert caught.value is timeout
    assert caught.value.error_code == "inbound_code_timeout"
    assert [call.kwargs["after_ts"] for call in wait.call_args_list] == [101.0, 200.0]
    assert resend.call_count == 1
    login_steps.validate_email_otp.assert_not_called()


def test_recent_login_returns_fresh_cookie_session_on_same_owned_route(monkeypatch):
    old, fresh = fake_session(), fake_session()
    old.device_id, old.browser_profile = "synthetic-stable-device", {"screen_width": 1920}
    preflight = Mock(return_value=(fresh, "authorize"))
    monkeypatch.setattr(login_steps, "_network_preflight_with_retry", preflight)
    monkeypatch.setattr(login_steps, "follow_authorize", lambda *_a: "https://auth.openai.com/log-in/password")
    monkeypatch.setattr(login_steps, "detect_account_unusable_text", lambda _u: "")
    complete = Mock(return_value=({"accessToken": "synthetic-fresh-at"}, "password"))
    monkeypatch.setattr(login_steps, "_complete_recent_login_on_session", complete)
    warm = Mock()
    monkeypatch.setattr(login_steps, "_warm_authenticated_session", warm)

    result = recent_login.perform_recent_login(old, EMAIL, email_source="email_butler")

    assert result["protocol_session"] is fresh
    assert result["reauthenticated"] is True
    assert preflight.call_args.args == (EMAIL, ROUTE)
    assert preflight.call_args.kwargs["identity"]["device_id"] == old.device_id
    assert preflight.call_args.kwargs["identity"]["browser_profile"] == old.browser_profile
    assert "proxy_supplier" not in preflight.call_args.kwargs
    assert complete.call_args.args[0] is fresh
    warm.assert_called_once_with(fresh, "synthetic-fresh-at")
    old.session.close.assert_called_once()
    fresh.session.close.assert_not_called()


@pytest.mark.parametrize("kind", ["cancelled", "lease_lost"])
def test_shared_control_exception_survives_wrapped_auth_error(kind):
    from core.operations.operation_lease import OperationLeaseLost
    from core.operations.runtime import OperationCancelled

    original = OperationCancelled("synthetic stop") if kind == "cancelled" else OperationLeaseLost("synthetic lease")
    wrapped = RuntimeError("synthetic auth wrapper")
    wrapped.__cause__ = original
    with pytest.raises(type(original)) as caught:
        auth_steps._reraise_control(wrapped)
    assert caught.value is original


@pytest.mark.parametrize("kind", ["pending", "conflict", "fenced", "cleanup"])
def test_wrapped_settlement_signal_is_preserved_without_at_recovery_scope(kind):
    from core.operations import task_gateway
    classes = {"pending": task_gateway.OperationSettlementPending,
               "conflict": task_gateway.OperationSettlementConflict,
               "fenced": task_gateway.OperationSettlementFenced}
    original = (task_gateway.OperationResourceCleanupPending(
        cleanup=object(), resource_identity="synthetic-resource",
    ) if kind == "cleanup" else classes[kind]("synthetic-settlement"))
    wrapped = RuntimeError("synthetic-auth-wrapper")
    wrapped.__cause__ = original
    with pytest.raises(type(original)) as caught:
        auth_steps._reraise_control(wrapped)
    assert caught.value is original


@pytest.mark.parametrize("kind", ["cancelled", "settlement"])
@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_preflight_control_stops_before_observer_or_retry_and_keeps_primary(monkeypatch, kind, cleanup_fails):
    from core.operations import task_gateway
    from core.operations.runtime import OperationCancelled

    original = (OperationCancelled("synthetic-timeout") if kind == "cancelled"
                else task_gateway.OperationSettlementPending("synthetic-timeout"))
    session, supplier, observer = fake_session(), Mock(return_value=ROUTE), Mock()
    session.session.close.side_effect = task_gateway.OperationSettlementConflict("synthetic-cleanup") if cleanup_fails else None
    monkeypatch.setattr(login_steps, "BrowserSession", Mock(return_value=session))
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context", Mock(side_effect=original))
    retry = Mock(return_value=True)
    monkeypatch.setattr(login_steps, "_is_retryable_network_error", retry)

    with pytest.raises(type(original)) as caught:
        login_steps._network_preflight_with_retry(EMAIL, ROUTE, proxy_supplier=supplier, on_preflight_failure=observer)
    assert caught.value is original
    supplier.assert_called_once_with(1)
    observer.assert_not_called()
    retry.assert_not_called()
    session.session.close.assert_called_once()


@pytest.mark.parametrize("kind", ["cancelled", "settlement"])
@pytest.mark.parametrize("cleanup_fails", [False, True])
def test_optional_warmup_preserves_control_signal_over_cleanup(monkeypatch, kind, cleanup_fails):
    from core.auth.protocol import chatgpt_bootstrap
    from core.operations import task_gateway
    from core.operations.runtime import OperationCancelled

    original = (OperationCancelled("synthetic-stop") if kind == "cancelled"
                else task_gateway.OperationSettlementPending("synthetic-settlement"))
    monkeypatch.setattr(chatgpt_bootstrap, "authenticated_bootstrap", Mock(side_effect=original))
    cleanup = Mock(side_effect=task_gateway.OperationSettlementConflict("synthetic-cleanup") if cleanup_fails else None)
    monkeypatch.setattr(login_steps, "_clear_optional_bootstrap_circuit", cleanup)
    with pytest.raises(type(original)) as caught:
        login_steps._warm_authenticated_session(fake_session(), "synthetic-token")
    assert caught.value is original
    cleanup.assert_called_once()
