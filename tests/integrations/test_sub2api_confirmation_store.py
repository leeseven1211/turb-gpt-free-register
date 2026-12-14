"""Sub2API 成功回执与失效目标对账的隔离存储测试。"""

from __future__ import annotations


from core.storage import sub2api as store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import integration_lifecycle, sub2api_job_state
from tests.storage_support import integration_private_facts


from tests.integrations.sub2api_confirmation_store_confirmation_cases import Sub2ApiConfirmationStoreConfirmationCases
from tests.integrations.sub2api_confirmation_store_replacement_cases import Sub2ApiConfirmationStoreReplacementCases
from tests.integrations.sub2api_confirmation_store_replacement_ledger_cases import Sub2ApiConfirmationStoreReplacementLedgerCases
from tests.integrations.sub2api_confirmation_store_replacement_state_cases import Sub2ApiConfirmationStoreReplacementStateCases

class Sub2ApiConfirmationStoreTests(Sub2ApiConfirmationStoreConfirmationCases, Sub2ApiConfirmationStoreReplacementCases, Sub2ApiConfirmationStoreReplacementLedgerCases, Sub2ApiConfirmationStoreReplacementStateCases, PostgresTestCase):
    def setUp(self):
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        store.init()
        self.backend = "backend-confirmation"
        self.email = "confirm@example.test"
        self.filename = "codex-confirm@example.test-plus.json"
        self.provider_account_id = "provider-confirm-1"
        self.local_account_id = record_fixtures.create_account(

            {"email": self.email, "account_status": "active"},
        )
        self.credential_id = record_fixtures.create_codex_credential(

            {
                "filename": self.filename,
                "email": self.email,
                "account_id": self.provider_account_id,
                "archived": False,
                "content": {
                    "email": self.email,
                    "account_id": self.provider_account_id,
                    "access_token": "fixture-access",
                    "refresh_token": "fixture-refresh",
                },
            },
        )
        credential = record_fixtures.snapshot_codex_credential( self.credential_id)
        self.generation = store.credential_generation(credential["content"])
        self.run_id = integration_private_facts.operations_store_create_runtime_task(
            task_type="sub2api_sync", account_id=self.local_account_id, email=self.email,
        )["run"]["id"]

    def _queue(self, remote_id: int, *, trigger: str = "monitor"):
        rows = store.queue(
            self.filename,
            backend=self.backend,
            generation=self.generation,
            account_id=self.local_account_id,
            email=self.email,
            credential_id=self.credential_id,
            remote_account_ids=[remote_id],
            trigger=trigger,
        )
        return rows[0]

    def _set_job(self, job_id: int, **changes):
        sub2api_job_state.set_job_fields(job_id, changes)


    def _save_repair(self, targets, *, stage="sync_wait"):
        return store.save_repair(
            self.backend,
            self.local_account_id,
            stage=stage,
            remote_account_ids=list(targets),
            source_generation=self.generation,
        )
