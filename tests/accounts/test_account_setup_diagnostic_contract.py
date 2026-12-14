"""账号设置的独立步骤诊断往返至真实 Run 与详情接口。"""
from tests.storage_support import legacy_compatibility_probes as compat_probes
import logging
import os
from copy import deepcopy
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from flask import Flask
import pytest

from core import db, operation_task_store
from core.accounts import operation_settings, setup_execution
from core.accounts.password_setup.route_recovery import AccountActionRouteError, AccountActionRouteFailure
from core.operations import run_log, task_gateway
from core.storage.operations import legacy_task_store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui import runtime as web_runtime
from webui.routes import operations


def test_checkpoint_resume_cause_remains_classified_through_current_and_historical_diagnostics():
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters.account_setup import reset_diagnostic
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    saved = {
        "ok": False, "status": "failed", "error": "password_reset_checkpoint_failed",
        "cause_code": "recovery_intent_conflict", "stage": "password_checkpoint",
        "failure_stage": "password_checkpoint", "mutation_submitted": False,
        "action_dispatched": False, "remote_receipt_state": "not_submitted",
    }
    run = {"id": 2, "run_id": 2, "task_id": 1, "task_type": "password_change", "status": "failed",
           "result_summary": {"cause_code": "recovery_intent_conflict", "step_results": {"password": saved}}}
    for observation in (reset_diagnostic(saved), adapt_historical_diagnostic(run)):
        diagnostic = observation
        for _ in range(2):
            diagnostic = normalize_diagnostic(context=run, observation=diagnostic, evidence=[], legacy=run)
            primary = diagnostic["primary"]
            assert primary["reason_code"] == "password_reset_checkpoint_failed"
            assert primary["category"] == "local_runtime"
            assert primary["resolution"] == "identified"
            assert primary["location"]["stage"] == "password_checkpoint"
            assert primary["evidence"]["upstream_code"] == "recovery_intent_conflict"
            password = next(item for item in diagnostic["actions"] if item["operation"] == "password_reset")
            assert password["submission"] == "not_submitted"
            assert password["response"] == "not_applicable"


def test_checkpoint_history_validates_cause_identity_even_when_route_details_are_present():
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    saved = {
        "ok": False, "status": "failed", "error": "password_reset_checkpoint_failed",
        "cause_code": "recovery_intent_conflict", "stage": "password_checkpoint",
        "mutation_submitted": False, "route_failure": {"operation": "password_reset"},
        "cause_diagnostics": {"scope": {"run_id": 99}},
    }
    run = {"id": 2, "run_id": 2, "task_id": 1, "task_type": "password_change", "status": "failed",
           "result_summary": {"step_results": {"password": saved}}}
    observation = adapt_historical_diagnostic(run)
    result = normalize_diagnostic(context=run, observation=observation, evidence=[], legacy=run)
    assert result["primary"]["resolution"] == "missing"
    assert not result["actions"]


def test_checkpoint_failure_after_dispatch_keeps_submitted_password_reset_evidence():
    from core.operations.diagnostics.adapters.account_setup import reset_diagnostic

    result = reset_diagnostic({
        "ok": False, "error": "password_reset_checkpoint_failed", "cause_code": "version_conflict",
        "stage": "login_password", "mutation_submitted": True, "remote_receipt_state": "unknown",
    })
    password = next(item for item in result["actions"] if item["operation"] == "password_reset")
    assert password["submission"] == "submitted"
    assert password["response"] == "unobserved"
    assert password["business_result"] == "unconfirmed"


def test_historical_setup_uses_saved_steps_and_never_promotes_unexecuted():
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters import account_setup

    run = {"task_type": "account_setup_retry", "status": "failed", "result_summary": {
        "cause_code": "account_action_request_unknown", "setup_step_results": [
            {"step": "password", "result": {"status": "not_executed"}},
            {"step": "twofa", "result": {
                "status": "failed", "error_code": "account_action_request_unknown",
                "route_failure": {"operation": "mfa_activate", "transport_kind": "timeout"},
                "mutation_submitted": True, "remote_receipt_state": "unknown",
            }},
        ],
    }}
    observation = account_setup.historical_observation(run, [])
    diagnostic = normalize_diagnostic(context=run, observation=observation, evidence=[], legacy={})
    primary = diagnostic["primary"]
    assert diagnostic["origin"] == "legacy_adapter"
    assert primary["reason_code"] == "mfa_activate_transport_timeout"
    assert primary["location"]["step_id"] == "set_twofa"
    assert primary["location"]["stage"] is None
    assert diagnostic["issues"][0]["reason_code"] == "account_setup_step_not_executed"
    assert diagnostic["actions"][0]["submission"] == "submitted"
    assert diagnostic["actions"][0]["response"] == "not_received"


