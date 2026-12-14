from __future__ import annotations

from copy import deepcopy
from contextlib import ExitStack
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from core.operations import executor as account_operation_executor
from core import db, account_task_store
from core.storage import postgres as postgres_store, records as record_store
from core.accounts.deactivation import mail_scan as deactivation_mail_service
from core.accounts.deactivation import hme_scan
from core.accounts.deactivation import reporting
from core.accounts.deactivation import single_scan
from core.accounts.deactivation import settings as mail_settings
from core.email import forward_imap
from core.accounts.liveness import service as live_check_service
from core.accounts.plans import service as plan_check_service
from core.operations import task_gateway
from core.storage.operations import store as operation
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.operations.maintenance_gateway_support import _ConfigSnapshot, _Route
from tests.operations.maintenance_gateway_single_account_cases import SingleAccountGatewayCases
from tests.operations.maintenance_gateway_lifecycle_cases import MaintenanceGatewayLifecycleCases
from tests.operations.maintenance_gateway_refresh_receipts_cases import RefreshReceiptCases
from tests.operations.maintenance_gateway_refresh_dispatch_cases import RefreshDispatchCases
from tests.operations.maintenance_gateway_retry_cases import MaintenanceRetryCases
from tests.operations.maintenance_gateway_hme_cases import HmeGatewayCases
from tests.storage_support import record_fixtures


class MaintenanceDurableGatewayTests(
    SingleAccountGatewayCases,
    MaintenanceGatewayLifecycleCases,
    RefreshReceiptCases,
    RefreshDispatchCases,
    MaintenanceRetryCases,
    HmeGatewayCases,
    PostgresTestCase,
):
    def setUp(self):
        self.schema_patches = ExitStack()
        self.addCleanup(self._close_test_resources)
        self.schema_patches.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.schema_patches.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        task_gateway.init()
        operation.reset_ready()
        operation.init()
        self.settlement_fixture = install_native_settlement_fixture(self)
        self.assertTrue(live_check_service.register_maintenance_operation_handlers())

    def tearDown(self):
        self._close_test_resources()

    def _close_test_resources(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        self.schema_patches.close()

    def _account(self, email: str, **extra) -> int:
        values = {
            "email": email,
            "access_token": "synthetic-access-token",
            "email_source": "cloudflare",
            "account_status": "active",
            "created_at": "2026-09-14T10:00:00",
            "updated_at": "2026-09-14T10:00:00",
        }
        values.update(extra)
        return record_fixtures.create_account(values)

    def _run_native(self, task_type: str, run_id: int) -> dict:
        result = task_gateway._execute_operation_handler(task_type, int(run_id))
        self.assertNotEqual("not_claimed", result.get("status"), result)
        return result


if __name__ == "__main__":
    import unittest

    unittest.main()
