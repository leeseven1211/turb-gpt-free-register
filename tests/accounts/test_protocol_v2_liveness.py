"""旧 v2 入口退役后的兼容委托与无版本认证原语回归。"""
import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from core.auth.protocol import auth_errors, auth_steps
from core.accounts.liveness.protocol import legacy, refresh, v2


class Response:
    def __init__(self, status=200, payload=None, text=""):
        self.status_code, self.payload, self.text = status, payload, text
        self.headers = {"content-type": "application/json"}

    def json(self):
        return self.payload


class Session:
    def __init__(self, response=None, error=None):
        self.response = response or Response(200, {"continue_url": "next"})
        self.error, self.posts = error, []
        self.session = SimpleNamespace(close=Mock())

    def get_auth_headers(self, referer=""):
        return {"referer": referer, "openai-sentinel-token": "stale", "openai-sentinel-so-token": "stale-so"}

    def post(self, url, **kwargs):
        self.posts.append((url, kwargs))
        if self.error:
            raise self.error
        return self.response


@pytest.fixture(autouse=True)
def synthetic_only(monkeypatch):
    import socket
    import subprocess
    import requests
    from core.network import wreq_transport

    attempts = []

    def forbidden(*_args, **_kwargs):
        attempts.append(True)
        raise AssertionError("离线认证步骤禁止外部 I/O")

    for owner, name in ((socket, "create_connection"), (socket.socket, "connect"),
                        (subprocess, "run"), (subprocess, "Popen"),
                        (requests.sessions.Session, "request"), (wreq_transport.WreqHttpSession, "request")):
        monkeypatch.setattr(owner, name, forbidden)
    monkeypatch.setattr(auth_steps, "request_sentinel_token", lambda *_a: "synthetic-sentinel")
    monkeypatch.setattr(auth_steps, "build_sentinel_header", lambda *_a: ("synthetic-header", "synthetic-so"))
    yield
    assert attempts == []


def test_compatibility_imports_export_one_shared_error_and_step_implementation():
    from core.auth.protocol import login_steps
    from core.kernels.protocol.local.refresh_at import v1 as old_kernel, v2 as old_auth
    from core.kernels.protocol.local.steps import auth_requests, login_bootstrap

    assert v2.ProtocolV2AuthError is auth_steps.ProtocolAuthError
    assert auth_steps.ProtocolV2AuthError is auth_steps.ProtocolAuthError
    assert v2._password_verify is auth_steps._password_verify
    assert legacy._network_preflight_with_retry is login_steps._network_preflight_with_retry
    assert old_kernel._network_preflight_with_retry is login_bootstrap._network_preflight_with_retry
    assert old_auth._password_verify is auth_requests._password_verify
    assert not hasattr(old_kernel, "_authenticate_email_session")
    assert not hasattr(old_auth, "_refresh_with_password")
    assert not hasattr(v2, "_refresh_with_password")


def test_old_v2_refresh_forwards_all_authentication_policy_to_unified_entry(monkeypatch):
    expected = {"ok": True, "live_check_driver": "protocol"}
    execute = Mock(return_value=expected)
    monkeypatch.setattr(refresh, "refresh_access_token", execute)
    options = {"proxy": "", "identity": {"device_id": "fixture-device"}, "reuse_session": False,
               "persist_session": False, "require_password": True, "callback_recovery": True,
               "callback_checkpoint": Mock(), "session_adapter": Mock(), "on_authenticated": Mock()}
    assert v2.refresh_access_token("fixture@example.test", **options) is expected
    execute.assert_called_once_with("fixture@example.test", **options)


def test_old_v1_entry_delegates_without_starting_another_email_state_machine(monkeypatch):
    expected = {"ok": True, "live_check_driver": "protocol"}
    execute = Mock(return_value=expected)
    monkeypatch.setattr(refresh, "refresh_access_token", execute)
    authenticated, network, supplier = Mock(), Mock(), Mock()
    assert legacy.check_account_liveness(
        "fixture@example.test", "", clear_log=False, proxy_supplier=supplier,
        on_authenticated=authenticated, on_network_failure=network,
    ) is expected
    execute.assert_called_once_with(
        "fixture@example.test", proxy="", proxy_supplier=supplier, on_remote_request_started=None,
        on_authenticated=authenticated, on_network_failure=network, allow_password_email_fallback=True,
    )


def test_password_post_keeps_sentinel_headers_single_submission_and_private_payload():
    session = Session()
    actual = auth_steps._password_verify(session, "synthetic-password")
    assert actual == {"continue_url": "next"}
    assert len(session.posts) == 1
    url, request = session.posts[0]
    assert url == "https://auth.openai.com/api/accounts/password/verify"
    assert request["allow_redirects"] is False
    assert json.loads(request["data"]) == {"password": "synthetic-password"}
    assert request["headers"]["openai-sentinel-token"] == "synthetic-header"
    assert request["headers"]["openai-sentinel-so-token"] == "synthetic-so"
    assert "synthetic-password" not in json.dumps(actual)


