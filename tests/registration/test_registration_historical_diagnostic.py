"""历史注册诊断保留来源、执行身份与已记录结果。"""

import pytest

from core.registration.route_recovery import RegistrationRouteFailure


def test_only_explicit_typed_route_confirms_no_response():
    from core.operations.diagnostics.adapters.registration import registration_observation

    inferred = {
        "registration_diagnostics": {"operation": "otp_validate", "failure_stage": "email_otp",
                                     "failure_kind": "transport_error", "exception_type": "ReadTimeout"},
    }
    first = registration_observation(inferred, status="failed", driver="protocol_oss_2")
    assert not first["actions"]
    assert first["primary"]["evidence"]["transport_kind"] == "timeout"
    confirmed = {**inferred, "route_failure": RegistrationRouteFailure("otp_validate", transport_kind="timeout")}
    second = registration_observation(confirmed, status="failed", driver="protocol_oss_2")
    assert second["actions"][0]["response"] == "not_received"
    assert second["actions"][0]["submission"] == "unobserved"


def test_legacy_interrupted_cli_remains_interrupted_with_a_known_dependency_cause():
    from core.operations.diagnostics.adapters.registration import registration_observation

    error = ModuleNotFoundError("合成私有模块路径不能进入诊断")
    result = registration_observation(None, status="interrupted", driver="protocol_oss_2", error=error)
    assert result["primary"]["reason_code"] == "python_module_missing"
    assert result["primary"]["evidence"]["exception_type"] == "ModuleNotFoundError"
    assert "合成私有模块路径" not in repr(result)


def test_historical_observation_keeps_same_job_attempt_and_driver_execution_namespaces():
    from core.operations.diagnostics.adapters.registration import historical_observation

    operation = {
        "source_system": "registration_jobs", "source_id": "99", "status": "failed",
        "execution_id": "job-uuid", "registration_execution_id": "worker-execution", "attempt_id": 21,
    }
    origin = {
        "job_id": 99, "attempt_id": 21, "status": "failed", "execution_id": "worker-execution",
        "result_summary": {
            "registration_diagnostic_source": {"version": 1, "driver": "protocol_oss_2"},
            "registration_diagnostics": {
                "operation": "otp_validate", "failure_stage": "email_otp", "last_confirmed_stage": "password",
                "failure_kind": "transport_error", "otp_received": True,
            },
        },
    }
    selected = historical_observation({**operation, "registration_source": origin})
    assert selected["primary"]["reason_code"] == "protocol_post_otp_transport_failed"
    assert selected["last_success"]["stage"] == "password"
    assert "scope" not in selected
    for change in ({"job_id": 100}, {"attempt_id": 22}, {"execution_id": "another-execution"}):
        assert historical_observation({**operation, "registration_source": {**origin, **change}}) is None


def test_historical_sentinel_retains_preflight_and_resource_steps():
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"task_type": "sentinel_maintenance_check", "status": "failed"}
    for code, stage in (("maintenance_cache_changed", "preflight"), ("download_timeout", "sentinel_check")):
        diagnostic = adapt_historical_diagnostic({**run, "result_summary": {"error_code": code}})
        assert diagnostic["primary"]["reason_code"] == code
        assert diagnostic["primary"]["location"]["step_id"] == stage


@pytest.mark.parametrize("container", [None, "registration_diagnostics", "route_failure", "cause_diagnostics"])
@pytest.mark.parametrize("identity", [
    {"run_id": 999}, {"scope": {"execution_id": "foreign"}}, {"scope": {"attempt_id": 999}},
    {"relation": "historical"}, {"scope": {"relation": "recovered"}},
])
def test_historical_registration_rejects_foreign_or_related_fact_records(container, identity):
    from core.operations.diagnostics.adapters.registration import historical_observation

    facts = {
        "registration_diagnostics": {"failure_kind": "http_error", "operation": "profile_submit",
                                     "failure_stage": "profile", "http_status": 409,
                                     "auth_error": {"code": "account_deactivated"}},
        "route_failure": {"operation": "profile_submit", "transport_kind": "timeout",
                          "response_received": False, "replay_safe": False},
        "cause_diagnostics": {"http_status": 403, "auth_endpoint": "nextauth_signin",
                              "response_kind": "cloudflare_challenge"},
    }
    summary = {container: {**facts[container], **identity}} if container else {"cause_code": "account_deactivated", **identity}
    if container == "cause_diagnostics":
        summary["cause_code"] = "auth_cloudflare_challenge"
    run = {"id": 2, "task_id": 1, "execution_id": "current", "attempt_id": 3,
           "task_type": "registration", "status": "failed", "result_summary": summary}
    diagnostic = historical_observation(run)
    if container == "cause_diagnostics":
        assert diagnostic["primary"]["reason_code"] == "auth_cloudflare_challenge"
        assert diagnostic["primary"]["location"] is None
        assert "http_status" not in diagnostic["primary"]["evidence"]
    else:
        assert diagnostic is None or diagnostic["primary"] is None
    assert not (diagnostic or {}).get("actions")


