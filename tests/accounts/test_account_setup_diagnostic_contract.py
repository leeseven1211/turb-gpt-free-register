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


class AccountSetupDiagnosticRoundTripTests(PostgresTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(self.schema, operation_task_store._schema_name())
        self.addCleanup(run_log.clear_current_context)
        legacy_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()
        self.email = "account-setup@example.test"
        self.account_id = db.insert_account(email=self.email, access_token="fixture-at")
        app = Flask(__name__)
        app.register_blueprint(operations.create_operations_blueprint(web_runtime.WebUIContext(app, logging.getLogger(__name__))))
        self.client = app.test_client()

    def test_password_issue_survives_unknown_setup_receipt_and_public_readback(self):
        fixture = install_native_settlement_fixture(self)
        self.enterContext(patch.dict(
            task_gateway._OPERATION_HANDLERS, {"account_setup_retry": setup_execution.handle_native_account_setup},
        ))
        self.enterContext(patch("core.runtime.capabilities.browser_enabled", return_value=True))
        self.enterContext(patch.object(operation_settings, "completion_settings_from_snapshot", return_value={
            "password_driver": "protocol", "twofa_driver": "protocol", "plan_check_driver": "protocol",
        }))
        route = Mock(proxy_url="http://fixture.invalid", mode="pool", provider="test", region="JP")
        route.public_dict.return_value = {"network_route": "proxy"}
        self.enterContext(patch("config.reload_all"))
        self.enterContext(patch("core.proxy.account_routes.acquire_account_proxy", return_value=route))
        self.enterContext(patch("core.auth.protocol.session.BrowserSession", return_value=Mock()))
        password = self.enterContext(patch("core.accounts.password_setup.service.run_protocol_password_setup", return_value={
            "ok": False, "status": "unsupported", "message": "本轮设置页没有添加密码入口",
            "error_code": "password_setup_unsupported", "mutation_submitted": False, "remote_receipt_state": "not_submitted",
        }))
        enroll = self.enterContext(patch("core.accounts.export.setup_2fa_protocol", side_effect=AccountActionRouteError(
            AccountActionRouteFailure("mfa_activate", "POST", transport_kind="timeout", request_unknown=True),
            code="account_action_request_unknown",
        )))
        browser = self.enterContext(patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action"))
        task = operation_task_store.create_runtime_task(
            task_type="account_setup_retry", account_id=self.account_id, email=self.email,
            trigger="test", data={"steps": ["password", "twofa"]},
        )
        task_id, run_id = task["id"], task["run"]["id"]
        settled = task_gateway._execute_operation_handler("account_setup_retry", run_id)
        fixture.wait_for_run_released(run_id)

        password.assert_called_once()
        enroll.assert_called_once()
        browser.assert_not_called()
        self.assertEqual("attention_required", settled["database_status"], settled)
        readback = operation_task_store.get_run(run_id)
        self.assertEqual("unknown", readback["result_summary"]["remote_receipt_state"])
        self.assertNotIn("diagnostic", readback["result_summary"])
        self.assertNotIn("step_diagnostics", readback["result_summary"])
        issues = [issue for issue in readback["diagnostic"]["issues"]
                  if issue["reason_code"] == "password_setup_unsupported"]
        self.assertEqual("set_password", issues[0]["location"]["step_id"])
        response = self.client.get(f"/api/operations/{task_id}")
        self.assertEqual(200, response.status_code)
        public_run = next(row for row in response.get_json()["task"]["runs"] if str(row["id"]) == str(run_id))
        self.assertEqual(readback["diagnostic"], public_run["diagnostic"])


def test_setup_roundtrip_fixture_pins_operation_schema_before_init():
    fixture = AccountSetupDiagnosticRoundTripTests("test_password_issue_survives_unknown_setup_receipt_and_public_readback")
    fixture.schema = "test_p08_effective_schema"
    with (
        patch.dict(os.environ, {"TURB_DB_SCHEMA": fixture.schema, "OPERATION_TASK_DB_SCHEMA": "public"}),
        patch.object(legacy_task_store, "init"),
        patch.object(operation_task_store, "reset_ready"),
        patch.object(operation_task_store, "init", side_effect=operation_task_store._schema_name) as init,
        patch.object(db, "insert_account", return_value=8),
    ):
        try:
            fixture.setUp()
            init.assert_called_once()
            assert operation_task_store._schema_name() == fixture.schema
        finally:
            fixture.doCleanups()
        assert operation_task_store._schema_name() == "public"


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
