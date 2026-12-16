"""完整 Rust 档案的普通登录补种 DID，并在结果写入前拒绝身份漂移。"""
from contextlib import ExitStack, contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from core.kernels.rust.sentinel_rs import bridge, run_refresh_at
from tests.rust.refresh_profile_fixtures import RAW, saved_profile, snapshot


@contextmanager
def environment(*, cached=None, payload_changes=None):
    payload = {
        "ok": True, "access_token": "fixture-at", "device_id": "rust-device",
        "session": {"user": {"id": "u"}, "account": {"id": "a"}},
        "cookies": [], "session_reused": False, **(payload_changes or {}),
    }
    observed = SimpleNamespace(authenticated=Mock(), remote=Mock())
    with ExitStack() as stack:
        for name, value in (
            ("core.storage.accounts.get_account", {"id": 17}),
            ("core.accounts.credentials.get_account_login_credentials", ("fixture-password", "")),
            ("core.storage.accounts.protocol_sessions.load_session", cached or {}),
            ("core.storage.accounts.device_profiles.load_profile", saved_profile()),
            ("core.accounts.device_profile_service.resolve_account_device_identity", {
                "slot": "secondary_rust", "device_id": "rust-device", "profile": saved_profile(),
            }),
            ("core.storage.accounts.device_snapshots.list_rust_profile_sources", [snapshot()]),
        ):
            stack.enter_context(patch(name, return_value=value))
        for attribute, name in (
            ("save", "core.storage.accounts.protocol_sessions.save_session"),
            ("touch", "core.storage.accounts.device_profiles.touch_last_used"),
            ("capture", "core.accounts.device_capture.persist_captured_snapshot"),
        ):
            value = {"ok": True} if attribute == "capture" else True
            setattr(observed, attribute, stack.enter_context(patch(name, return_value=value)))
        stack.enter_context(patch.object(bridge, "resolve_refresh_binary", return_value=Path("/fixture/refresh")))
        observed.run = stack.enter_context(patch.object(bridge, "run_refresh_protocol", return_value=payload))
        yield observed


def execute(observed, *, reuse_session=True):
    return run_refresh_at(
        "fixture@example.test", account_id=17, reuse_session=reuse_session,
        on_authenticated=observed.authenticated,
        on_remote_request_started=observed.remote,
    )


@pytest.mark.parametrize("reuse_session", [False, True])
def test_selected_identity_seeds_both_hosts_without_reusing_python_login(reuse_session):
    cached = {**saved_profile("python-device"), "cookies": [
        {"name": "__Secure-next-auth.session-token", "value": "private-fixture", "domain": "chatgpt.com"},
    ]}
    with environment(cached=cached) as observed:
        execute(observed, reuse_session=reuse_session)
        request = observed.run.call_args.args[0]
    assert request.fingerprint == RAW
    assert request.strict_replay is False
    assert request.cookies == (
        {"name": "oai-did", "value": "rust-device", "domain": ".chatgpt.com", "path": "/", "secure": True},
        {"name": "oai-did", "value": "rust-device", "domain": ".auth.openai.com", "path": "/", "secure": True},
    )


def test_reuse_false_excludes_even_same_device_login_credentials():
    cached = {**saved_profile(), "cookies": [
        {"name": "__Secure-next-auth.session-token", "value": "private-fixture", "domain": "chatgpt.com"},
    ]}
    with environment(cached=cached) as observed:
        execute(observed, reuse_session=False)
        request = observed.run.call_args.args[0]
    assert len(request.cookies) == 2
    assert all(cookie["name"] == "oai-did" for cookie in request.cookies)


def test_expired_device_cookie_is_reseeded_without_reviving_login_cookie():
    cached = {**saved_profile(), "cookies": [
        {"name": "oai-did", "value": "old-device", "domain": "chatgpt.com", "expires": 1},
    ]}
    with environment(cached=cached) as observed:
        execute(observed)
        request = observed.run.call_args.args[0]
    assert len(request.cookies) == 2
    assert {cookie["value"] for cookie in request.cookies} == {"rust-device"}
    assert all("expires" not in cookie for cookie in request.cookies)


@pytest.mark.parametrize("name", ["oai-did", " oai-did "])
def test_active_trusted_cookie_conflict_stops_before_dispatch(name):
    cached = {**saved_profile(), "cookies": [
        {"name": name, "value": "other-device", "domain": "auth.openai.com", "path": "/api/accounts", "host_only": True},
        {"name": "session", "value": "private-fixture", "domain": "auth.openai.com"},
    ]}
    with environment(cached=cached) as observed:
        with pytest.raises(bridge.SentinelRsResultInvalid, match="sentinel_rs_refresh_cookie_device_id_mismatch"):
            execute(observed)
        observed.run.assert_not_called()
        observed.save.assert_not_called()
        observed.authenticated.assert_not_called()


@pytest.mark.parametrize("changes", [
    {"device_id": None}, {"device_id": "changed-device"},
    {"device_snapshot": snapshot("changed-device")},
    {"device_snapshot": snapshot("")},
    {"cookies": [{"name": "oai-did", "value": "changed-device", "domain": "chatgpt.com"}]},
    {"cookies": [{"name": "oai-did", "value": "changed-device", "domain": ".auth.openai.com", "path": "/api/accounts"}]},
])
def test_changed_native_identity_is_rejected_before_every_write_and_callback(changes):
    with environment(payload_changes=changes) as observed:
        with pytest.raises(bridge.SentinelRsResultInvalid, match="sentinel_rs_refresh_result_device_id_(missing|mismatch)"):
            execute(observed)
        observed.run.assert_called_once()
        observed.save.assert_not_called()
        observed.touch.assert_not_called()
        observed.capture.assert_not_called()
        observed.remote.assert_not_called()
        observed.authenticated.assert_not_called()


def test_expired_or_foreign_result_device_cookie_does_not_change_identity():
    with environment(payload_changes={"cookies": [
        {"name": "oai-did", "value": "old-device", "domain": "chatgpt.com", "expires": 1},
        {"name": "oai-did", "value": "foreign-device", "domain": "example.test"},
    ]}) as observed:
        execute(observed)
        assert observed.save.call_args.args[2]["device_id"] == "rust-device"
