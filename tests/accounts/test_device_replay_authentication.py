"""严格候选密码认证保留真实密码与控制信号证据。"""
from copy import deepcopy

import pytest

from tests.accounts._device_replay_test_support import (
    _snapshot, _source_vm_build, _source_vm_environment,
)


def test_existing_sentinel_helpers_use_only_opt_in_upstream_bundle():
    from core.auth.protocol.openai_auth import build_sentinel_header, request_sentinel_token

    class StrictSession:
        def request_reset_sentinel(self, flow):
            assert flow == "password_verify"
            return "upstream-sdk-token", "upstream-so-token"

    session = StrictSession()
    bundle = request_sentinel_token(session, "password_verify")
    assert build_sentinel_header(session, bundle, "password_verify") == (
        "upstream-sdk-token", "upstream-so-token",
    )
    with pytest.raises(ValueError, match="replayed_sentinel_flow_mismatch"):
        build_sentinel_header(session, bundle, "password_reset")


def test_candidate_authentication_requires_a_real_password_step(monkeypatch):
    from core.accounts.device_replay import DeviceReplayError, authenticate_replayed_password
    from core.accounts.device_replay import session as replay_session
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import refresh

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    monkeypatch.setattr(
        replay_auth, "preflight_replayed_session",
        lambda *_a, **_k: (session, "https://chatgpt.com/"),
    )
    monkeypatch.setattr(
        refresh, "_authenticate", lambda *_a, **_k: (
            {"accessToken": "old-cookie-token", "user": {"email": "replay@example.test"},
             "account": {}}, ["existing_session"],
        ),
    )
    with pytest.raises(DeviceReplayError) as caught:
        authenticate_replayed_password(
            "replay@example.test", "new-password", account=account, snapshot=snapshot, proxy="",
        )
    assert caught.value.code == "device_replay_password_not_submitted"


