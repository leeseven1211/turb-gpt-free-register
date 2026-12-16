"""严格重放沿用原会话预检及原生导航上下文。"""
from copy import deepcopy

import pytest

from tests.accounts._device_replay_test_support import (
    _snapshot, _source_vm_build, _source_vm_environment,
)


def test_real_replay_preflight_and_auth_navigation_keep_native_redirect_context(monkeypatch):
    """保留真实会话和预检 helper，仅替换外部网络派发。"""
    import json
    from types import SimpleNamespace
    from urllib.parse import parse_qs, urlsplit

    import wreq

    from core.accounts.device_replay import session as replay_session
    from core.auth.protocol import login_steps
    from core.accounts.password_setup.reset_support import PasswordResetAuthPageSession
    from core.kernels.protocol.protocol_oss_2.upstream.http_client_wreq import WreqSession

    snapshot = _snapshot()
    original = deepcopy(snapshot)
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    monkeypatch.setattr(login_steps, "human_delay", lambda *_args: None)
    calls = []

    class RawResponse:
        def __init__(self, url, payload, *, history=()):
            self.url = url
            self.status = SimpleNamespace(as_int=lambda: 200)
            self.headers = wreq.HeaderMap({})
            self.cookies = []
            self.history = list(history)
            self.body = json.dumps(payload)

        def text(self):
            return self.body

        def bytes(self):
            return self.body.encode()

        def raise_for_status(self):
            pass

        def close(self):
            pass

    class OfflineClient:
        def __init__(self, jar):
            self.cookie_jar = jar

        def get(self, url, **kwargs):
            calls.append(("GET", url))
            parsed = urlsplit(url)
            if parsed.hostname == "auth.openai.com" and parsed.query:
                # WreqResponse.history 原样暴露原生 History 的字段。
                # 原生 HeaderMap 没有 items()，键值对都是 memoryview。
                history = [
                    SimpleNamespace(
                        url="https://auth.openai.com/api/accounts/authorize",
                        headers=wreq.HeaderMap({"Location": "/log-in?auth_page=first"}),
                    ),
                    SimpleNamespace(
                        url="https://auth.openai.com/log-in?auth_page=first",
                        headers=wreq.HeaderMap({"Location": "/log-in/password?auth_page=selected"}),
                    ),
                    SimpleNamespace(
                        url="https://evil.example.test/redirect",
                        headers=wreq.HeaderMap({"Location": "https://auth.openai.com/log-in?auth_page=external"}),
                    ),
                ]
                if parsed.path == "/reset-password":
                    assert parse_qs(parsed.query)["auth_page"] == ["selected"]
                    history = [SimpleNamespace(
                        url=url, headers=wreq.HeaderMap({
                            "Location": "/reset-password?auth_page=reset-page",
                        }),
                    )]
                    return RawResponse("https://auth.openai.com/reset-password", {}, history=history)
                return RawResponse("https://auth.openai.com/log-in/password", {}, history=history)
            payload = {"csrfToken": "offline-csrf"} if parsed.path == "/api/auth/csrf" else {}
            return RawResponse(url, payload)

        def post(self, url, **kwargs):
            calls.append(("POST", url))
            assert urlsplit(url).path == "/api/auth/signin/openai"
            assert "csrfToken=offline-csrf" in kwargs["body"]
            return RawResponse(url, {
                "url": "https://auth.openai.com/api/accounts/authorize?state=offline",
            })

        def close(self):
            pass

    real_init = WreqSession.__init__

    def offline_init(self, *args, **kwargs):
        real_init(self, *args, **kwargs)
        native, jar = self._client, self._jar()
        native.close()
        self._client = OfflineClient(jar)

    monkeypatch.setattr(WreqSession, "__init__", offline_init)
    session, authorize = replay_session.preflight_replayed_session(
        "replay@example.test", "", snapshot,
        account={"email": "replay@example.test", "registration_driver": "protocol_oss_2"},
    )
    try:
        page = PasswordResetAuthPageSession(session)
        page.get(authorize, allow_redirects=True)
        assert page.get_auth_headers()["OpenAI-Auth-Page"] == "selected"
        page.get("https://auth.openai.com/reset-password", allow_redirects=True)
        assert page.get_auth_headers()["OpenAI-Auth-Page"] == "reset-page"
        assert isinstance(session.session, WreqSession)
        assert snapshot == original
        assert [urlsplit(url).path for method, url in calls if method == "POST"] == [
            "/api/auth/signin/openai",
        ]
    finally:
        session.close()


def test_preflight_cancellation_closes_original_transport(monkeypatch):
    from core.accounts.device_replay import session as replay_session
    from core.auth.protocol import login_steps

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    current = replay_session.open_replayed_session(account, snapshot, "")
    closed = []
    monkeypatch.setattr(current.session, "close", lambda: closed.append(True))
    monkeypatch.setattr(replay_session, "open_replayed_session", lambda *_a, **_k: current)
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context",
                        lambda *_a: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        replay_session.preflight_replayed_session(
            "replay@example.test", "", snapshot, account=account,
        )
    assert closed == [True]


def test_preflight_failure_attaches_actual_capture_without_replacing_error(monkeypatch):
    from core.accounts.device_replay import session as replay_session
    from core.auth.protocol import login_steps
    from core.operations.task_gateway import OperationLeaseLost

    snapshot = _snapshot()
    account = {"email": "replay@example.test", "registration_driver": "protocol_oss_2"}
    monkeypatch.setattr(replay_session, "current_kernel_build", lambda: snapshot["kernel_build"])
    session = replay_session.open_replayed_session(account, snapshot, "")
    session.device_capture.observe_http(
        "GET", "https://chatgpt.com/", {"user-agent": "actual-dispatch-ua"},
        emulation="Profile.Chrome152",
    )
    original = OperationLeaseLost("preflight_lease_lost")
    monkeypatch.setattr(replay_session, "open_replayed_session", lambda *_a, **_k: session)
    monkeypatch.setattr(login_steps, "_warm_protocol_login_context",
                        lambda *_a: (_ for _ in ()).throw(original))
    with pytest.raises(OperationLeaseLost) as caught:
        replay_session.preflight_replayed_session(
            "replay@example.test", "", snapshot, account=account,
        )
    assert caught.value is original
    assert caught.value._device_operation_snapshot["http_observation"]["requests"][0]["headers"][
        "user-agent"] == {"state": "sent_value", "value": "actual-dispatch-ua"}
