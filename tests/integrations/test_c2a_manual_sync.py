"""C2A 本地 AT 重新导入必须走持久任务且保留远端回执边界。"""
import base64
import json
import time
from types import SimpleNamespace
from unittest.mock import patch

from core.integrations.c2a import client, manual_sync
from core.operations import task_gateway
from core.storage.operations import legacy_task_store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from tests.storage_support import record_fixtures
from tests.storage_support import codex_compatibility, integration_lifecycle


def fixture_token(payload):
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return f"eyJhbGciOiJ0ZXN0In0.{encoded}.fixture-signature"


from tests.integrations.c2a_manual_sync_uploads_cases import C2AManualSyncUploadsCases
from tests.integrations.c2a_manual_sync_intent_cases import C2AManualSyncIntentCases
from tests.integrations.c2a_manual_sync_cancellation_cases import C2AManualSyncCancellationCases

class C2AManualSyncTests(C2AManualSyncUploadsCases, C2AManualSyncIntentCases, C2AManualSyncCancellationCases, PostgresTestCase):
    def setUp(self):
        legacy_schema = patch.object(legacy_task_store, "_SCHEMA", self.schema)
        legacy_schema.start()
        self.addCleanup(legacy_schema.stop)
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        integration_lifecycle.operation_reset_ready()
        integration_lifecycle.operation_init()
        task_gateway.init()
        self.local_issued_at = int(time.time()) - 60
        self.local_expires_at = self.local_issued_at + 3660
        self.local_token = fixture_token({
            "iat": self.local_issued_at,
            "exp": self.local_expires_at,
            "https://api.openai.com/profile": {"email": "manual-c2a@example.test"},
        })
        self.credentials = SimpleNamespace(
            access_token=self.local_token, refresh_token="fixture-platform-refresh-token",
            id_token="", expires_at=self.local_expires_at,
        )
        self.prepare = self.enterContext(patch.object(
            manual_sync, "prepare_upload_credentials", create=True, return_value=self.credentials,
        ))
        self.readback = self.enterContext(patch.object(
            client, "get_account_sync_state", return_value={
                "id": "c2a-account-17", "token_matches": True, "can_refresh_access_token": True,
            },
        ))
        self.account_id = record_fixtures.create_account( {
            "email": "manual-c2a@example.test",
            "access_token": self.local_token,
            "created_at": "2026-11-10",
            "updated_at": "2026-11-10",
        })
        identity = patch.object(client, "configured_backend_identity", return_value="fixture-c2a-backend")
        policy = patch.object(
            client,
            "verify_safe_mutation_policy",
            return_value=client.SafeMutationPolicy("fixture-c2a-backend"),
        )
        dispatcher = patch.object(task_gateway, "notify_dispatch")
        identity.start()
        policy.start()
        dispatcher.start()
        self.addCleanup(identity.stop)
        self.addCleanup(policy.stop)
        self.addCleanup(dispatcher.stop)
        self.addCleanup(task_gateway.unregister_operation_handler, manual_sync.TASK_TYPE)
        self.settlement_fixture = install_native_settlement_fixture(self, timeout=10)

    def tearDown(self):
        self.settlement_fixture.close()

    def queue(self):
        account = codex_compatibility.get_account(self.account_id)
        self.assertIsNotNone(account)
        return manual_sync.queue_account(account)

    def queue_target(self, key="c2a-target-test", remote_id="c2a-account-17"):
        return manual_sync.queue_target(
            codex_compatibility.get_account(self.account_id), remote_id,
            expected_backend="fixture-c2a-backend", idempotency_key=key,
        )

    def execute(self, queued):
        run_id = queued["run_id"]
        result = task_gateway._execute_operation_handler(manual_sync.TASK_TYPE, run_id)
        self.settlement_fixture.wait_for_run_released(run_id)
        return result

    @staticmethod
    def remote_account():
        return {
            "id": "c2a-account-17",
            "email": "manual-c2a@example.test",
            "backend_identity": "fixture-c2a-backend",
        }

    def target_state(self, *, token_matches=False, **changes):
        seconds_older = 0 if token_matches else 60
        return {
            **self.remote_account(), "enabled": True,
            "token_matches": token_matches, "access_token_status": "valid",
            "access_token_issued_at": self.local_issued_at - seconds_older,
            "access_token_expires_at": self.local_expires_at - seconds_older,
            "backend_status": "正常", "status_category": "normal", "status_reason_code": "",
            "can_refresh_access_token": True,
            **changes,
        }
