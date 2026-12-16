"""严格重放仅信任原生 Cookie 作用域中的设备标识。"""
from copy import deepcopy

import pytest

from tests.accounts._device_replay_test_support import (
    _snapshot, _source_vm_build, _source_vm_environment,
)


def test_strict_response_rejects_server_device_cookie_rotation(monkeypatch):
    from types import SimpleNamespace
    from core.accounts.device_replay import DeviceReplayError, open_replayed_session
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = open_replayed_session(account, snapshot, "")

    def response(url, **_kw):
        session.session.cookies.set("oai-did", "server-rotated-device", domain="auth.openai.com")
        return SimpleNamespace(status_code=200, url=url, headers={})

    monkeypatch.setattr(session.session, "get", response)
    try:
        with pytest.raises(DeviceReplayError) as caught:
            session.get("https://auth.openai.com/log-in/password", headers={})
        assert caught.value.code == "device_replay_device_cookie_mismatch"
        assert caught.value.detail["phase"] == "response"
        assert session.device_id == "registration-device"
        assert snapshot["device_id"] == "registration-device"
    finally:
        session.close()


def test_foreign_device_cookie_does_not_override_native_trusted_domain_check(monkeypatch):
    from types import SimpleNamespace
    from core.accounts.device_replay import open_replayed_session
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = open_replayed_session(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}, snapshot, "",
    )
    # The compatibility mirror is flattened by name. The native domain jar must
    # remain authoritative when another domain has an unrelated oai-did.
    session.session.cookies.set("oai-did", "foreign-device", domain="foreign.test")
    monkeypatch.setattr(session.session, "get", lambda url, **_k: SimpleNamespace(
        status_code=200, url=url, headers={},
    ))
    try:
        assert session.get("https://auth.openai.com/log-in/password", headers={}).status_code == 200
    finally:
        session.close()


def test_device_cookie_conflict_blocks_final_password_post_before_dispatch(monkeypatch):
    from core.accounts.device_replay import DeviceReplayError, open_replayed_session
    from core.accounts.device_replay import session as replay_session

    snapshot = _snapshot()
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = open_replayed_session(
        {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}, snapshot, "",
    )
    session.session.cookies.set("oai-did", "different-device", domain="chatgpt.com")
    sent = []
    monkeypatch.setattr(session.session, "post", lambda *_a, **_k: sent.append(True))
    try:
        with pytest.raises(DeviceReplayError) as caught:
            session.post("https://auth.openai.com/api/accounts/password/reset", data="{}")
        assert caught.value.code == "device_replay_device_cookie_mismatch"
        assert caught.value.detail["phase"] == "before_request"
        assert caught.value.mutation_submitted is False
        assert sent == []
    finally:
        session.close()