def test_historical_setup_stage_and_receipt_do_not_invent_current_request():
    from core.operations.diagnostics.adapters import account_setup

    run = {"task_type": "account_setup_retry", "status": "failed", "result_summary": {
        "step_results": {"twofa": {
            "status": "failed", "stage": "twofa", "error_code": "twofa_setup_failed",
            "remote_receipt_state": "unknown",
        }},
    }}
    observation = account_setup.historical_observation(run, [])
    assert observation["primary"]["location"]["operation"] is None
    assert not observation.get("actions")
    run["result_summary"]["step_results"] = {"password": {"status": "not_executed"}}
    assert account_setup.historical_observation(run, [])["primary"] is None
    assert account_setup.historical_observation({"task_type": "email_change", "result_summary": {}}, []) is None


@pytest.mark.parametrize("conflict", ["summary", "envelope", "saved", "detail", "request", "unverified_execution"])
def test_historical_setup_rejects_conflicting_execution_or_request_identity(conflict):
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters import account_setup

    detail = {"operation": "mfa_verify", "transport_kind": "timeout", "request_id": "mfa-current"}
    saved = {"status": "failed", "error_code": "account_action_request_unknown", "route_failure": detail,
             "mutation_submitted": False}
    envelope = {"step": "password", "result": saved}
    summary = {"setup_step_results": [envelope]}
    run = {"task_type": "account_setup_retry", "task_id": 1, "id": 2, "run_uuid": "current",
           "execution_id": "current-exec", "status": "failed", "result_summary": summary}
    if conflict == "summary":
        summary["attempt_id"] = 9
        run["attempt_id"] = 8
    elif conflict == "envelope":
        envelope["run_uuid"] = "older"
    elif conflict == "saved":
        saved.update(run_id="88", execution_id="old-exec")
    elif conflict == "detail":
        detail.update(run_id="88", execution_id="old-exec")
    elif conflict == "request":
        saved["request_id"] = "other-request"
    else:
        del run["execution_id"]
        saved["execution_id"] = "unknown-exec"
    observation = account_setup.historical_observation(run, [])
    diagnostic = normalize_diagnostic(context={**run, "run_id": 2}, observation=observation, evidence=[], legacy=run)
    assert diagnostic["primary"]["resolution"] == "missing"
    assert diagnostic["primary"]["reason_code"] != "mfa_verify_transport_timeout"
    assert not diagnostic["actions"]


def test_historical_setup_preserves_verified_request_and_attempt_identity():
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters import account_setup

    detail = {
        "operation": "mfa_verify", "transport_kind": "timeout", "execution_id": "current-exec",
        "request_id": "mfa-current", "route_attempt_no": 3, "attempt_id": "7",
    }
    saved = {"status": "failed", "error_code": "account_action_request_unknown", "route_failure": detail,
             "run_id": "2", "mutation_submitted": False}
    run = {
        "task_type": "account_setup_retry", "task_id": 1, "id": 2, "run_uuid": "current", "attempt_id": 7,
        "execution_id": "current-exec", "status": "failed", "result_summary": {
            "setup_step_results": [{"step": "password", "result": saved, "run_uuid": "current", "task_id": "1"}],
        },
    }
    observation = account_setup.historical_observation(run, [])
    diagnostic = normalize_diagnostic(context={**run, "run_id": 2}, observation=observation, evidence=[], legacy=run)
    primary = diagnostic["primary"]
    assert primary["reason_code"] == "mfa_verify_transport_timeout"
    assert primary["location"]["request_id"] == "mfa-current"
    assert primary["location"]["route_attempt_no"] == 3
    identity = {"kind": "run_result", "task_id": "1", "run_id": "2", "run_uuid": "current",
                "execution_id": "current-exec", "attempt_id": "7"}
    assert primary["location"]["evidence_ref"] == {**identity, "request_id": "mfa-current"}
    actions = {item["operation"]: item for item in diagnostic["actions"]}
    assert actions["mfa_verify"]["evidence_ref"] == {**identity, "request_id": "mfa-current"}
    assert actions["password_setup"]["request_id"] is None
    assert actions["password_setup"]["evidence_ref"] == identity


