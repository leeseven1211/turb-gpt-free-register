"""Team 外层认证诊断的离线错误投影回归。"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from core.operations.errors import classify_task_error
from core.operations.error_labels import short_error_label
from core.teams.auth import TeamRemoteError
from core.teams.execution import _error_info, _failure


AUTH_DIAGNOSTICS = {
    "operation": "password_verify",
    "failure_kind": "transport_error",
    "exception_type": "Timeout",
    "curl_error_code": 28,
    "response_observed": False,
}


def _authentication_error():
    return TeamRemoteError("team_auth_required", "账号登录尚未完成", details={
        "auth_diagnostics": dict(AUTH_DIAGNOSTICS),
        "auth_stage": "login_password",
        "cause_code": "password_result_unknown",
    })


def test_error_info_preserves_authentication_cause_and_substage():
    info = _error_info(_authentication_error(), "member_leave")

    assert info["code"] == "team_auth_required"
    assert info["stage"] == "member_leave"
    assert info.get("auth_stage") == "login_password"
    assert info.get("cause_code") == "password_result_unknown"
    assert info.get("auth_diagnostics") == AUTH_DIAGNOSTICS


def test_error_info_preserves_http_status_attribute_for_authentication_rejection():
    error = TeamRemoteError("team_auth_required", "账号会话暂无法核验", http_status=403, details={
        "request_method": "GET",
        "request_path": "/api/auth/session",
        "response_observed": True,
    })

    info = _error_info(error, "member_leave")

    assert info["code"] == "team_auth_required"
    assert info.get("request_diagnostics") == {
        "request_method": "GET",
        "request_path": "/api/auth/session",
        "response_observed": True,
        "http_status": 403,
    }


@pytest.mark.parametrize(("remote_started", "expected_status"), [
    (False, "failed"),
    (True, "request_unknown"),
])
def test_failure_summary_exposes_authentication_diagnostics_to_existing_classifier(remote_started, expected_status):
    events = []
    context = SimpleNamespace(report=lambda **event: events.append(event))

    result = _failure(context, _authentication_error(), "member_leave",
                      data={"member_id": 17}, remote_started=remote_started)

    assert result.status == expected_status
    assert result.summary["member_id"] == 17
    assert result.summary["stage"] == "member_leave"
    assert result.summary.get("cause_code") == "password_result_unknown"
    assert result.summary.get("auth_diagnostics") == AUTH_DIAGNOSTICS
    assert events[0]["stage"] == "member_leave"
    info = classify_task_error(
        result.error, task_type="team_member_leave", stage="member_leave",
        error_code=result.summary["error_code"], result_summary=dict(result.summary),
        task_status=result.status,
    )
    assert info["cause_code"] == "password_verify_transport_timeout"
    assert info["stage"] == "member_leave"


@pytest.mark.parametrize("diagnostic_field", ["request_diagnostics", "auth_diagnostics"])
def test_team_token_probe_connect_failure_identifies_curl_7_and_request_path(diagnostic_field):
    path = "/backend-api/accounts/check/v4-2023-04-27"
    diagnostics = {
        "source": "account",
        "auth_stage": "token_probe",
        "request_method": "GET",
        "request_path": path,
        "failure_kind": "transport_error",
        "exception_type": "ConnectionError",
        "curl_error_code": 7,
        "response_observed": False,
    }
    info = classify_task_error(
        "团队认证网络失败", task_type="team_member_leave", stage="member_leave",
        error_code="team_auth_network_failed", task_status="failed",
        result_summary={"error_code": "team_auth_network_failed", "auth_stage": "token_probe",
                        diagnostic_field: diagnostics},
    )

    assert info["stage"] == "member_leave"
    assert "连接建立失败" in info.get("cause_summary", "")
    assert path in info.get("cause_summary", "")
    assert "连接" in short_error_label(info)
    assert short_error_label(info) != "团队认证网络失败"


@pytest.mark.parametrize("diagnostic_field", ["request_diagnostics", "auth_diagnostics"])
def test_team_token_probe_revoked_token_identifies_http_401_and_request_path(diagnostic_field):
    path = "/backend-api/accounts/check/v4-2023-04-27"
    diagnostics = {
        "source": "account",
        "auth_stage": "token_probe",
        "request_method": "GET",
        "request_path": path,
        "http_status": 401,
        "remote_code": "token_revoked",
        "response_observed": True,
    }
    info = classify_task_error(
        "需要团队认证", task_type="team_member_leave", stage="member_leave",
        error_code="team_auth_required", task_status="failed",
        result_summary={"error_code": "team_auth_required", "cause_code": "token_revoked",
                        "auth_stage": "token_probe", diagnostic_field: diagnostics},
    )

    assert info["stage"] == "member_leave"
    assert "AT" in info.get("cause_summary", "")
    assert "撤销" in info.get("cause_summary", "")
    assert "401" in info.get("cause_summary", "")
    assert path in info.get("cause_summary", "")
    assert "撤销" in short_error_label(info)


@pytest.mark.parametrize("task_type", ["registration", "token_refresh"])
@pytest.mark.parametrize("diagnostic_field", ["request_diagnostics", "auth_diagnostics"])
def test_team_token_probe_diagnostics_do_not_change_other_task_classification(task_type, diagnostic_field):
    arguments = {"task_type": task_type, "stage": "preflight", "error_code": "team_auth_required",
                 "task_status": "failed"}
    baseline = classify_task_error("", **arguments)
    with_team_diagnostics = classify_task_error("", **arguments, result_summary={
        "auth_stage": "token_probe",
        diagnostic_field: {
            "source": "account", "auth_stage": "token_probe", "request_method": "GET",
            "request_path": "/backend-api/accounts/check/v4-2023-04-27",
            "http_status": 401, "remote_code": "token_revoked", "response_observed": True,
        },
    })

    for field in ("code", "cause_code", "display_code", "cause_summary", "stage"):
        assert with_team_diagnostics.get(field) == baseline.get(field)
