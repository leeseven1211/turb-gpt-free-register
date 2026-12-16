"""严格重放使用统一认证能力，同时保留本次密码与同一会话约束。"""
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from tests.accounts._protocol_refresh_support import AUTH, CHAT, EMAIL, Response, Session


@pytest.fixture
def replay_candidate(monkeypatch):
    from core.accounts.device_replay import authentication as replay_auth
    from core.accounts.liveness.protocol import refresh
    from core.auth.protocol import auth_steps

    account = {"id": 81, "email": EMAIL, "registration_driver": "protocol_oss_2"}
    snapshot = {"device_id": "fixture-device", "raw_payload": {"strict_source": "saved"}}
    monkeypatch.setattr(refresh, "account_email_is_invalid", lambda _email: False)
    monkeypatch.setattr(auth_steps, "request_sentinel_token", lambda *_a, **_k: {})
    monkeypatch.setattr(auth_steps, "build_sentinel_header", lambda *_a, **_k: ("fixture", None))
    send = Mock()
    monkeypatch.setattr(refresh, "send_email_otp", send)
    monkeypatch.setattr(refresh, "wait_for_otp", Mock(side_effect=AssertionError("不应取码")))
    save = Mock(side_effect=AssertionError("严格候选验证不得保存个人缓存"))
    monkeypatch.setattr(refresh.protocol_sessions, "save_session", save)

    def run(raw):
        raw.replay_emulation = "Chrome152"
        raw.device_capture = SimpleNamespace(snapshot=lambda **_kwargs: {})
        opened = Mock(return_value=(raw, AUTH + "/authorize/start"))
        monkeypatch.setattr(replay_auth, "preflight_replayed_session", opened)
        result = replay_auth.authenticate_replayed_password(
            EMAIL, "candidate-password", account=account, snapshot=snapshot, proxy="strict-route",
        )
        opened.assert_called_once_with(
            EMAIL, "strict-route", snapshot, checkpoint=None, account=account,
        )
        save.assert_not_called()
        assert raw.closed
        return result

    return run, send, snapshot


def test_strict_candidate_blocks_otp_only_before_sending_mail(replay_candidate):
    run, send, _snapshot = replay_candidate
    raw = Session(landing="/email-verification", routes={
        ("GET", AUTH + "/log-in/password"): Response(status=302, location=AUTH + "/email-verification"),
    })
    result = run(raw)
    assert result["ok"] is False
    assert result["error"] == "password_verification_required"
    assert result["password_auth_status"] == "unconfirmed"
    assert result["roxy_fallback_allowed"] is False
    send.assert_not_called()
    assert not any(method == "POST" for method, _url, _kwargs in raw.calls)


def test_strict_candidate_blocks_existing_session_without_password(replay_candidate):
    run, send, _snapshot = replay_candidate
    raw = Session(landing="/existing", routes={
        ("GET", AUTH + "/existing"): Response(status=302, location=CHAT + "/api/auth/callback/openai"),
    })
    result = run(raw)
    assert result["error"] == "password_verification_required"
    send.assert_not_called()
    assert not any(url == CHAT + "/api/auth/session" for _method, url, _kwargs in raw.calls)


def test_strict_candidate_rejection_does_not_retry_password_or_send_mail(replay_candidate):
    run, send, _snapshot = replay_candidate
    raw = Session(routes={
        ("POST", AUTH + "/api/accounts/password/verify"): Response({"error": "incorrect password"}, status=401),
    })
    result = run(raw)
    assert result["error"] == "password_rejected"
    assert result["password_auth_status"] == "rejected"
    assert result["roxy_fallback_allowed"] is False
    send.assert_not_called()
    assert len([call for call in raw.calls if call[0] == "POST"]) == 1


def test_strict_candidate_keeps_original_device_and_private_source(replay_candidate):
    run, send, snapshot = replay_candidate
    original = deepcopy(snapshot)
    raw = Session(routes={
        ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
    })
    native = raw.session
    result = run(raw)
    assert result["ok"] is True
    assert result["password_auth_status"] == "verified"
    assert result["live_check_driver"] == "protocol_oss_2"
    assert result["challenge_chain"] == ["password"]
    assert raw.session is native
    assert raw.device_id == original["device_id"]
    assert result["_protocol_session"]["browser_profile"] == original["raw_payload"]
    assert snapshot == original
    send.assert_not_called()
