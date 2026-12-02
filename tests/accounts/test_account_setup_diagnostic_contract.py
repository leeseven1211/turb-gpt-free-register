"""账号设置的独立步骤诊断往返至真实 Run 与详情接口。"""
import logging
import os
from contextlib import nullcontext
from pathlib import Path
from tempfile import TemporaryDirectory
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
