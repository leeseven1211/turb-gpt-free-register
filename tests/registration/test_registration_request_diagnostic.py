"""注册诊断只关联同一请求且身份匹配的证据。"""

from copy import deepcopy

import pytest


def test_previous_or_different_route_is_not_joined_to_current_request():
    from core.operations.diagnostics.adapters.registration import registration_observation

    prior = {"operation": "preauth", "http_status": 403, "response_received": True,
             "transport_kind": "", "replay_safe": True}
    result = {
        "cause_code": "account_create_invalid_state",
        "registration_diagnostics": {"operation": "profile_submit", "failure_stage": "profile", "http_status": 409,
                                     "failure_kind": "http_error", "auth_error": {"code": "invalid_state"}},
        "route_failure": prior,
        "registration_recovery_audit": [{"route_failure": prior}],
    }
    diagnostic = registration_observation(result, status="failed", driver="protocol_oss_2", route_attempt_no=2)
    problem = diagnostic["primary"]
    assert problem["reason_code"] == "account_create_invalid_state"
    assert problem["location"]["operation"] == "profile_submit"
    assert problem["evidence"]["http_status"] == 409
    assert diagnostic["related_causes"][0]["reason_code"] == "protocol_auth_http_failed"


def test_historical_registration_does_not_join_distinct_requests_at_the_same_operation():
    from core.operations.diagnostics.adapters.registration import historical_observation

    result = historical_observation({
        "id": 2, "task_id": 1, "execution_id": "current", "status": "failed", "task_type": "registration",
        "result_summary": {
            "registration_diagnostics": {"operation": "profile_submit", "failure_stage": "profile",
                                         "request_id": "current-profile", "failure_kind": "unknown"},
            "route_failure": {"operation": "profile_submit", "transport_kind": "timeout",
                              "response_received": False, "replay_safe": False, "request_id": "older-profile"},
        },
    })
    assert not result["actions"]
    assert "transport_kind" not in result["primary"]["evidence"]


@pytest.mark.parametrize("source_identity,expect_action", [
    ({"request_id": "current-profile", "route_attempt_no": 2}, True),
    ({"request_id": "other-profile", "route_attempt_no": 2}, False),
    ({"request_id": "current-profile", "route_attempt_no": 3}, False),
    ({"request_id": "current-profile", "operation": "password_create"}, False),
    ({"route_attempt_no": 2}, False),
])
@pytest.mark.parametrize("identity_in_scope", [False, True])
def test_operation_and_registration_sources_merge_request_facts_only_when_request_matches(
    source_identity, expect_action, identity_in_scope,
):
    from core.operations.diagnostics.adapters.registration import historical_observation

    operation = {
        "id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
        "execution_id": "operation-execution", "registration_execution_id": "registration-execution",
        "attempt_id": 3, "status": "failed", "task_type": "registration",
        "result_summary": {"registration_diagnostics": {
            "request_id": "current-profile", "operation": "profile_submit", "failure_stage": "profile",
            "failure_kind": "unknown", "route_attempt_no": 2,
            "scope": {"run_id": 2, "execution_id": "operation-execution"},
        }},
        "registration_source": {
            "id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-execution", "status": "failed",
            "result_summary": {"cause_code": "protocol_auth_transport_failed", "route_failure": {
                "operation": "profile_submit", "transport_kind": "timeout", **source_identity,
                "response_received": False, "replay_safe": False,
                "scope": {"run_id": 88, "execution_id": "registration-execution"},
            }},
        },
    }
    if identity_in_scope:
        for facts in (operation["result_summary"]["registration_diagnostics"],
                      operation["registration_source"]["result_summary"]["route_failure"]):
            for key in ("request_id", "route_attempt_no"):
                if key in facts:
                    facts["scope"][key] = facts.pop(key)
    before = deepcopy(operation)
    result = historical_observation(operation)
    assert bool(result["actions"]) is expect_action
    assert (result["primary"]["evidence"].get("transport_kind") == "timeout") is expect_action
    assert result["primary"]["reason_code"] == (
        "protocol_auth_transport_failed" if expect_action else "protocol_failure_evidence_missing"
    )
    assert result["primary"]["location"]["operation"] == "profile_submit"
    assert result["primary"]["location"]["request_id"] is None
    assert operation == before


def test_operation_and_registration_sources_keep_distinct_valid_request_facts_separate():
    from core.operations.diagnostics.adapters.registration import historical_observation

    operation = {
        "id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
        "execution_id": "operation-execution", "registration_execution_id": "registration-execution",
        "attempt_id": 3, "status": "failed", "task_type": "registration",
        "result_summary": {"registration_diagnostics": {
            "request_id": "current-profile", "operation": "profile_submit", "failure_stage": "profile",
            "failure_kind": "unknown",
        }},
        "registration_source": {
            "id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-execution", "status": "failed",
            "result_summary": {"registration_diagnostics": {
                "request_id": "other-profile", "operation": "profile_submit", "failure_stage": "profile",
                "failure_kind": "transport_error", "exception_type": "TimeoutError",
            }},
        },
    }
    result = historical_observation(operation)
    assert result["primary"]["reason_code"] == "protocol_failure_evidence_missing"
    assert not result["actions"]


@pytest.mark.parametrize("code_key", ["cause_code", "error_code"])
@pytest.mark.parametrize("reason_in_current", [False, True])
def test_operation_and_registration_sources_do_not_attach_unowned_reason_to_request(code_key, reason_in_current):
    from core.operations.diagnostics.adapters.registration import historical_observation

    request = {"registration_diagnostics": {
        "request_id": "current-profile", "operation": "profile_submit", "failure_stage": "profile",
        "failure_kind": "unknown",
    }}
    reason = {code_key: "account_deactivated"}
    result = historical_observation({
        "id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
        "execution_id": "operation-execution", "registration_execution_id": "registration-execution",
        "attempt_id": 3, "status": "failed", "task_type": "registration",
        "result_summary": reason if reason_in_current else request,
        "registration_source": {
            "id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-execution", "status": "failed",
            "result_summary": request if reason_in_current else reason,
        },
    })
    assert result["primary"]["reason_code"] == (
        "account.deactivated" if reason_in_current else "protocol_failure_evidence_missing"
    )
    assert (result["primary"]["location"] is None) is reason_in_current
    assert not result["actions"]


def test_bad_optional_route_evidence_does_not_break_valid_current_reason():
    from core.operations.diagnostics.adapters.registration import registration_observation

    raw = {"operation": "preauth", "http_status": None, "response_received": False,
           "transport_kind": ["private-value"], "replay_safe": True}
    diagnostic = registration_observation(
        {"cause_code": "sentinel_rs_binary_unavailable", "route_failure": raw,
         "registration_recovery_audit": [{"route_failure": {"operation": ["bad"]}}, {"route_failure": raw}]},
        status="failed", driver="sentinel_rs",
    )
    assert diagnostic["primary"]["reason_code"] == "sentinel_rs_binary_unavailable"
    assert not diagnostic["related_causes"]
    assert "private-value" not in repr(diagnostic)
