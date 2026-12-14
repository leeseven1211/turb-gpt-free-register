from __future__ import annotations

from contextlib import ExitStack
from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch


from core.operations import run_log as task_run_log
from core.codex import token_refresh_service as service
from core.operations import task_gateway
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import record_fixtures
from tests.storage_support import codex_compatibility, integration_lifecycle
from tests.storage_support import integration_private_facts


from tests.codex.codex_token_refresh_durable_submission_cases import CodexTokenRefreshDurableSubmissionCases

class CodexTokenRefreshRequestBoundaryTests(CodexTokenRefreshDurableSubmissionCases, TestCase):

    pass


from tests.codex.codex_token_refresh_durable_submission_fences_cases import CodexTokenRefreshDurableSubmissionFencesCases
from tests.codex.codex_token_refresh_durable_producer_cases import CodexTokenRefreshDurableProducerCases

class CodexTokenRefreshSubmissionTests(CodexTokenRefreshDurableSubmissionFencesCases, CodexTokenRefreshDurableProducerCases, TestCase):
    def setUp(self):
        self._old_registered = service._HANDLER_REGISTERED
        service._HANDLER_REGISTERED = False

    def tearDown(self):
        service._HANDLER_REGISTERED = self._old_registered

    @staticmethod
    def _row(**overrides):
        row = {
            "filename": "codex-submit@example.test-free.json",
            "email": "submit@example.test",
            "oauth_status": "expiring",
            "oauth_refreshable": True,
            "oauth_refresh_error": None,
        }
        row.update(overrides)
        return row


from tests.codex.codex_token_refresh_durable_execution_cases import CodexTokenRefreshDurableExecutionCases
from tests.codex.codex_token_refresh_durable_settlement_cases import CodexTokenRefreshDurableSettlementCases

class CodexTokenRefreshDurablePostgresTests(CodexTokenRefreshDurableExecutionCases, CodexTokenRefreshDurableSettlementCases, PostgresTestCase):
    def setUp(self):
        from core import account_task_store

        self.resource_patches = ExitStack()
        self.addCleanup(self._close_native_resources)
        log_root = Path(tempfile.mkdtemp(prefix="codex-refresh-native-")).resolve()
        self.resource_patches.enter_context(patch.object(task_run_log, "_LOG_ROOT", log_root))
        self.resource_patches.enter_context(patch.object(task_run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.resource_patches.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.resource_patches.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        integration_lifecycle.initialize_legacy_task_store()
        # TRUNCATE removes the capability marker but retains startup readiness.
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        task_gateway.unregister_operation_handler(service.TASK_TYPE)
        service._HANDLER_REGISTERED = False
        self.auto_refresh_patch = patch.object(
            service._cfg,
            "CODEX_TOKEN_AUTO_REFRESH_ENABLED",
            True,
        )
        self.resource_patches.enter_context(self.auto_refresh_patch)
        self.settlement_fixture = install_native_settlement_fixture(self)

    def tearDown(self):
        self._close_native_resources()

    def _close_native_resources(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        task_gateway.unregister_operation_handler(service.TASK_TYPE)
        service._HANDLER_REGISTERED = False
        self.resource_patches.close()

    def _seed_credential(self, stem: str, *, expired: str = "2020-01-01T00:00:00Z") -> tuple[int, str, str]:
        email = f"{stem}@example.test"
        filename = f"codex-{stem}@example.test-free.json"
        account_id = record_fixtures.create_account( {
            "email": email,
            "access_token": "synthetic-account-access",
            "codex_status": "failed",
            "account_status": "active",
            "created_at": "2026-09-14T10:00:00",
            "updated_at": "2026-09-14T10:00:00",
        })
        codex_compatibility.save_codex_credential_record(filename, {
            "type": "codex",
            "email": email,
            "access_token": "old-access",
            "refresh_token": "old-refresh",
            "expired": expired,
            "account_id": str(account_id),
        })
        return account_id, email, filename

    @staticmethod
    def _create_run(account_id: int, email: str, filename: str, source_id: str):
        return integration_private_facts.operations_store_create_runtime_task(
            task_type=service.TASK_TYPE,
            account_id=account_id,
            email=email,
            source_system="native_operations",
            source_id=source_id,
            data={
                "credential_filename": filename,
                "resource_family": service.RESOURCE_FAMILY,
                "config_snapshot": {"CODEX_REQUEST_TIMEOUT": 5},
            },
        )


if __name__ == "__main__":
    import unittest

    unittest.main()
