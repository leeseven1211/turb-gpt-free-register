"""历史更正只采纳同次执行的确切结果，不按步骤标签猜测。"""
from __future__ import annotations

from copy import deepcopy

import pytest

from core.operations.diagnostics import normalize_diagnostic
from core.operations.diagnostics.correction_rules import propose_historical_correction


MESSAGE = "原 Authenticator 激活结果尚未确认，已保留原密钥"


def run_fixture(**changes):
    value = {"id": 12, "task_id": 7, "run_uuid": "run-12", "task_type": "twofa_setup",
        "execution_id": "execution-12", "status": "failed", "error_code": "account_action_request_unknown",
        "error_message": MESSAGE, "result_summary": {"mutation_submitted": False,
        "remote_receipt_state": "unknown", "cause_code": "account_action_request_unknown", "message": MESSAGE},
        "data": {"failure_event_id": 31, "failure_stage": "network"}}
    value.update(changes)
    return value


def event_fixture(**changes):
    value = {"id": 31, "event_uuid": "event-31", "task_id": 7, "run_id": 12,
        "event_type": "stage.success", "stage": "network", "message": "已分配线路",
        "detail": {"execution_id": "execution-12", "step_state": "success"}}
    value.update(changes)
    return value


def context(run):
    return {**run, "run_id": run["id"]}


def test_pending_is_specific_and_never_borrows_successful_network_as_failure():
    run, events = run_fixture(), [event_fixture()]
    original = deepcopy((run, events))
    proposal = propose_historical_correction(run, events)
    assert proposal["kind"] == "certain"
    assert proposal["diagnostic"]["last_success"]["evidence_ref"]["event_id"] == "31"
    assert proposal["rule_id"] == "twofa_prior_activation_unconfirmed"
    diagnostic = normalize_diagnostic(context=context(run), observation=proposal["diagnostic"], evidence=events, legacy=run)
    assert diagnostic["origin"] == "correction"
    assert diagnostic["primary"]["reason_code"] == "twofa_prior_activation_unconfirmed"
    assert diagnostic["primary"]["location"]["operation"] == "twofa_candidate_check"
    assert diagnostic["primary"]["location"]["step_id"] == "set_twofa"
    assert all(ref.get("event_id") != "31" for ref in diagnostic["primary"]["evidence"]["refs"])
    action = next(fact for fact in diagnostic["actions"] if fact["operation"] == "mfa_activate")
    assert (action["submission"], action["response"], action["business_result"], action["local_result"]) == (
        "not_submitted", "not_applicable", "not_applicable", "not_attempted")
    assert diagnostic["last_success"]["stage"] == "network"
    assert diagnostic["related_causes"][0]["relation"] == "historical"
    assert diagnostic["related_causes"][0]["run_id"] is None
    assert (run, events) == original


@pytest.mark.parametrize("submitted", [True, None, "false", 0])
def test_pending_requires_exact_false_not_truthiness(submitted):
    run = run_fixture()
    run["result_summary"]["mutation_submitted"] = submitted
    assert propose_historical_correction(run, []) is None


@pytest.mark.parametrize("changes", [
    {"message": "本次请求尚未确认"}, {"message": MESSAGE, "remote_receipt_state": "confirmed"},
    {"message": MESSAGE, "execution_id": "another-execution"}, {"message": MESSAGE, "run_id": 99},
])
def test_pending_rejects_weak_or_conflicting_result(changes):
    run = run_fixture(error_message="结果未确认")
    run["result_summary"].update(changes)
    assert propose_historical_correction(run, []) is None


def test_nested_pending_requires_its_own_submission_fact():
    run = run_fixture(error_message="账号设置失败", task_type="account_setup_retry")
    run["result_summary"] = {"mutation_submitted": False, "step_results": {
        "twofa": {"error_code": "account_action_request_unknown", "message": MESSAGE}}}
    assert propose_historical_correction(run, []) is None
    run["result_summary"]["step_results"]["twofa"]["mutation_submitted"] = False
    assert propose_historical_correction(run, [])["kind"] == "certain"