@pytest.mark.parametrize("operation_summary", [{}, {"cause_code": "registration_failed"}])
def test_historical_registration_validates_source_summary_in_its_own_execution_domain(operation_summary):
    from core.operations.diagnostics.adapters.registration import historical_observation

    source = {"id": 88, "job_id": 9, "attempt_id": 3, "execution_id": "registration-current", "status": "failed"}
    run = {"id": 2, "task_id": 1, "source_system": "registration_jobs", "source_id": "9",
           "execution_id": "job-uuid", "attempt_id": 3, "registration_execution_id": "registration-current",
           "status": "failed", "task_type": "registration", "result_summary": operation_summary}
    for scope, expected in (({"run_id": 88, "execution_id": "registration-current"}, True),
                            ({"run_id": 2, "execution_id": "job-uuid"}, False),
                            ({"run_id": 88, "job_id": 10}, False)):
        result = historical_observation({**run, "registration_source": {
            **source, "result_summary": {"registration_diagnostics": {
                "scope": scope, "operation": "profile_submit", "failure_stage": "profile",
                "failure_kind": "http_error", "http_status": 409, "auth_error": {"code": "account_deactivated"},
            }},
        }})
        if expected:
            assert result["primary"]["reason_code"] == "protocol_auth_http_failed"
        else:
            assert result is None or result["primary"]["reason_code"] in {"registration_failed", "task_failure_diagnostics_missing"}


def test_recovery_attempt_is_historical_until_its_failed_operation_is_confirmed_recovered():
    from core.operations.diagnostics.adapters.registration import registration_observation

    diagnostic = registration_observation({
        "cause_code": "registration_profile_submission_unresolved", "route_recovery_blocked": True,
        "registration_diagnostics": {"failure_kind": "unknown", "failure_stage": "profile"},
        "registration_recovery_audit": [{"route_failure": {
            "operation": "profile_submit", "transport_kind": "timeout", "response_received": False, "replay_safe": False,
        }}],
    }, status="failed", driver="protocol_oss_2")
    assert diagnostic["related_causes"][0]["relation"] == "historical"


def test_historical_registration_filters_foreign_audit_and_postprocess_independently():
    from core.operations.diagnostics.adapters.registration import historical_observation

    result = historical_observation({
        "id": 2, "task_id": 1, "execution_id": "current", "status": "partial_success",
        "task_type": "registration", "result_summary": {
            "core_persisted": True, "cause_code": "internal.storage",
            "codex": {"status": "failed", "error_code": "account_deactivated", "scope": {"run_id": 999}},
            "twofa": {"status": "failed", "error_code": "mfa_invalid_code"},
            "registration_recovery_audit": [{"scope": {"execution_id": "foreign"},
                "route_failure": {"operation": "profile_submit", "transport_kind": "timeout"}}],
        },
    })
    assert result["primary"]["reason_code"] == "internal.storage"
    assert [issue["reason_code"] for issue in result["issues"]] == ["mfa_invalid_code"]
    assert not result["related_causes"]


def test_historical_registration_does_not_accept_foreign_nested_auth_code_from_audit():
    from core.operations.diagnostics.adapters.registration import historical_observation

    result = historical_observation({
        "id": 2, "task_id": 1, "execution_id": "current", "status": "failed", "task_type": "registration",
        "result_summary": {"cause_code": "internal.storage", "registration_recovery_audit": [{
            "registration_diagnostics": {"operation": "profile_submit", "failure_stage": "profile",
                                         "failure_kind": "http_error", "http_status": 409,
                                         "auth_error": {"code": "invalid_state", "scope": {"run_id": 999}}},
        }]},
    })
    assert all(item["reason_code"] != "account_create_invalid_state" for item in result["related_causes"])


@pytest.mark.parametrize("identity", [{"scope": {"run_id": 999}}, {"relation": "historical"}])
def test_registration_historical_rejection_survives_common_legacy_normalization(identity):
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic
    from core.operations.diagnostics.normalize import normalize_diagnostic

    run = {"id": 2, "run_id": 2, "task_id": 1, "execution_id": "current", "status": "failed",
           "task_type": "registration", "result_summary": {"cause_code": "account_deactivated", **identity}}
    normalized = normalize_diagnostic(context=run, observation=adapt_historical_diagnostic(run), evidence=[], legacy=run)
    assert normalized["primary"]["resolution"] == "missing"
    assert normalized["primary"]["reason_code"] != "account_deactivated"
