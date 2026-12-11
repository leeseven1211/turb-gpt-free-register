"""Team 真实结果边界与聚合代际回归。"""
from types import SimpleNamespace

import pytest

from core.teams import execution_common, execution_recovery, join_request_execution
from core.teams import execution
from core.teams.errors import TeamError


def test_leaf_unknown_preserves_remote_http_and_rejects_unconfirmed_result():
    ctx = SimpleNamespace(report=lambda **kwargs: None, task_type="team_invite", run_id=17, task_id=9)
    error = TeamError("team_remote_http_failed", details={"http_status": 502, "response_observed": True})
    result = execution._failure(ctx, error, "invite", remote_started=True)
    assert result.status == "request_unknown"
    assert result.summary["error_code"] == "team_remote_http_failed"
    diagnostic = result.as_dict().get("diagnostic") or {}
    assert (diagnostic.get("primary") or {}).get("reason_code") == "team_remote_http_failed"
    assert diagnostic["primary"]["evidence"]["http_status"] == 502


def test_parent_all_join_failures_keep_legacy_partial_without_double_count(monkeypatch):
    rows = [
        {"ordinal": 0, "status": "failed", "error_code": "team_permission_denied"},
        {"ordinal": 1, "status": "failed", "error_code": "team_invite_rejected"},
    ]
    store = SimpleNamespace(
        update_join_request=lambda *args, **kwargs: None, get_pending_join_items=lambda *args, **kwargs: [],
        get_join_request=lambda *args: {"counts": {"failed_count": 1}},
        summarize_join_execution=lambda *args: {"active_count": 0, "failed_count": 2},
    )
    monkeypatch.setattr(execution_common, "_store", lambda: store)
    monkeypatch.setattr(join_request_execution, "_join_result_items", lambda *args: rows, raising=False)
    ctx = SimpleNamespace(run={"data": {"team_id": 4, "request_id": 5}}, task_id=9, run_id=17,
                          checkpoint=lambda: None, report=lambda **event: None)
    result = execution._join_request(ctx)
    assert result.status == "partial_success"
    aggregate = (result.as_dict().get("diagnostic") or {}).get("aggregate") or {}
    assert aggregate.get("observed_outcome") == "all_failed"
    assert aggregate["counts"]["failed"] == aggregate["counts"]["total"] == 2


@pytest.mark.parametrize(("child_parent", "expected"), [(17, "network_dns_failed"), (16, None)])
def test_identity_uses_current_parent_exact_child_before_unknown_return(monkeypatch, child_parent, expected):
    child = {"id": 32, "task_id": 19, "task_type": "team_probe", "source_system": "team_management",
             "parent_task_id": 9, "status": "attention_required", "account_id": 1,
             "result_summary": {"cause_code": "network_dns_failed"},
             "data": {"coordinator_run_id": child_parent, "coordinator_task_id": 9, "probe_id": 8}}
    ctx = SimpleNamespace(run={"data": {"probe_id": 8, "identity_task_id": 19, "identity_run_id": 32}},
                          task_type="team_probe", task_id=9, run_id=17, checkpoint=lambda: None)
    monkeypatch.setattr(execution_common, "_operations", lambda: SimpleNamespace(get_run=lambda run_id: child))
    result = execution._identity_coordinator(ctx)
    assert result.status == "request_unknown"
    diagnostic = result.as_dict().get("diagnostic")
    assert diagnostic is not None
    causes = diagnostic.get("related_causes", [])
    if expected:
        assert [(row["reason_code"], row["run_id"]) for row in causes] == [(expected, "32")]
    else:
        assert not causes


def test_leaf_auth_request_identifies_password_timeout_and_separates_write():
    error = TeamError("team_auth_required", details={
        "auth_stage": "login_password", "cause_code": "password_result_unknown",
        "auth_diagnostics": {"operation": "password_verify", "curl_error_code": 28, "failure_kind": "transport_error",
                             "response_observed": False, "exception_type": "Timeout"},
    })
    result = execution._failure(SimpleNamespace(report=lambda **event: None), error, "member_auth")
    primary = result.as_dict()["diagnostic"]["primary"]
    assert primary["reason_code"] == "password_verify_transport_timeout"
    assert primary["location"]["stage"] == "login_password"
    assert primary["location"]["operation"] == "password_verify"


def test_outbox_failure_retains_gateway_exception_identity_and_detail(monkeypatch):
    error = TeamError("team_store_unavailable", "合成持久化错误")
    def fail(**kwargs):
        raise error
    monkeypatch.setattr(execution_recovery, "reconcile_execution_projections", fail)
    with pytest.raises(TeamError) as caught:
        execution._drain(SimpleNamespace(checkpoint=lambda: None, report=lambda **event: None))
    assert caught.value is error
    assert (getattr(error, "operation_diagnostic", {}).get("primary") or {}).get("reason_code") == "team_store_unavailable"
