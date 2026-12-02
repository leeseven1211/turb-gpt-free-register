"""身份与关系拒绝必须跨历史分发、公共兜底和重复规范化保持有效。"""

from copy import deepcopy

import pytest

from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic
from core.operations.diagnostics.normalize import normalize_diagnostic


def _run(task_type="twofa_setup"):
    return {"id": 2, "run_id": 2, "task_id": 1, "execution_id": "current",
            "task_type": task_type, "status": "failed", "result_summary": {}}


def _normalize_twice(run, evidence=()):
    before = deepcopy((run, evidence))
    first = normalize_diagnostic(context=run, observation=adapt_historical_diagnostic(run, evidence),
                                 evidence=evidence, legacy=run)
    second = normalize_diagnostic(context=run, observation=first, evidence=evidence, legacy=run)
    assert (run, evidence) == before
    return first, second


@pytest.mark.parametrize("container", ["root", "summary", "error_info", "request_diagnostics"])
@pytest.mark.parametrize("invalid", [
    {"scope": {"execution_id": "foreign"}},
    {"execution_id": "current", "scope": {"execution_id": "foreign"}},
    {"relation": "historical"}, {"scope": {"relation": "recovered"}},
    {"relation": "cleanup"}, {"child_run_id": 99},
])
def test_legacy_record_rejection_survives_common_fallback_and_repeated_normalization(container, invalid):
    run = _run("future_task")
    source = {"cause_code": "internal.storage", **deepcopy(invalid)}
    if container == "root":
        legacy = {**source, "error_message": "数据库写入失败"}
    elif container == "summary":
        legacy = {"result_summary": source}
    else:
        if container == "request_diagnostics":
            source = {"operation": "mfa_verify", "http_status": 429, **deepcopy(invalid)}
        legacy = {"result_summary": {container: source}}
    first = normalize_diagnostic(context=run, observation=None, evidence=(), legacy=legacy)
    second = normalize_diagnostic(context=run, observation=first, evidence=(), legacy=legacy)
    for result in (first, second):
        assert result["primary"]["reason_code"] == "task_failure_diagnostics_missing"


@pytest.mark.parametrize("layer", ["summary", "envelope", "saved", "detail"])
@pytest.mark.parametrize("invalid", [
    {"scope": {"execution_id": "foreign"}}, {"relation": "historical"},
    {"scope": {"relation": "recovered"}}, {"relation": "child"}, {"relation": "cleanup"},
])
def test_setup_rejects_foreign_or_secondary_nested_step_records(layer, invalid):
    detail = {"operation": "mfa_verify", "transport_kind": "timeout", "request_id": "request-current"}
    saved = {"status": "failed", "error_code": "account_action_request_unknown", "route_failure": detail,
             "mutation_submitted": False}
    envelope = {"step": "password", "result": saved}
    summary = {"setup_step_results": [envelope]}
    {"summary": summary, "envelope": envelope, "saved": saved, "detail": detail}[layer].update(deepcopy(invalid))
    run = {**_run("account_setup_retry"), "result_summary": summary}
    for result in _normalize_twice(run):
        assert result["primary"]["reason_code"] == "task_failure_diagnostics_missing"
        assert not result["actions"]


@pytest.mark.parametrize("invalid", [
    {"scope": {"execution_id": "foreign"}},
    {"execution_id": "current", "scope": {"execution_id": "foreign"}},
    {"relation": "historical"}, {"scope": {"relation": "cleanup"}},
])
def test_event_nested_request_rejection_cannot_refine_current_failure(invalid):
    event = {"id": 4, "run_id": 2, "event_type": "stage.failed", "stage": "mfa_challenge", "detail": {
        "request_diagnostics": {"operation": "mfa_verify", "http_status": 429, **invalid},
    }}
    for result in _normalize_twice(_run(), [event]):
        assert result["primary"]["reason_code"] == "task_failure_diagnostics_missing"
        assert not result["actions"]


