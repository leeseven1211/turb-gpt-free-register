# -*- coding: utf-8 -*-
import os
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

from core.codex import oauth as codex_oauth
from core.codex import operation_service as codex_operation_service
from core import account_task_store
from core.operations import run_log as task_run_log
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import record_fixtures
from tests.storage_support import integration_lifecycle


from tests.codex.codex_operation_semantics_submission_cases import CodexOperationSemanticsSubmissionCases

class CodexCredentialSemanticsTests(CodexOperationSemanticsSubmissionCases, unittest.TestCase):


    pass


from tests.codex.codex_operation_semantics_settlement_cases import CodexOperationSemanticsSettlementCases
from tests.codex.codex_operation_semantics_failures_cases import CodexOperationSemanticsFailuresCases

class CodexFailureDiagnosticsPersistenceTests(CodexOperationSemanticsSettlementCases, CodexOperationSemanticsFailuresCases, PostgresTestCase):
    def setUp(self):
        self.stack = stack = ExitStack()
        self.addCleanup(self._close_test_resources)
        log_root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        stack.enter_context(patch.object(task_run_log, "_LOG_ROOT", log_root))
        stack.enter_context(patch.object(task_run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        stack.enter_context(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        stack.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        stack.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        integration_lifecycle.initialize_legacy_task_store()
        # TRUNCATE removes the capability marker but retains startup readiness.
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        install_native_settlement_fixture(self)

    def tearDown(self):
        self._close_test_resources()

    def _close_test_resources(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        self.stack.close()

    def _execute_oauth_result(self, result, *, snapshot=None, account_state=None, oauth_side_effect=None):
        email = "consent-valid@example.test" if account_state else "consent@example.test"
        account_id = record_fixtures.create_account( {
            "email": email,
            "codex_status": "failed",
            "account_status": "active",
            **(account_state or {}),
        })
        store = codex_operation_service.operation_task_store
        task = store.create_runtime_task(
            task_type="codex_retry", account_id=account_id, email=email,
            data={"config_snapshot": snapshot or {"oauth_driver": "protocol"}},
        )
        route = Mock(proxy_url=None, provider="test", mode="direct", region="")
        route.public_dict.return_value = {"network_route": "test-direct"}
        run_id = int(task["run"]["id"])
        with (
            patch.object(codex_operation_service, "_feature_ready", return_value=(True, "")),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(codex_oauth, "run_codex_oauth", return_value=result, side_effect=oauth_side_effect) as authorize,
        ):
            returned = codex_operation_service._execute_run(run_id)
            self.settlement_fixture.wait_for_run_released(run_id)
        self.authorize_call = authorize.call_args
        detail = store.get_task(int(task["id"]))
        run = store.get_run(run_id)
        return returned, detail, run


    def _execute_failed_consent(self, diagnostics, *, cause_code="codex_consent_unverifiable", error_category="auth"):
        return self._execute_oauth_result({
            "ok": False,
            "status": "failed",
            "message": "Codex 授权确认页无法继续，需浏览器驱动",
            "cause_code": cause_code,
            "error_category": error_category,
            "auth_diagnostics": diagnostics,
            "raw_response": "synthetic-private-response",
        })


from tests.codex.codex_operation_semantics_durable_failure_cases import CodexOperationSemanticsDurableFailureCases

class CancellationTokenTests(CodexOperationSemanticsDurableFailureCases, unittest.TestCase):
    pass


if __name__ == "__main__":
    unittest.main()