def test_generic_network_label_never_becomes_pending_and_wrong_task_is_rejected():
    run = run_fixture(error_message="网络请求失败", result_summary={"mutation_submitted": False})
    assert propose_historical_correction(run, []) is None
    assert propose_historical_correction(run_fixture(task_type="codex_refresh"), []) is None
    assert propose_historical_correction(run_fixture(status="success"), []) is None


def test_pending_does_not_override_a_conflicting_current_failed_request():
    event = event_fixture(event_type="request.failed", stage="twofa", error_code="mfa_verify_failed",
        detail={"execution_id": "execution-12", "operation": "mfa_verify", "step_state": "failed"})
    assert propose_historical_correction(run_fixture(), [event]) is None


def test_success_only_retraction_keeps_gap_and_erases_only_failure_location():
    run = run_fixture(error_code=None, error_message="", result_summary={})
    events = [event_fixture()]
    original = deepcopy((run, events))
    proposal = propose_historical_correction(run, events)
    assert proposal["kind"] == "retract_location"
    assert proposal["diagnostic"]["last_success"]["evidence_ref"]["event_id"] == "31"
    diagnostic = normalize_diagnostic(context=context(run), observation=proposal["diagnostic"], evidence=events, legacy=run)
    assert diagnostic["primary"]["location"] is None
    assert diagnostic["primary"]["resolution"] == "missing"
    assert diagnostic["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert diagnostic["primary"]["evidence"]["refs"] == []
    assert diagnostic["last_success"]["stage"] == "network"
    assert (run, events) == original


@pytest.mark.parametrize("event_changes", [
    {"run_id": 99}, {"task_id": 99}, {"event_type": "stage.running"},
    {"detail": {"execution_id": "another-execution", "step_state": "success"}},
    {"detail": {"execution_id": "execution-12", "step_state": "failed"}},
])
def test_retraction_requires_exact_same_run_success_event(event_changes):
    run = run_fixture(error_code=None, error_message="", result_summary={})
    assert propose_historical_correction(run, [event_fixture(**event_changes)]) is None


def test_retraction_needs_explicit_old_failure_reference_not_last_success():
    run = run_fixture(error_code=None, error_message="", result_summary={}, data={"failure_stage": "network"})
    assert propose_historical_correction(run, [event_fixture()]) is None


def test_retraction_yields_to_any_other_current_failure_evidence():
    run = run_fixture(error_code=None, error_message="", result_summary={})
    failure = event_fixture(id=32, event_uuid="event-32", event_type="stage.failed", stage="twofa",
        detail={"execution_id": "execution-12", "step_state": "failed"})
    assert propose_historical_correction(run, [event_fixture(), failure]) is None


def test_success_retraction_preserves_independent_known_reason():
    run = run_fixture(error_code="internal.storage", error_message="数据库写回失败",
        result_summary={"cause_code": "internal.storage"})
    proposal = propose_historical_correction(run, [event_fixture()])
    assert proposal["kind"] == "retract_location"
    diagnostic = normalize_diagnostic(context=context(run), observation=proposal["diagnostic"], evidence=[], legacy=run)
    assert diagnostic["primary"]["reason_code"] == "internal.storage"
    assert diagnostic["primary"]["location"] is None


@pytest.mark.parametrize("changes", [{"status": "success"}, {"ok": True}])
def test_pending_rejects_a_successful_step_even_with_historical_text(changes):
    run = run_fixture(error_message="账号设置失败", task_type="account_setup_retry")
    run["result_summary"] = {"step_results": {"twofa": {"message": MESSAGE,
        "mutation_submitted": False, **changes}}}
    assert propose_historical_correction(run, []) is None


def test_nested_pending_does_not_replace_an_independent_terminal_storage_failure():
    run = run_fixture(error_code="internal.storage", error_message="数据库写回失败", task_type="account_setup_retry")
    run["result_summary"] = {"cause_code": "internal.storage", "step_results": {
        "twofa": {"message": MESSAGE, "mutation_submitted": False}}}
    assert propose_historical_correction(run, []) is None


def test_nested_pending_does_not_guess_priority_between_two_failed_steps():
    run = run_fixture(error_message="账号设置部分失败", task_type="account_setup_retry")
    run["result_summary"] = {"step_results": {
        "password": {"ok": False, "status": "failed", "error_code": "internal.storage"},
        "twofa": {"message": MESSAGE, "mutation_submitted": False}}}
    assert propose_historical_correction(run, []) is None


def test_already_ready_precise_pending_diagnostic_does_not_create_a_new_correction():
    run = run_fixture()
    current = propose_historical_correction(run, [event_fixture()])["diagnostic"]
    current["origin"] = "structured"
    run["diagnostic"] = current
    run["diagnostic_check"] = {"state": "ready"}
    assert propose_historical_correction(run, []) is None


def test_rebinding_stale_pending_keeps_its_confirmed_last_success_reference():
    run = run_fixture()
    current = propose_historical_correction(run, [event_fixture()])["diagnostic"]
    run["diagnostic"] = current
    run["diagnostic_check"] = {"state": "stale"}
    proposal = propose_historical_correction(run, [])
    assert proposal["diagnostic"]["last_success"] == current["last_success"]


def ready_storage_diagnostic(run):
    ref = {"kind": "run_result", "task_id": str(run["task_id"]), "run_id": str(run["id"]),
        "execution_id": run["execution_id"]}
    return normalize_diagnostic(context=context(run), observation={"primary": {
        "reason_code": "internal.storage", "evidence": {"source": "structured", "refs": [ref]}}},
        evidence=[], legacy={})


@pytest.mark.parametrize("pending", [False, True])
def test_ready_independent_reason_without_location_is_not_replaced_by_legacy_pointer_or_pending(pending):
    run = run_fixture() if pending else run_fixture(error_code=None, error_message="", result_summary={})
    run["diagnostic"] = ready_storage_diagnostic(run)
    run["diagnostic_check"] = {"state": "ready"}
    original = deepcopy(run)
    assert propose_historical_correction(run, [event_fixture()]) is None
    assert run == original


def test_retracts_only_bad_canonical_location_and_retains_independent_primary_evidence():
    run = run_fixture(error_code=None, error_message="", result_summary={})
    current = ready_storage_diagnostic(run)
    ref = {"kind": "event", "event_id": "31", "run_id": "12", "task_id": "7"}
    current["primary"]["location"] = {"step_id": "network", "stage": "network", "evidence_ref": ref}
    current["primary"]["evidence"]["refs"].append(ref)
    run.update(diagnostic=current, diagnostic_check={"state": "ready"})
    proposal = propose_historical_correction(run, [event_fixture()])
    assert proposal["kind"] == "retract_location"
    primary = proposal["diagnostic"]["primary"]
    assert primary["reason_code"] == "internal.storage"
    assert primary["resolution"] == "identified"
    assert primary["location"] is None
    assert [ref["kind"] for ref in primary["evidence"]["refs"]] == ["run_result"]


def test_success_event_alone_does_not_keep_an_unsupported_canonical_reason():
    run = run_fixture(error_code=None, error_message="", result_summary={})
    current = ready_storage_diagnostic(run)
    ref = {"kind": "event", "event_id": "31", "run_id": "12", "task_id": "7"}
    current["primary"]["location"] = {"step_id": "network", "stage": "network", "evidence_ref": ref}
    current["primary"]["evidence"]["refs"] = [ref]
    run.update(diagnostic=current, diagnostic_check={"state": "ready"})
    proposal = propose_historical_correction(run, [event_fixture()])
    assert proposal["diagnostic"]["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    assert proposal["diagnostic"]["primary"]["location"] is None


@pytest.mark.parametrize("nested", [False, True])
@pytest.mark.parametrize("conflict", [
    {"scope": {"execution_id": "old-execution"}}, {"scope": {"run_id": "999"}},
    {"scope": {"attempt_id": "old-attempt"}}, {"relation": "historical"},
    {"relation": "recovered"}, {"relation": "child"}, {"relation": "cleanup"},
    {"scope": {"relation": "historical"}}, {"child_run_id": "999"},
])
def test_pending_rejects_nested_identity_and_secondary_result_relationships(nested, conflict):
    record = {"message": MESSAGE, "mutation_submitted": False, **conflict}
    run = run_fixture(error_message="账号设置失败", task_type="account_setup_retry",
        result_summary={"step_results": {"twofa": record}} if nested else record)
    assert propose_historical_correction(run, []) is None


def test_pending_can_correct_a_canonical_reason_supported_only_by_the_bad_success_event():
    run = run_fixture()
    current = ready_storage_diagnostic(run)
    ref = {"kind": "event", "event_id": "31", "run_id": "12", "task_id": "7"}
    current["primary"]["location"] = {"step_id": "network", "stage": "network", "evidence_ref": ref}
    current["primary"]["evidence"]["refs"] = [ref]
    run.update(diagnostic=current, diagnostic_check={"state": "ready"})
    proposal = propose_historical_correction(run, [event_fixture()])
    assert proposal["kind"] == "certain"
    assert proposal["diagnostic"]["primary"]["reason_code"] == "twofa_prior_activation_unconfirmed"


@pytest.mark.parametrize("conflict", [{"scope": {"execution_id": "foreign"}}, {"relation": "historical"}])
def test_success_location_retraction_does_not_reuse_a_foreign_summary_reason(conflict):
    run = run_fixture(error_code=None, error_message="", result_summary={"cause_code": "internal.storage", **conflict})
    proposal = propose_historical_correction(run, [event_fixture()])
    assert proposal["kind"] == "retract_location"
    assert proposal["diagnostic"]["primary"]["reason_code"] == "task_failure_diagnostics_missing"
    # 维护清单和持久化都会再次规范化，旧摘要不能在后续边界重新取得主因决定权。
    persisted = normalize_diagnostic(context=context(run), observation=proposal["diagnostic"],
        evidence=[event_fixture()], legacy=run)
    assert persisted["primary"]["reason_code"] == "task_failure_diagnostics_missing"


@pytest.mark.parametrize("confirmed", [
    {"submission": "submitted"}, {"response": "received"},
    {"business_result": "confirmed_success"}, {"business_result": "confirmed_failure"},
    {"local_result": "saved"}, {"local_result": "save_failed"},
])
def test_pending_does_not_replace_any_confirmed_ready_action_axis(confirmed):
    run = run_fixture()
    ref = {"kind": "run_result", "task_id": "7", "run_id": "12", "execution_id": "execution-12"}
    current = normalize_diagnostic(context=context(run), observation={
        "primary": {"reason_code": "task_failure_diagnostics_missing"},
        "actions": [{"operation": "mfa_activate", "evidence_ref": ref, **confirmed}],
    }, evidence=[], legacy={})
    run.update(diagnostic=current, diagnostic_check={"state": "ready"})
    original = deepcopy(run)
    assert propose_historical_correction(run, []) is None
    assert run == original


@pytest.mark.parametrize("unconfirmed", [
    {}, {"submission": "not_submitted"}, {"response": "not_applicable"},
    {"business_result": "unconfirmed"}, {"business_result": "not_applicable"},
    {"local_result": "not_attempted"},
])
def test_pending_can_refine_ready_unknown_or_matching_action_facts(unconfirmed):
    run = run_fixture()
    ref = {"kind": "run_result", "task_id": "7", "run_id": "12", "execution_id": "execution-12"}
    current = normalize_diagnostic(context=context(run), observation={
        "primary": {"reason_code": "task_failure_diagnostics_missing"},
        "actions": [{"operation": "mfa_activate", "evidence_ref": ref, **unconfirmed}],
    }, evidence=[], legacy={})
    run.update(diagnostic=current, diagnostic_check={"state": "ready"})
    proposal = propose_historical_correction(run, [])
    assert proposal["kind"] == "certain"
    assert proposal["diagnostic"]["primary"]["reason_code"] == "twofa_prior_activation_unconfirmed"
    action = proposal["diagnostic"]["actions"][0]
    assert (action["submission"], action["response"], action["business_result"], action["local_result"]) == (
        "not_submitted", "not_applicable", "not_applicable", "not_attempted")
