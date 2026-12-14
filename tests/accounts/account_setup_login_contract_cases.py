"""账号设置的独立步骤诊断往返至真实 Run 与详情接口。"""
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



@pytest.mark.parametrize("boundary,code,cause,category,operation,verify_axes", [
    ("page", "password_reset_login_page_unconfirmed", "login_page_unconfirmed", "workflow", "browser_navigation",
     ("not_submitted", "not_applicable", "not_applicable")),
    ("sentinel", "password_reset_login_sentinel_failed", "password_sentinel_failed", "workflow", "password_sentinel",
     ("not_submitted", "not_applicable", "not_applicable")),
    ("request", "password_reset_login_request_unknown", "password_verify_request_unknown", "diagnostics", "password_verify",
     ("unobserved", "unobserved", "unconfirmed")),
    ("not_required", "password_reset_not_required", "password_reset_not_required", "workflow", "password_verify",
     ("submitted", "received", "confirmed_success")),
    ("rejected", "password_reset_login_rejected", "invalid_password", "authentication", "password_verify",
     ("submitted", "received", "confirmed_failure")),
])
def test_login_required_reset_real_boundary_preserves_original_reason_and_separate_actions(
    boundary, code, cause, category, operation, verify_axes,
):
    from core.accounts.password_setup import reset
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters.account_setup import reset_diagnostic
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    response = SimpleNamespace(status_code=200 if boundary == "not_required" else 401, text="response",
                               json=lambda: {"error": {"code": "invalid_password"}})
    session = SimpleNamespace(
        get=Mock(return_value=SimpleNamespace(status_code=403, url="https://auth.openai.com/log-in/password")),
        post=Mock(side_effect=TimeoutError("合成请求正文") if boundary == "request" else None, return_value=response),
        get_auth_headers=lambda **kwargs: {}, get_auth_navigate_headers=lambda **kwargs: {},
    )
    with (
        patch.object(reset, "request_sentinel_token", side_effect=RuntimeError("合成凭据正文") if boundary == "sentinel" else None),
        patch.object(reset, "build_sentinel_header", return_value=("fixture", "")),
        pytest.raises(reset.ProtocolPasswordResetError) as raised,
    ):
        reset._prime_login_required_reset(session, email="fixture@example.test", password="fixture-password",
                                         landing="https://auth.openai.com/" if boundary == "page"
                                         else "https://auth.openai.com/log-in/password")
    error = raised.value
    assert (error.code, error.cause_code) == (code, cause)
    saved = reset._error(error.code, error.category, stage=error.stage, cause_code=error.cause_code,
                         detail=error.detail, request_unknown=error.request_unknown, mutation_submitted=False)
    original = deepcopy(saved)
    run = {"id": 2, "run_id": 2, "task_id": 1, "execution_id": "current", "task_type": "password_reset_required",
           "status": "failed", "result_summary": {"step_results": {"password": saved}}}
    for initial in (reset_diagnostic(saved), adapt_historical_diagnostic(run)):
        diagnostic = initial
        for _ in range(2):
            diagnostic = normalize_diagnostic(context=run, observation=diagnostic, evidence=[], legacy=run)
            primary = diagnostic["primary"]
            assert (primary["reason_code"], primary["category"]) == (code, category)
            assert (primary["location"]["step_id"], primary["location"]["stage"], primary["location"]["operation"]) == (
                "authenticate", "login_password", operation)
            assert primary["evidence"]["upstream_code"] == cause
            assert "合成" not in repr(diagnostic)
            actions = {item["operation"]: item for item in diagnostic["actions"]}
            assert actions["password_reset"]["submission"] == "not_submitted"
            assert actions["password_reset"]["response"] == "not_applicable"
            verify = actions["password_verify"]
            assert tuple(verify[key] for key in ("submission", "response", "business_result")) == verify_axes
            assert verify["local_result"] == "not_attempted"
    assert saved == original
    assert saved["status"] == "failed"


@pytest.mark.parametrize("code", ["password_reset_required", "password_change_required"])
def test_login_required_reset_accepts_both_main_remote_requirements_without_resetting_password(code):
    from core.accounts.password_setup import reset

    posted = []

    def post(url, **kwargs):
        posted.append((url, kwargs["data"]))
        return SimpleNamespace(status_code=401, text="response", json=lambda: {"error": {"code": code}})

    session = SimpleNamespace(post=post, get_auth_headers=lambda **kwargs: {})
    with patch.object(reset, "request_sentinel_token"), patch.object(reset, "build_sentinel_header", return_value=("fixture", "")):
        assert reset._prime_login_required_reset(session, email="fixture@example.test", password="fixture-password",
                                                landing="https://auth.openai.com/log-in/password") is None
    assert len(posted) == 1
    assert posted[0][0] == "https://auth.openai.com/api/accounts/password/verify"


