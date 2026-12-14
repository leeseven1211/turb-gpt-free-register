from __future__ import annotations

import threading
import time
import tempfile
from contextlib import ExitStack
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch

from core import account_task_store, db
from core.storage import records as record_store
from core.operations import run_log as task_run_log
from core.operations.runtime import OperationAccountDeactivated
from core.operations import operation_run_dispatcher, reconciliation, task_gateway
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.operations.operation_gateway_test_support import _ConfigSnapshot
from tests.operations.operation_gateway_submission_cases import GatewaySubmissionCases
from tests.operations.operation_gateway_retry_cases import GatewayRetryCases
from tests.operations.operation_gateway_receipts_cases import GatewayRemoteReceiptCases
from tests.operations.operation_gateway_account_fences_cases import GatewayAccountFenceCases
from tests.operations.operation_gateway_reconciliation_cases import GatewayReconciliationCases
from tests.operations.operation_gateway_deferred_dispatch_cases import GatewayDeferredDispatchCases
from tests.storage_support import record_fixtures


class DurableOperationGatewayPhase2Tests(
    GatewaySubmissionCases,
    GatewayRetryCases,
    GatewayRemoteReceiptCases,
    GatewayAccountFenceCases,
    GatewayReconciliationCases,
    GatewayDeferredDispatchCases,
    PostgresTestCase,
):
    def setUp(self):
        self.resource_patches = ExitStack()
        self.addCleanup(self._close_test_resources)
        self.task_log_tempdir = tempfile.TemporaryDirectory()
        self.resource_patches.callback(self.task_log_tempdir.cleanup)
        self.task_log_root_patch = patch.object(
            task_run_log, "_LOG_ROOT", Path(self.task_log_tempdir.name),
        )
        self.task_log_tasks_patch = patch.object(
            task_run_log, "_TASK_LOG_ROOT", Path(self.task_log_tempdir.name) / "tasks",
        )
        self.resource_patches.enter_context(self.task_log_root_patch)
        self.resource_patches.enter_context(self.task_log_tasks_patch)
        self.schema_patch = patch.object(account_task_store, "_SCHEMA", self.schema)
        self.ready_patch = patch.object(account_task_store, "_READY_KEY", "")
        self.resource_patches.enter_context(self.schema_patch)
        self.resource_patches.enter_context(self.ready_patch)
        account_task_store.init()
        operation.reset_ready()
        operation.init()
        self.handler_types: set[str] = set()
        self.settlement_fixture = install_native_settlement_fixture(self)

    def tearDown(self):
        self.settlement_fixture.close()
        for task_type in self.handler_types:
            task_gateway.unregister_operation_handler(task_type)
        task_gateway.stop_dispatcher()
        self._close_test_resources()

    def _close_test_resources(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        self.resource_patches.close()

    def _register(self, task_type, handler, **kwargs):
        from core.operations.concurrency import register_admission_alias, resolve_admission_class, ConcurrencyPolicyError

        try:
            resolve_admission_class(task_type)
        except ConcurrencyPolicyError:
            register_admission_alias(task_type, "maintenance_check")
        task_gateway.register_operation_handler(task_type, handler, **kwargs)
        self.handler_types.add(task_type)

    def _runtime_account(self, email: str) -> int:
        return record_fixtures.create_account({
            "email": email,
            "access_token": "synthetic-access-token",
            "codex_status": "failed",
            "created_at": "2026-09-14T10:00:00",
            "updated_at": "2026-09-14T10:00:00",
        })

    def _wait_for_status(self, run_id: int, expected: set[str], timeout: float = 5.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            run = operation.get_run(run_id) or {}
            if str(run.get("status") or "") in expected:
                return run
            time.sleep(0.02)
        self.fail(f"run {run_id} did not reach {expected}: {operation.get_run(run_id)}")


if __name__ == "__main__":
    import unittest

    unittest.main()
