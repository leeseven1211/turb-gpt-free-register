"""依赖完成只更新原父计划中对应的等待项。"""
from unittest.mock import Mock

import pytest

from core.operations.diagnostics.adapters.aggregates import completion_observation, problem
from core.storage.operations import completion_diagnostics, diagnostic_revisions


def observe_revision(monkeypatch, summary, *, child_status="failed", child_result=None, prior=None):
    dep = {"id": 7, "payload": {"parent_run_id": 17}, "child_status": child_status,
           "child_result": child_result or {"run_id": 32}}
    cur = Mock()
    cur.fetchone.side_effect = [dep, None]
    cause = {"relation": "child", "task_id": "19", "run_id": "32", "reason_code": "network_dns_failed",
             "resolution": "identified", "evidence_ref": {"kind": "run_result", "task_id": "19", "run_id": "32"}}
    monkeypatch.setattr(completion_diagnostics, "dependency_item_cur", lambda *a, **k: {"status": child_status, "child_cause": cause})
    captured = []
    monkeypatch.setattr(diagnostic_revisions, "prepare_diagnostic_proposal_cur", lambda *a, **k: captured.append(k) or k)
    monkeypatch.setattr(diagnostic_revisions, "apply_diagnostic_correction_cur", lambda *a, **k: None)
    completion_diagnostics.write_dependency_diagnostic_cur(cur, dependency_id=7, parent={"id": 9},
        parent_run={"id": 17, "status": "partial_success", "result_summary": summary,
                    "diagnostic": prior or completion_observation(summary, status="partial_success")})
    return captured[0]["observation"]


def test_revision_preserves_two_completed_steps_and_same_child(monkeypatch):
    summary = {"required_steps": ["password", "twofa", "refresh_at"], "completed_steps": ["password", "twofa"],
               "awaiting_steps": ["refresh_at"]}
    result = observe_revision(monkeypatch, summary)
    assert result["aggregate"]["counts"] == {"total": 3, "succeeded": 2, "failed": 1, "pending": 0}
    assert result["aggregate"]["observed_outcome"] == "partial_success"
    assert result["related_causes"][0]["run_id"] == "32"
    assert summary["completed_steps"] == ["password", "twofa"]


def test_revision_retains_other_pending_blocked_and_existing_action(monkeypatch):
    summary = {"required_steps": ["password", "twofa", "refresh_at", "codex"], "completed_steps": ["password"],
               "blocked": [{"step": "twofa", "reason_code": "twofa_prior_activation_unconfirmed"}],
               "awaiting_steps": ["refresh_at"], "continuation_steps": ["codex"]}
    prior = completion_observation(summary, status="partial_success")
    prior["actions"] = [{"operation": "password_change", "submission": "submitted", "response": "received",
                         "business_result": "confirmed_success", "local_result": "saved"}]
    prior["issues"].append(problem("internal.storage", component="account"))
    result = observe_revision(monkeypatch, summary, prior=prior)
    assert result["aggregate"]["counts"] == {"total": 4, "succeeded": 1, "failed": 1, "pending": 1, "blocked": 1}
    assert result["actions"] == prior["actions"]
    assert "internal.storage" in {i["reason_code"] for i in result["issues"]}


def test_group_child_does_not_invent_failure_for_each_unreported_step(monkeypatch):
    summary = {"required_steps": ["password", "twofa", "codex"], "awaiting_steps": ["account_setup"],
               "continuation_steps": ["codex"]}
    result = observe_revision(monkeypatch, summary)
    assert result["aggregate"]["counts"] == {"total": 3, "succeeded": 0, "failed": 0, "pending": 3}
    assert result["related_causes"][0]["run_id"] == "32"


@pytest.mark.parametrize("results", [
    {"step_results": {"password": {"status": "success"}, "twofa": {"status": "failed"}}},
    {"setup_step_results": [{"step": "password", "result": {"ok": True}},
                            {"step": "twofa", "result": {"ok": False, "status": "failed"}}]},
])
def test_group_child_uses_explicit_step_results_without_losing_other_steps(monkeypatch, results):
    summary = {"required_steps": ["password", "twofa", "codex"], "awaiting_steps": ["account_setup"],
               "continuation_steps": ["codex"]}
    result = observe_revision(monkeypatch, summary, child_result={"run_id": 32, **results})
    assert result["aggregate"]["counts"] == {"total": 3, "succeeded": 1, "failed": 1, "pending": 1}