def test_login_reset_history_keeps_request_identity_off_unsubmitted_reset_action():
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    saved = {"status": "failed", "error": "password_reset_login_rejected", "cause_code": "invalid_password",
             "stage": "login_password", "mutation_submitted": False,
             "cause_diagnostics": {"http_status": 401, "request_id": "password-verification", "scope": {"run_id": 2}}}
    run = {"id": 2, "run_id": 2, "task_id": 1, "task_type": "password_reset_required", "status": "failed",
           "result_summary": {"step_results": {"password": saved}}}
    result = normalize_diagnostic(context=run, observation=adapt_historical_diagnostic(run), evidence=[], legacy=run)
    actions = {item["operation"]: item for item in result["actions"]}
    assert actions["password_verify"]["request_id"] == "password-verification"
    assert actions["password_reset"]["request_id"] is None
    assert "request_id" not in actions["password_reset"]["evidence_ref"]
    saved["cause_diagnostics"]["scope"]["run_id"] = 99
    rejected = normalize_diagnostic(context=run, observation=adapt_historical_diagnostic(run), evidence=[], legacy=run)
    assert rejected["primary"]["resolution"] == "missing"
    assert not rejected["actions"]


def test_password_change_post_reset_confirmation_does_not_become_login_reset_preflight():
    from core.operations.diagnostics.adapters.account_setup import reset_diagnostic

    result = reset_diagnostic({"ok": False, "error": "password_reset_unconfirmed", "stage": "login_password",
                               "mutation_submitted": True, "remote_receipt_state": "unknown"})
    assert result["primary"]["location"]["step_id"] == "set_password"
    assert result["primary"]["location"]["operation"] == "password_reset"
    assert [item["operation"] for item in result["actions"]] == ["password_reset"]
    assert result["actions"][0]["submission"] == "submitted"


@pytest.mark.parametrize("http_status", [None, 0, 503])
def test_login_reset_rejection_requires_valid_response_before_confirming_action(http_status):
    from core.operations.diagnostics.adapters.account_setup import reset_diagnostic

    result = reset_diagnostic({"error": "password_reset_login_rejected", "cause_code": "http_unknown",
                               "mutation_submitted": False, "cause_diagnostics": {"http_status": http_status}})
    verify = next(item for item in result["actions"] if item["operation"] == "password_verify")
    assert verify["response"] == ("received" if http_status == 503 else "unobserved")
    assert verify["submission"] == ("submitted" if http_status == 503 else "unobserved")
    assert verify["business_result"] == "unconfirmed"
    assert result["primary"]["evidence"]["upstream_code"] == "http_unknown"
    assert ("http_status" in result["primary"]["evidence"]) is (http_status == 503)


@pytest.mark.parametrize("foreign", [{"scope": {"run_id": 99}}, {"relation": "historical"}])
def test_login_reset_history_validates_the_cause_record_even_with_another_route_record(foreign):
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"id": 2, "run_id": 2, "task_type": "password_reset_required", "status": "failed",
           "result_summary": {"step_results": {"password": {
               "error": "password_reset_login_rejected", "stage": "login_password", "mutation_submitted": False,
               "route_failure": {"operation": "password_verify"}, "cause_diagnostics": {"http_status": 401, **foreign},
           }}}}
    observation = adapt_historical_diagnostic(run)
    for _ in range(2):
        observation = normalize_diagnostic(context=run, observation=observation, evidence=[], legacy=run)
        assert observation["primary"]["resolution"] == "missing"
        assert not observation["actions"]


def test_login_reset_history_never_overrides_explicit_legacy_dispatch_as_not_submitted():
    from core.operations.diagnostics import normalize_diagnostic
    from core.operations.diagnostics.adapters.registry import adapt_historical_diagnostic

    run = {"id": 2, "run_id": 2, "task_type": "password_reset_required", "status": "failed",
           "result_summary": {"step_results": {"password": {
               "error": "password_reset_login_rejected", "stage": "login_password", "action_dispatched": True,
           }}}}
    observation = adapt_historical_diagnostic(run)
    for _ in range(2):
        observation = normalize_diagnostic(context=run, observation=observation, evidence=[], legacy=run)
        reset_action = next(item for item in observation["actions"] if item["operation"] == "password_reset")
        assert reset_action["submission"] == "submitted"