@pytest.mark.parametrize("curl_code", [28, 35, 56, 60])
def test_sentinel_failure_has_no_password_submission_and_only_safe_diagnostics(monkeypatch, curl_code):
    error = RuntimeError(f"curl: ({curl_code}) private token=https://private.invalid")
    monkeypatch.setattr(auth_steps, "request_sentinel_token", Mock(side_effect=error))
    session = Session()
    with pytest.raises(auth_steps.ProtocolAuthError) as caught:
        auth_steps._password_verify(session, "synthetic-password")
    failure = caught.value
    assert failure.code == "password_sentinel_failed"
    assert failure.mutation_submitted is False
    assert failure.action_dispatched is False
    assert failure.roxy_fallback_allowed is True
    assert failure.diagnostics["curl_error_code"] == curl_code
    assert "private.invalid" not in json.dumps(failure.diagnostics)
    assert session.posts == []


@pytest.mark.parametrize("body,expected", [
    ('{"error":{"code":"invalid_password"}}', "password_rejected"),
    ('{"error":{"code":"invalid_username_or_password"}}', "password_rejected"),
    ("invalid email or password", "password_rejected"),
    ('{"error":{"code":"password_reset_required"}}', "password_change_required"),
])
def test_password_rejection_and_reset_requirement_remain_distinct(body, expected):
    session = Session(Response(401, {"error": "ignored"}, text=body))
    with pytest.raises(auth_steps.ProtocolAuthError) as caught:
        auth_steps._password_verify(session, "synthetic-password")
    assert caught.value.code == expected
    assert caught.value.response_observed is True
    assert caught.value.roxy_fallback_allowed is False
    assert len(session.posts) == 1


@pytest.mark.parametrize("operation", ["password_verify", "mfa_verify"])
def test_unknown_post_result_never_allows_automatic_resubmission(operation):
    session = Session(error=RuntimeError("synthetic connection closed"))
    with pytest.raises(auth_steps.ProtocolAuthError) as caught:
        auth_steps._post_json(session, "https://auth.openai.com/api/fixture", headers={},
                              payload={"synthetic": "secret"}, operation=operation)
    failure = caught.value
    assert failure.action_dispatched is True
    assert failure.reconcile_required is True
    assert failure.retryable is False
    assert failure.roxy_fallback_allowed is False
    assert failure.code == ("password_result_unknown" if operation == "password_verify" else "mfa_verify_failed")
    assert len(session.posts) == 1


@pytest.mark.parametrize("payload", [[], "not-an-object", None])
def test_malformed_auth_success_is_reconciled_without_replaying_post(payload):
    session = Session(Response(200, payload))
    with pytest.raises(auth_steps.ProtocolAuthError) as caught:
        auth_steps._post_json(session, "https://auth.openai.com/api/fixture", headers={}, payload={}, operation="mfa_verify")
    assert caught.value.code == "mfa_verify_invalid_response"
    assert caught.value.reconcile_required is True
    assert caught.value.response_observed is True
    assert len(session.posts) == 1


def test_mfa_drops_stale_sentinel_headers_for_issue_and_verify():
    session = Session()
    auth_steps._mfa_issue_challenge(session, "synthetic-factor")
    auth_steps._mfa_verify(session, "synthetic-factor", "synthetic-code")
    assert len(session.posts) == 2
    for _, request in session.posts:
        assert "openai-sentinel-token" not in request["headers"]
        assert "openai-sentinel-so-token" not in request["headers"]
        assert request["allow_redirects"] is False
    assert json.loads(session.posts[0][1]["data"]) == {
        "id": "synthetic-factor", "type": "totp", "force_fresh_challenge": False,
    }
    assert json.loads(session.posts[1][1]["data"])["code"] == "synthetic-code"


def test_totp_waits_out_short_window_without_exposing_secret(monkeypatch):
    clock, generator = SimpleNamespace(time=lambda: 29.0, sleep=Mock()), Mock()
    generator.return_value.now.return_value = "synthetic-code"
    monkeypatch.setattr(auth_steps, "time", clock)
    monkeypatch.setattr(auth_steps.pyotp, "TOTP", generator)
    assert auth_steps._totp_code("synthetic-totp-secret") == "synthetic-code"
    clock.sleep.assert_called_once_with(1.5)
    generator.assert_called_once_with("synthetic-totp-secret")


def test_factor_id_accepts_nested_response_and_url_without_creating_new_identity():
    assert auth_steps._extract_factor_id({"page": {"payload": {"factorId": "factor-one"}}}) == "factor-one"
    assert auth_steps._extract_factor_id({}, "https://auth.openai.com/mfa-challenge/factor-two") == "factor-two"
    assert auth_steps._extract_factor_id({}, "https://auth.openai.com/mfa-challenge?id=factor-three") == "factor-three"


def test_safe_http_error_metadata_retains_only_classified_fields():
    response = Response(401, text='{"error":{"code":"session_expired","type":"authentication_error","message":"private-secret"}}')
    response.headers.update({"server": "cloudflare", "set-cookie": "private-secret"})
    error = RuntimeError("private-secret")
    error.response = response
    actual = auth_errors._request_diagnostics(error, operation="password_verify", response_observed=True)
    assert actual["auth_error"]["code"] == "session_expired"
    assert actual["response_headers"]["server"] == "cloudflare"
    assert "private-secret" not in json.dumps(actual)
