"""Team 只读权限探测的超时恢复与不可重放边界。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest
import wreq

from core.operations.runtime import OperationCancelled
from core.teams.auth import TeamAuthenticator, TeamRemoteError
from tests.teams import auth_recovery_fixture as fixture


@pytest.fixture
def case():
    context = fixture.AuthRecoveryFixture(methodName="runTest")
    context.setUp()
    try:
        yield context
    finally:
        context.doCleanups()


def routes(case):
    replacement = SimpleNamespace(proxy_url="http://replacement.invalid", release=Mock())
    acquire = case.stack.enter_context(patch(
        "core.proxy.account_routes.acquire_account_proxy", side_effect=[case.route, replacement],
    ))
    return acquire, replacement


@pytest.mark.parametrize("stage", ["token_probe", "cookie_session", "cookie_token_probe"])
def test_timeout_recovers_on_second_readonly_route_without_login(case, stage):
    timeout = wreq.exceptions.TimeoutError("合成超时，正文不进入公开证据")
    if stage == "token_probe":
        case.account["access_token"] = fixture.token()
        failed = fixture.HttpSession([timeout])
        ready = fixture.HttpSession([fixture.response({"accounts": {}})])
    else:
        saved = fixture.session_info()
        saved.pop("accessToken")
        case.saved.return_value = saved
        failed = fixture.HttpSession(
            [timeout] if stage == "cookie_session" else [fixture.response(fixture.session_info()), timeout],
        )
        ready = fixture.HttpSession([
            fixture.response(fixture.session_info()), fixture.response({"accounts": {}}),
        ])
    case.sessions = [failed, ready]
    acquire, replacement = routes(case)
    identity = {"device_id": "stable-team-device"}
    case.stack.enter_context(patch(
        "core.accounts.device_profile_service.resolve_account_device_identity", return_value=identity,
    ))
    session_kwargs = []
    def browser(**kwargs):
        session_kwargs.append(kwargs)
        return case.browser(**kwargs)
    case.stack.enter_context(patch("core.auth.protocol.session.BrowserSession", side_effect=browser))
    with TeamAuthenticator().open(7, "team-a") as authentication:
        assert authentication.session is ready
        assert authentication.workspace_id == "team-a"
        assert authentication.user_id == "user-member"
    assert acquire.call_count == 2
    assert all(item["identity"] is identity and item["preserve_identity"] for item in session_kwargs)
    assert acquire.call_args.kwargs == {
        "account_id": 7, "email": "member@example.test", "purpose": "plan-check-team", "rotation_index": 1,
    }
    case.route.release.assert_called_once_with("team_auth_timeout", fault=True)
    replacement.release.assert_called_once_with("completed")
    failed.session.close.assert_called_once()
    ready.session.close.assert_called_once()
    case.authenticate.assert_not_called()
    case.preflight.assert_not_called()
    case.cache_save.assert_not_called()
    case.account_save.assert_not_called()


def test_second_timeout_keeps_both_attempts_and_stops_recovery(case):
    case.account["access_token"] = fixture.token()
    sessions = [fixture.HttpSession([wreq.exceptions.TimeoutError("合成超时")]) for _ in range(2)]
    case.sessions = list(sessions)
    acquire, replacement = routes(case)
    with pytest.raises(TeamRemoteError) as caught:
        with TeamAuthenticator().open(7, "team-a"):
            pytest.fail("两条线路都超时必须返回失败")
    error = caught.value
    assert error.code == "team_auth_network_failed"
    assert error.details["curl_error_code"] == 28
    assert error.details["response_observed"] is False
    assert [item["curl_error_code"] for item in error.details["auth_attempts"]] == [28, 28]
    assert all(item["auth_stage"] == "token_probe" for item in error.details["auth_attempts"])
    assert acquire.call_count == 2
    case.route.release.assert_called_once_with("team_auth_timeout", fault=True)
    replacement.release.assert_called_once_with("team_auth_timeout", fault=True)
    for session in sessions:
        session.session.close.assert_called_once()
    case.authenticate.assert_not_called()
    case.preflight.assert_not_called()


@pytest.mark.parametrize("http_status", [401, 403])
def test_http_rejection_does_not_rotate_readonly_route(case, http_status):
    case.account["access_token"] = fixture.token()
    case.sessions = [fixture.HttpSession([fixture.response({}, http_status)])]
    acquire, replacement = routes(case)
    with pytest.raises(TeamRemoteError) as caught:
        with TeamAuthenticator().open(7, "team-a", reuse_only=True):
            pytest.fail("未验证的会话不能继续")
    assert caught.value.code == "team_auth_required"
    assert acquire.call_count == 1
    replacement.release.assert_not_called()
    case.authenticate.assert_not_called()


def test_wrapped_cancellation_during_probe_does_not_retry(case):
    case.account["access_token"] = fixture.token()
    cancellation = OperationCancelled("用户停止")
    error = RuntimeError("合成包装错误")
    error.__cause__ = cancellation
    case.sessions = [fixture.HttpSession([error])]
    acquire, replacement = routes(case)
    with pytest.raises(OperationCancelled) as caught:
        with TeamAuthenticator().open(7, "team-a"):
            pytest.fail("取消后不能继续")
    assert caught.value is cancellation
    assert acquire.call_count == 1
    replacement.release.assert_not_called()
    case.authenticate.assert_not_called()


def test_caller_readonly_looking_timeout_after_yield_does_not_replay(case):
    case.account["access_token"] = fixture.token()
    case.sessions = [fixture.HttpSession([fixture.response({"accounts": {}})])]
    acquire, replacement = routes(case)
    error = TeamRemoteError("team_auth_network_failed", details={
        "request_method": "GET", "request_path": "/api/auth/session",
        "curl_error_code": 28, "response_observed": False,
    })
    with pytest.raises(TeamRemoteError) as caught:
        with TeamAuthenticator().open(7, "team-a"):
            raise error
    assert caught.value is error
    assert acquire.call_count == 1
    replacement.release.assert_not_called()
    case.authenticate.assert_not_called()


def test_timeout_with_observed_response_does_not_rotate_route(case):
    case.account["access_token"] = fixture.token()
    error = wreq.exceptions.TimeoutError("合成响应读取超时")
    error.response = SimpleNamespace(status_code=200)
    case.sessions = [fixture.HttpSession([error])]
    acquire, replacement = routes(case)
    with pytest.raises(TeamRemoteError) as caught:
        with TeamAuthenticator().open(7, "team-a"):
            pytest.fail("部分响应超时保留原始分类")
    assert caught.value.details["response_observed"] is True
    assert acquire.call_count == 1
    replacement.release.assert_not_called()
    case.authenticate.assert_not_called()
