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

from tests.storage_support import legacy_compatibility_probes as compat_probes
from core import db, operation_task_store
from core.accounts import operation_settings, setup_execution
from core.accounts.password_setup.route_recovery import AccountActionRouteError, AccountActionRouteFailure
from core.operations import run_log, task_gateway
from core.storage.operations import legacy_task_store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui import runtime as web_runtime
from webui.routes import operations



class AccountSetupDiagnosticRoundTripTests(PostgresTestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(self.schema, compat_probes.effective_operation_schema())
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
        compat_probes.observe_operation_init_schema() as init,
        patch.object(db, "insert_account", return_value=8),
    ):
        try:
            fixture.setUp()
            init.assert_called_once()
            assert compat_probes.effective_operation_schema() == fixture.schema
        finally:
            fixture.doCleanups()
        assert compat_probes.effective_operation_schema() == "public"