def test_top_level_event_scope_conflict_is_rejected_before_and_after_dispatch():
    event = {"id": 4, "run_id": 2, "scope": {"run_id": 99}, "event_type": "promotion.query.recorded",
             "stage": "plan_check", "detail": {"country": "PL", "ok": False, "status": "failed",
                 "http_status": 403, "error_code": "plan_http_forbidden"}}
    for result in _normalize_twice(_run("plan_check"), [event]):
        assert result["primary"]["reason_code"] == "task_failure_diagnostics_missing"
        assert result["primary"]["location"] is None


@pytest.mark.parametrize("relationship", [
    {"detail": {"scope": {"relation": "historical"}}}, {"child_run_id": 99},
])
def test_nested_or_outer_event_relationship_is_secondary(relationship):
    event = {"id": 4, "run_id": 2, "event_type": "stage.failed", "stage": "twofa",
             "reason_code": "internal.storage", **relationship}
    for result in _normalize_twice(_run(), [event]):
        assert result["primary"]["reason_code"] == "task_failure_diagnostics_missing"
        assert len(result["related_causes"]) == 1
        assert result["related_causes"][0]["relation"] in {"historical", "child"}


def test_explicit_last_success_cannot_restore_a_historical_success_event():
    event = {"id": 4, "run_id": 2, "event_type": "stage.success", "stage": "network",
             "detail": {"relation": "historical"}}
    observation = {"last_success": {"stage": "network", "evidence_ref": {
        "kind": "event", "event_id": 4, "run_id": 2}}}
    for _ in range(2):
        observation = normalize_diagnostic(context=_run(), observation=observation, evidence=[event], legacy={})
        assert observation["last_success"] is None


def test_valid_nested_request_and_weak_unknown_step_keep_their_original_evidence():
    event = {"id": 4, "run_id": 2, "event_type": "stage.failed", "stage": "mfa_challenge", "detail": {
        "request_diagnostics": {"scope": {"run_id": "2", "execution_id": "current", "attempt_id": "3"},
                                "request_id": "request-current", "operation": "mfa_verify", "http_status": 429},
    }}
    for result in _normalize_twice(_run(), [event]):
        assert result["primary"]["reason_code"] == "mfa_verify_http_rate_limited"
        assert result["primary"]["location"]["request_id"] == "request-current"
    run = {"task_type": "account_setup_retry", "status": "failed", "result_summary": {"step_results": {
        "password": {"status": "failed", "error_code": "future_password_reason"},
    }}}
    for result in _normalize_twice(run):
        assert result["primary"]["reason_code"] == "future_password_reason"
        assert result["primary"]["resolution"] == "missing"


@pytest.mark.parametrize("invalid", [{"scope": {"execution_id": "foreign"}}, {"relation": "historical"}])
def test_dispatch_rejects_foreign_or_secondary_root_before_domain_adaptation(invalid):
    run = {**_run("registration"), **invalid, "result_summary": {"cause_code": "account_deactivated"}}
    for result in _normalize_twice(run):
        assert result["primary"]["reason_code"] == "task_failure_diagnostics_missing"


def test_setup_matching_nested_scope_keeps_only_saved_identity_and_request():
    run = {**_run("account_setup_retry"), "attempt_id": 3, "result_summary": {
        "scope": {"task_id": "1"}, "setup_step_results": [{"step": "password", "scope": {"run_id": "2"},
            "result": {"status": "failed", "error_code": "account_action_request_unknown",
                "scope": {"execution_id": "current"}, "route_failure": {
                    "scope": {"attempt_id": "3", "request_id": "request-current", "route_attempt_no": 4},
                    "operation": "mfa_verify", "transport_kind": "timeout",
                }},
        }],
    }}
    for result in _normalize_twice(run):
        primary = result["primary"]
        assert primary["reason_code"] == "mfa_verify_transport_timeout"
        assert primary["location"]["request_id"] == "request-current"
        assert primary["location"]["route_attempt_no"] == 4
        assert primary["location"]["evidence_ref"] == {
            "kind": "run_result", "task_id": "1", "run_id": "2", "execution_id": "current",
            "attempt_id": "3", "request_id": "request-current",
        }
