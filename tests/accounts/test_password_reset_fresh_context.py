"""普通忘记密码需要待认证事务，完成的登录会话会绕过该入口。"""
from unittest.mock import Mock

import pytest

from core.accounts.password_setup import reset, reset_session
from tests.accounts.password_reset_session_order_support import (
    AUTH, TransactionSession, configure_transaction_preflight, reset_state, response,
)


class CompletedLoginSession(TransactionSession):
    def get(self, url, **kwargs):
        if "/authorize?" in url and "__Secure-next-auth.session-token" in self.request_cookie("https://chatgpt.com/"):
            self.events.append("completed-login-callback")
            return response("https://chatgpt.com/")
        return super().get(url, **kwargs)


def test_ordinary_reset_keeps_identity_but_does_not_import_completed_login(monkeypatch):
    session = CompletedLoginSession()
    create = configure_transaction_preflight(monkeypatch, session)
    state = reset_state()
    selected_identity = state.identity
    prime = Mock(side_effect=AssertionError("普通改密不提交旧密码以确认强制重置"))
    monkeypatch.setattr(reset, "_prime_login_required_reset", prime)

    assert reset_session.prepare_reset_session(state) is None
    reset._send_reset_otp(state.session)

    assert session.events[0] == ("warm", None)
    assert "completed-login-callback" not in session.events
    assert session.navigate_headers[-1]["referer"] == AUTH + "/log-in/password"
    assert state.identity is selected_identity
    assert create.call_args.kwargs["identity"] is selected_identity
    assert state.note.call_args.kwargs["jar_material_present"] is True
    assert state.note.call_args.kwargs["jar_initialized"] is False
    prime.assert_not_called()


@pytest.mark.parametrize("refresh_fails", [False, True])
def test_requested_refresh_is_preserved_without_importing_its_completed_jar(monkeypatch, refresh_fails):
    from core import db
    from core.storage.accounts import device_profiles
    from tests.accounts.password_reset_session_order_support import cached_context

    session = CompletedLoginSession()
    configure_transaction_preflight(monkeypatch, session)
    state = reset_state(cached={})
    state.refresh_before_reset = True
    state.refresh_driver = "protocol"
    selected = {"device_id": "synthetic-current-profile"}
    failure = {"ok": False, "error_code": "synthetic-refresh-failed"}

    def refresh(_email, *, authenticated_context, **_kwargs):
        if refresh_fails:
            return failure
        authenticated_context.update(cached_context())

    call = Mock(side_effect=refresh)
    monkeypatch.setattr(reset, "_refresh_before_reset", call)
    monkeypatch.setattr(reset, "_session_stale", lambda _account: True)
    monkeypatch.setattr(db, "get_account_by_email", lambda _email: state.account)
    monkeypatch.setattr(device_profiles, "load_profile", lambda *_args: selected)
    monkeypatch.setattr(reset, "_select_reset_identity", lambda *_args: selected)

    result = reset_session.prepare_reset_session(state)

    call.assert_called_once()
    if refresh_fails:
        assert result is failure
        assert session.events == []
        return
    assert result is None
    assert state.identity is selected
    assert session.events[0] == ("warm", None)
    assert "completed-login-callback" not in session.events
    assert state.note.call_args.kwargs["jar_source"] == "current_refresh"
    assert state.note.call_args.kwargs["jar_initialized"] is False


def test_ordinary_reset_does_not_validate_unused_historical_login_material(monkeypatch):
    session = TransactionSession()
    configure_transaction_preflight(monkeypatch, session)
    state = reset_state(cached={"cookies": [{"host_only": "invalid-historical-value"}]})

    assert reset_session.prepare_reset_session(state) is None
    assert state.note.call_args.kwargs["jar_initialized"] is False
