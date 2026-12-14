"""已确认密码变更的私有收尾检查点与协议会话事务测试。"""
from __future__ import annotations

import json
import os
import uuid
from unittest.mock import patch

from cryptography.fernet import Fernet

from core.storage.accounts import password_recovery as store
from core.storage.operations import store as operations
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures
from tests.accounts.password_change_completion_store_passwordchangecompletionstoretests_cases1 import PasswordChangeCompletionStoreTestsCases1
from tests.accounts.password_change_completion_store_passwordchangecompletionstoretests_cases2 import PasswordChangeCompletionStoreTestsCases2
from tests.accounts.password_change_completion_store_passwordchangecompletionstoretests_cases3 import PasswordChangeCompletionStoreTestsCases3
from tests.storage_support import password_change_completion_store_scenario
from tests.accounts.password_completion_samples import matching_session as matching_session, protocol_session as protocol_session, replay_provenance as replay_provenance








class PasswordChangeCompletionStoreTests(PasswordChangeCompletionStoreTestsCases1, PasswordChangeCompletionStoreTestsCases2, PasswordChangeCompletionStoreTestsCases3, PostgresTestCase):
    def setUp(self):
        key = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        key.start()
        self.addCleanup(key.stop)
        operations.init()
        self.email = "change@example.test"
        self.account_id = account_record_fixtures.create_account({
            "email": self.email,
            "access_token": "old-token",
            "password": "old-password",
            "extra_json": json.dumps({"account_password": "old-password", "preserved": 42}),
            "account_status": "active",
        })
        self.owner = self.make_owner()

    def make_owner(self, resource_family="openai_interactive", task_id=None):
        execution_id = uuid.uuid4().hex
        source_id = uuid.uuid4().hex
        run_id = password_change_completion_store_scenario.make_owner_database_3(execution_id, self.account_id, self.email, resource_family, source_id, task_id)
        lease = operations.acquire_account_lease(
            account_id=self.account_id,
            run_id=run_id,
            resource_family=resource_family,
        )
        return {
            "email": self.email,
            "account_id": self.account_id,
            "purpose": "manual",
            "operation_run_id": run_id,
            "operation_execution_id": execution_id,
            "operation_lease_token": lease,
            "attempt_id": None,
            "registration_run_id": None,
            "registration_execution_id": None,
        }

    def end_owner(self):
        password_change_completion_store_scenario.end_owner_database_1(self.owner)

    def prepare_confirmed_pending(self):
        checkpoint = store.prepare_password_recovery(
            **self.owner,
            candidate_factory=lambda: "new-password",
        )
        checkpoint = store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="started",
        )
        return store.transition_password_recovery(
            checkpoint.recovery_id,
            **self.owner,
            expected_version=checkpoint.version,
            state="confirmed",
            confirmation="password_change_response",
            completion_pending=True,
        )












    def complete_checkpoint(self, checkpoint):
        store.save_manual_password_change_session(
            checkpoint.recovery_id, **self.owner, access_token="fresh-token",
            session_info=matching_session(self.email), protocol_session=protocol_session(),
        )
        return store.complete_manual_password_change(
            checkpoint.recovery_id, **self.owner,
            expected_version=checkpoint.version, access_token="fresh-token",
        )














    def operation_task_id(self, run_id):
        return password_change_completion_store_scenario.operation_task_id_database_1(run_id)

    def completion_task_ids(self, recovery_id):
        cipher, _ = store._cipher()
        payload = password_change_completion_store_scenario.completion_task_ids_database_2(cipher, recovery_id)
        return payload["completion_task_ids"]