def test_candidate_authentication_sends_password_on_same_wreq_session(monkeypatch):
    import json
    from types import SimpleNamespace

    from core.accounts.device_replay import authenticate_replayed_password
    from core.accounts.device_replay import session as replay_session
    from core.accounts.device_replay import authentication as replay_auth
    from core.kernels.protocol.protocol_oss_2.upstream import sentinel_quickjs

    snapshot = _snapshot()
    snapshot["id"] = 710
    snapshot["digest"] = "d" * 64
    snapshot["binding"] = {"account_id": 81, "normalized_email": "replay@example.test"}
    account = {"id": 81, "email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    native = session.session
    info = {"accessToken": "fresh-candidate-token", "user": {
        "email": "replay@example.test", "id": "user-replay",
    }, "account": {"id": "workspace-replay"}}
    sent = []

    def get_response(url, **_kwargs):
        return SimpleNamespace(status_code=200, url=url, headers={}, text="",
                               json=lambda: info if url.endswith("/api/auth/session") else {})

    def post_response(url, **kwargs):
        sent.append((url, kwargs))
        return SimpleNamespace(
            status_code=200, url=url, headers={}, text="",
            json=lambda: {"continue_url": "https://chatgpt.com/"},
        )

    monkeypatch.setattr(native, "get", get_response)
    monkeypatch.setattr(native, "post", post_response)
    monkeypatch.setattr(
        replay_auth, "preflight_replayed_session",
        lambda *_a, **_k: (session, "https://auth.openai.com/log-in/password"),
    )
    monkeypatch.setattr(sentinel_quickjs, "get_sentinel_token_via_quickjs",
                        lambda *_a, **_k: ("actual-upstream-vm-token", ""))
    result = authenticate_replayed_password(
        "replay@example.test", "new-candidate-password",
        account=account, snapshot=snapshot, proxy="",
    )
    assert result["ok"] is True
    assert result["password_auth_status"] == "verified"
    assert result["access_token"] == "fresh-candidate-token"
    assert result["_protocol_session"]["device_id"] == "registration-device"
    assert result["_protocol_session"]["browser_profile"] == snapshot["raw_payload"]
    assert result["_protocol_session"]["_registration_replay"]["registration_snapshot_id"] == 710
    assert result["_protocol_session"]["_registration_replay"]["snapshot_digest"] == "d" * 64
    assert result["_protocol_session"]["_registration_replay"]["binding"] == snapshot["binding"]
    assert result["_protocol_session"]["_registration_replay"]["kernel_build"] == snapshot["kernel_build"]
    assert result["_device_operation_snapshot"]["operation"] == "password_verify"
    assert sent[0][0] == "https://auth.openai.com/api/accounts/password/verify"
    assert json.loads(sent[0][1]["data"]) == {"password": "new-candidate-password"}
    assert sent[0][1]["headers"]["openai-sentinel-token"] == "actual-upstream-vm-token"


@pytest.mark.parametrize("code,rejected", [
    ("password_rejected", True),
    ("password_reset_required", True),
    ("password_result_unknown", False),
    ("mfa_rejected", False),
])
def test_candidate_auth_failure_keeps_structured_recovery_evidence(monkeypatch, code, rejected):
    from core.accounts.device_replay import authenticate_replayed_password
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import refresh
    from core.auth.protocol.auth_steps import ProtocolV2AuthError
    from core.accounts.password_setup.reset import _candidate_explicitly_rejected

    class Session:
        def close(self):
            self.closed = True

    session = Session()
    error = ProtocolV2AuthError(code, response_observed=True)
    error.diagnostics = {"operation": "password_verify", "http_status": 401}
    error.mutation_submitted = True
    error.action_dispatched = True
    monkeypatch.setattr(replay_auth, "preflight_replayed_session",
                        lambda *_a, **_k: (session, "https://auth.openai.com/log-in/password"))
    monkeypatch.setattr(refresh, "_authenticate", lambda *_a, **_k: (_ for _ in ()).throw(error))
    result = authenticate_replayed_password(
        "replay@example.test", "candidate-password",
        account={"email": "replay@example.test"}, snapshot={}, proxy="",
    )
    assert result["ok"] is False
    assert result["error"] == code
    assert result["auth_diagnostics"] == {"operation": "password_verify", "http_status": 401}
    assert result["mutation_submitted"] is True
    assert result["remote_response_received"] is True
    assert _candidate_explicitly_rejected(result) is rejected
    assert session.closed is True


@pytest.mark.parametrize("control", ["cancel", "lease"])
def test_wrapped_control_error_preserves_original_type(monkeypatch, control):
    from types import SimpleNamespace
    from core.accounts.device_replay import authenticate_replayed_password
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import refresh
    from core.auth.protocol.auth_steps import ProtocolV2AuthError
    from core.auth.state_machine import CancellationRequested
    from core.operations.task_gateway import OperationLeaseLost

    original = CancellationRequested("cancel") if control == "cancel" else OperationLeaseLost("lost")
    wrapped = ProtocolV2AuthError("password_sentinel_failed")
    wrapped.__cause__ = original
    monkeypatch.setattr(replay_auth, "preflight_replayed_session",
                        lambda *_a, **_k: (SimpleNamespace(close=lambda: None), "authorize"))
    monkeypatch.setattr(refresh, "_authenticate", lambda *_a, **_k: (_ for _ in ()).throw(wrapped))
    with pytest.raises(type(original)) as caught:
        authenticate_replayed_password(
            "replay@example.test", "candidate-password",
            account={"email": "replay@example.test"}, snapshot={}, proxy="",
        )
    assert caught.value is original


def test_upstream_catch_all_cannot_swallow_checkpoint_lease_loss(monkeypatch, tmp_path):
    from core.accounts.device_replay import open_replayed_session
    from core.accounts.device_replay import session as replay_session
    from core.kernels.protocol.protocol_oss_2.upstream import sentinel_quickjs as upstream
    from core.operations.task_gateway import OperationLeaseLost

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    original = OperationLeaseLost("lease_lost_during_challenge")
    checks = []

    def checkpoint():
        checks.append(True)
        if len(checks) == 2:
            raise original

    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    monkeypatch.setattr(upstream, "_ensure_sdk_file", lambda *_a: tmp_path / "sdk.js")
    monkeypatch.setattr(upstream, "_run_quickjs_action", lambda **_k: {"request_p": "proof"})
    session = open_replayed_session(account, snapshot, "", checkpoint=checkpoint)
    try:
        with pytest.raises(OperationLeaseLost) as caught:
            session.request_reset_sentinel("password_verify")
        assert caught.value is original
    finally:
        session.close()
