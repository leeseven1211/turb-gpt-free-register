"""真实 Team 请求边界的响应事实独立于旧控制判定。"""
from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from core.teams import (
    execution, execution_common, invitation_execution, join_execution, member_leave, role_change_member,
    workspace_observation,
)
from core.teams.errors import TeamError


def run_failure(monkeypatch, kind, error, *, authenticate=False):
    team = {"id": 4, "workspace_id": "workspace", "manager_account_id": 1, "manager_revision": 3}
    invitation = {"id": 5, "account_id": 2, "email_snapshot": "member@example.test", "invite_only": kind == "invite",
                  "invitation_state": "none" if kind == "invite" else "pending", "membership_state": "none"}
    data = {"team_id": 4, "workspace_id": "workspace", "manager_account_id": 1, "manager_revision": 3,
            "invitation_id": 5, "intent_fence": 7, "role": "admin",
            "member": {"member_id": 6, "account_id": 1, "remote_user_id": "member"}}
    store = SimpleNamespace(transaction=lambda: nullcontext(None), get_team=lambda *a, **k: team,
        get_invitation=lambda *a, **k: invitation, reserve_capacity=lambda *a, **k: {"reserved": True},
        get_member=lambda *a, **k: {"id": 6}, _lock_account=lambda *a, **k: None)
    receipts = []
    ctx = SimpleNamespace(run={"data": data}, run_id=17, task_id=9, account_id=1, task_type=f"team_{kind}",
        checkpoint=lambda: None, report=lambda **k: None, lease=lambda **k: nullcontext(),
        remote_request_started=lambda *a, **k: None, remote_request_receipt=lambda **k: receipts.append(k))
    def fail(*args, **kwargs):
        raise error
    def leave(*args, **kwargs):
        if not authenticate:
            kwargs["on_authenticated"]()
            kwargs["before_leave"]()
        raise error
    remote = SimpleNamespace(invite=fail, accept=fail, change_member_role=fail, leave_workspace=leave,
                             verify_member=fail if authenticate else lambda *a, **k: {"joined": False, "workspace_id": "workspace"})
    monkeypatch.setattr(execution_common, "_store", lambda: store)
    monkeypatch.setattr(invitation_execution, "_invitation_for_child", lambda c: (team, invitation))
    monkeypatch.setattr(join_execution, "_validate_target", lambda *a: None)
    monkeypatch.setattr(workspace_observation, "_snapshot", lambda *a: {"_snapshot_result": {"members_complete": True, "invitations_complete": True}})
    monkeypatch.setattr(execution_common, "remote_adapter", lambda: remote)
    monkeypatch.setattr(member_leave, "_team", lambda *a, **k: team)
    monkeypatch.setattr(member_leave, "_member", lambda *a, **k: {"id": 6})
    monkeypatch.setattr(member_leave, "_receipt_to_reuse", lambda *a: None)
    monkeypatch.setattr(role_change_member, "_fixed_team", lambda *a, **k: team)
    monkeypatch.setattr(role_change_member, "_eligible_member", lambda *a, **k: None)
    result = {"invite": lambda: execution._invite(ctx), "accept": lambda: execution._accept(ctx),
              "leave": lambda: member_leave._execute_member(ctx, data),
              "role": lambda: role_change_member._execute_member(ctx)}[kind]()
    return result, receipts


@pytest.mark.parametrize("kind", ["invite", "accept", "leave", "role"])
@pytest.mark.parametrize("received", [True, False])
def test_actual_action_keeps_response_separate_from_unknown_business(monkeypatch, kind, received):
    details = {"http_status": 502, "response_observed": True} if received else {"response_observed": False, "curl_error_code": 28}
    error = TeamError("team_remote_http_failed" if received else "network_timeout", details=details)
    result, receipts = run_failure(monkeypatch, kind, error)
    fact = result.as_dict()["diagnostic"]["actions"][0]
    assert fact["submission"] == "submitted"
    assert fact["response"] == ("received" if received else "unobserved")
    assert fact["business_result"] == "unconfirmed"
    assert fact["local_result"] == "unobserved"
    # 原角色控制将 HTTP 错误视为 rejected，诊断不能改写该既有结果。
    expected_rejection = kind == "role" and received
    assert result.status == ("failed" if expected_rejection else "request_unknown")
    assert receipts[-1]["receipt_state"] == ("rejected" if expected_rejection else "unknown")


@pytest.mark.parametrize("kind", ["invite", "accept", "leave", "role"])
def test_authentication_http_does_not_become_business_action_response(monkeypatch, kind):
    error = TeamError("team_auth_required", details={"auth_stage": "token_probe", "auth_diagnostics": {
        "request_path": "/api/auth/session", "http_status": 401, "response_observed": True}})
    result, _ = run_failure(monkeypatch, kind, error, authenticate=True)
    fact = result.as_dict()["diagnostic"]["actions"][0]
    assert fact["submission"] == "not_submitted"
    assert fact["response"] == fact["business_result"] == "not_applicable"


@pytest.mark.parametrize("kind", ["invite", "accept", "role"])
@pytest.mark.parametrize("write_received", [False, True])
@pytest.mark.parametrize("http_status", [403, 502])
def test_read_http_response_is_separate_from_prior_write(monkeypatch, kind, write_received, http_status):
    details = {"request_method": "GET", "request_path": "/backend-api/accounts/workspace/users",
               "http_status": http_status, "response_observed": True}
    if write_received:
        details.update(action_submitted=True, action_response_observed=True)
    code = "team_permission_denied" if http_status == 403 else "team_remote_http_failed"
    result, _ = run_failure(monkeypatch, kind, TeamError(code, details=details))
    fact = result.as_dict()["diagnostic"]["actions"][0]
    assert fact["submission"] == ("submitted" if write_received else "not_submitted")
    assert fact["response"] == ("received" if write_received else "not_applicable")
    assert fact["business_result"] == ("unconfirmed" if write_received else "not_applicable")