@pytest.mark.parametrize("with_known_failure", [False, True])
def test_historical_setup_retains_unknown_saved_reason_as_missing(with_known_failure):
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters import account_setup

    steps = {"password": {"status": "failed", "error_code": "unrecognized_remote_otp_fault", "stage": "login"}}
    if with_known_failure:
        steps["twofa"] = {"status": "failed", "error_code": "twofa_setup_failed"}
    run = {"task_type": "account_setup_retry", "status": "failed", "result_summary": {"step_results": steps}}
    diagnostic = normalize_diagnostic(context=run, observation=account_setup.historical_observation(run, []),
                                      evidence=[], legacy=run)
    if with_known_failure:
        assert diagnostic["primary"]["reason_code"] == "twofa_setup_failed"
        unknown = diagnostic["issues"][0]
    else:
        unknown = diagnostic["primary"]
    assert unknown["reason_code"] == "unrecognized_remote_otp_fault"
    assert unknown["resolution"] == "missing"
    assert unknown["location"]["step_id"] == "set_password"


def test_historical_setup_does_not_publish_freeform_error_as_unregistered_code():
    from core.operations.diagnostics.adapters import account_setup

    run = {"task_type": "account_setup_retry", "status": "failed", "result_summary": {
        "step_results": {"password": {"status": "failed", "error": "Fixture.Unstructured.String"}},
    }}
    assert account_setup.historical_observation(run, []) is None


def test_password_service_keeps_mfa_timeout_separate_from_unsubmitted_password():
    from core.accounts.password_setup import service
    from core.operations.diagnostics import normalize_diagnostic

    route_error = AccountActionRouteError(
        AccountActionRouteFailure("mfa_verify", "POST", transport_kind="timeout", request_unknown=True),
        code="account_action_request_unknown",
    )
    with (
        patch("core.auth.email_guard.email_auth_session", return_value=nullcontext()),
        patch.object(service.db, "get_account_by_email", return_value={"id": 8}),
        patch.object(service.recovery, "prepare_password_recovery") as prepare,
        patch.object(service.recovery, "transition_password_recovery") as transition,
        patch.object(service, "try_reuse_session", return_value=nullcontext()),
        patch.object(service, "refresh_access_token", side_effect=route_error) as authenticate,
        patch.object(service, "add_password") as add_password,
    ):
        result = service.run_protocol_password_setup(
            "fixture@example.test", proxy=None, execution_fence={"run_id": 2, "execution_id": "test", "lease_token": "test"},
        )
    prepare.assert_called_once()
    authenticate.assert_called_once()
    transition.assert_not_called()
    add_password.assert_not_called()
    assert result["status"] == "failed"
    assert result["error_code"] == "account_action_request_unknown"
    assert result["remote_receipt_state"] == "unknown"
    assert result["mutation_submitted"] is False
    diagnostic = normalize_diagnostic(
        context={"task_type": "password_setup", "terminal_status": "failed"},
        observation=result["diagnostic"], evidence=[],
        legacy={"result_summary": {"cause_code": result["error_code"]}},
    )
    problem = diagnostic["primary"]
    assert problem["reason_code"] == "mfa_verify_transport_timeout"
    assert problem["category"] == "transport"
    assert problem["location"]["operation"] == "mfa_verify"
    actions = {item["operation"]: item for item in diagnostic["actions"]}
    assert actions["password_setup"]["submission"] == "not_submitted"
    assert actions["mfa_verify"]["response"] == "not_received"

from tests.accounts.account_setup_roundtrip_contract import (
    AccountSetupDiagnosticRoundTripTests,
    test_setup_roundtrip_fixture_pins_operation_schema_before_init,
)
from tests.accounts.account_setup_login_contract_cases import (
    test_login_required_reset_real_boundary_preserves_original_reason_and_separate_actions,
    test_login_required_reset_accepts_both_main_remote_requirements_without_resetting_password,
    test_login_reset_history_keeps_request_identity_off_unsubmitted_reset_action,
    test_password_change_post_reset_confirmation_does_not_become_login_reset_preflight,
    test_login_reset_rejection_requires_valid_response_before_confirming_action,
    test_login_reset_history_validates_the_cause_record_even_with_another_route_record,
    test_login_reset_history_never_overrides_explicit_legacy_dispatch_as_not_submitted,
)
