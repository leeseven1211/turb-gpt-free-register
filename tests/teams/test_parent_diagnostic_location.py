"""Team 固定子执行的失败位置和旧错误字段向父链传递。"""
from copy import deepcopy
from types import SimpleNamespace

import pytest

from core.operations.diagnostics.normalize import normalize_diagnostic
from core.operations.errors import classify_task_error
from core.teams import diagnostics, execution_common, join_execution


def _run(*, task_id=19, run_id=32, parent_id=9, stage="cookie_token_probe", ready=True):
    observed = diagnostics.failure({
        "code": "team_auth_network_failed", "auth_stage": stage,
        "auth_diagnostics": {"request_method": "GET", "request_path": "/api/auth/session",
                             "failure_kind": "transport_error", "exception_type": "TimeoutError",
                             "curl_error_code": 28, "response_observed": False},
    }, "member_auth", exception=TimeoutError())
    context = {"task_id": task_id, "run_id": run_id, "task_type": "team_accept",
               "execution_id": f"execution-{run_id}", "status": "failed"}
    return {"id": run_id, "task_id": task_id, "parent_task_id": parent_id, "status": "failed",
            "task_type": "team_accept", "source_system": "team_management", "team_id": 4,
            "execution_id": context["execution_id"], "diagnostic_revision": 2,
            "diagnostic_state": "ready" if ready else "stale",
            "diagnostic": normalize_diagnostic(context=context, observation=observed, evidence=[], legacy={}),
            "error_code": "team_auth_transport_timeout",
            "result_summary": {"error_code": "team_auth_network_failed", "stage": "member_auth"},
            "data": {"parent_run_id": 17, "team_id": 4, "invitation_id": 5, "intent_fence": 7}}


def _context():
    return SimpleNamespace(task_id=9, run_id=17, task_type="team_join", run={"data": {
        "team_id": 4, "invitation_id": 5, "intent_fence": 7, "accept_run_id": 32, "accept_task_id": 19,
    }})


def _normalize_parent(observation, *, task_id=9, run_id=17, task_type="team_join"):
    return normalize_diagnostic(context={"task_id": task_id, "run_id": run_id, "task_type": task_type,
        "execution_id": f"execution-{run_id}", "status": "failed"}, observation=observation,
        evidence=[], legacy={})


def test_fixed_child_location_survives_parent_and_join_request_normalization():
    child = _run()
    original = deepcopy(child)
    parent = _normalize_parent(diagnostics.parent_child(_context(), child, "accept"))
    assert parent["primary"]["reason_code"] == "team_auth_transport_timeout"
    assert parent["primary"]["location"]["stage"] == "cookie_token_probe"
    assert parent["primary"]["location"]["operation"] == "team_auth"
    assert parent["primary"]["location"]["evidence_ref"] is None
    assert parent["related_causes"][0]["evidence_ref"]["run_id"] == "32"
    assert child == original

    current = {**child, "id": 17, "task_id": 9, "task_type": "team_join",
               "execution_id": "execution-17", "diagnostic": parent}
    observation = diagnostics.aggregate_observation([diagnostics.item_for_child(current)],
        detail_ref=diagnostics.detail_reference("child_runs", 8, 16), component="team")
    root = _normalize_parent(observation, task_id=8, run_id=16, task_type="team_join_request")
    assert root["primary"]["location"]["stage"] == "cookie_token_probe"
    assert root["related_causes"][0]["evidence_ref"]["run_id"] == "17"


@pytest.mark.parametrize("other_stage", ["cookie_session", None])
def test_same_reason_with_different_or_missing_positions_does_not_guess(other_stage):
    other = _run(task_id=20, run_id=33, stage=other_stage or "cookie_token_probe")
    if other_stage is None:
        other["diagnostic"]["primary"]["location"] = None
    observation = diagnostics.aggregate_observation([
        diagnostics.item_for_child(_run()), diagnostics.item_for_child(other),
    ], detail_ref=None, component="team")
    assert observation["primary"]["reason_code"] == "team_auth_transport_timeout"
    assert observation["primary"]["location"] is None
    assert observation["aggregate"]["counts"]["failed"] == 2


def test_matching_positions_allow_shared_stage_without_claiming_one_child_request():
    rows = [diagnostics.item_for_child(_run()), diagnostics.item_for_child(_run(task_id=20, run_id=33))]
    observation = diagnostics.aggregate_observation(rows, detail_ref=None, component="team")
    assert observation["primary"]["location"]["stage"] == "cookie_token_probe"
    assert observation["primary"]["location"]["evidence_ref"] is None
    assert len(observation["aggregate"]["reason_groups"][0]["samples"]) == 2


def test_legacy_failure_without_child_reference_prevents_shared_location():
    observation = diagnostics.aggregate_observation([
        diagnostics.item_for_child(_run()), {"status": "failed", "reason_code": "team_auth_transport_timeout"},
    ], detail_ref=None, component="team")
    assert observation["primary"]["reason_code"] == "team_auth_transport_timeout"
    assert observation["primary"]["location"] is None


def test_unbound_or_stale_child_cannot_supply_a_position(monkeypatch):
    unbound = _run(run_id=33)
    assert diagnostics.parent_child(_context(), unbound, "accept")["primary"]["location"] is None
    monkeypatch.setattr(diagnostics, "selected_runs", lambda ids: {})
    observation = diagnostics.parent_child(_context(), _run(ready=False), "accept")
    assert observation["primary"]["location"] is None


@pytest.mark.parametrize("bound_child", [True, False])
def test_join_parent_keeps_safe_failure_context_for_legacy_classifier(monkeypatch, bound_child):
    child = _run()
    child["result_summary"].update({
        "cause_code": "team_auth_network_failed", "failure_stage": "member_auth",
        "auth_stage": "cookie_token_probe", "auth_diagnostics": {
            "request_method": "GET", "request_path": "/backend-api/accounts/check/v4-2023-04-27",
            "failure_kind": "transport_error", "exception_type": "TimeoutError",
            "curl_error_code": 28, "response_observed": False, "authorization": "不得复制的凭据",
        }, "access_token": "不得复制的凭据", "error_info": {"message": "不得复制的私有原文"},
    })
    invitation = {"execution_fence": 7, "last_run_id": 17, "invitation_state": "pending",
                  "membership_state": "none"}
    store = SimpleNamespace(get_invitation=lambda *a: invitation, update_invitation=lambda *a, **k: None)
    monkeypatch.setattr(execution_common, "_store", lambda: store)
    monkeypatch.setattr(execution_common, "_team", lambda team_id: {"id": team_id})
    monkeypatch.setattr(execution_common, "_operations", lambda: SimpleNamespace(get_run=lambda run_id: child))
    context = _context()
    if not bound_child:
        context.run["data"]["accept_task_id"] = 99
    context.checkpoint = lambda: None
    result = join_execution._join(context)
    summary = dict(result.summary)
    assert result.status == "failed"
    if not bound_child:
        assert "auth_stage" not in summary
        assert "auth_diagnostics" not in summary
        return
    assert summary["failure_stage"] == "member_auth"
    assert summary["auth_stage"] == "cookie_token_probe"
    assert "access_token" not in summary
    assert "authorization" not in summary["auth_diagnostics"]
    info = classify_task_error(result.error, task_type="team_join", stage="preflight",
                               task_status=result.status, result_summary=summary)
    assert info["cause_code"] == "team_auth_transport_timeout"
    assert info["stage"] == "member_auth"
