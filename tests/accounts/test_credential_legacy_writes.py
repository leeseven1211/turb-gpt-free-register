"""注册持久化及已注册导入沿原事务接入统一凭据仓储。"""
from __future__ import annotations

import base64
import json
from unittest.mock import patch

from core.storage import registration
from core.storage.accounts import credentials
from core.storage.accounts.credential_state import token_state
from core.storage.email.pool_registered_imports import import_registered_email_accounts
from tests.storage_support import record_fixtures, account_record_access, credential_lifecycle_facts
from tests.support_pg import PostgresTestCase


def token(value: str = "fixture") -> str:
    payload = base64.urlsafe_b64encode(json.dumps({"exp": 4070908800, "sub": value}).encode()).decode().rstrip("=")
    return f"e30.{payload}.fixture"


class CredentialLegacyWritesTests(PostgresTestCase):
    def setUp(self):
        registration.init()

    def test_registration_persistence_binds_metadata_and_preserves_matching_session(self):
        attempt = registration.create_attempt("legacy-register@example.test")
        access_token = token()
        session = {"accessToken": access_token, "user": {"email": "legacy-register@example.test"}}

        result = registration.persist_core_account(attempt["id"], access_token=access_token, account={
            "chatgpt_session": session, "plan_type": "free",
        })

        account = result["account"]
        self.assertEqual(account["token_revision"], account["token_metadata_revision"])
        self.assertEqual("2099-01-01T00:00:00Z", account["token_expires_at"])
        self.assertEqual("unverified", token_state(account))
        self.assertEqual(session, account["chatgpt_session"])
        again = registration.persist_core_account(attempt["id"], access_token=access_token)
        self.assertEqual(account["token_revision"], again["account"]["token_revision"])

    def test_registration_replacement_drops_previous_verification_and_stale_snapshot_metadata(self):
        attempt = registration.create_attempt("legacy-replace@example.test")
        old_token = token("old")
        original = registration.persist_core_account(attempt["id"], access_token=old_token, account={
            "chatgpt_session": {"accessToken": old_token},
        })
        account_id = original["account_id"]
        reference = credentials.current_reference(account_id)
        self.assertTrue(credentials.record_verification(reference, outcome="verified", http_status=200))
        snapshot = record_fixtures.snapshot_account(account_id)

        saved = registration.persist_core_account(attempt["id"], access_token=token("new"), account=snapshot)["account"]

        self.assertGreater(saved["token_revision"], reference.revision)
        self.assertEqual(saved["token_revision"], saved["token_metadata_revision"])
        self.assertEqual("unverified", token_state(saved))
        self.assertEqual("2099-01-01T00:00:00Z", saved["token_expires_at"])
        self.assertIsNone(saved["chatgpt_session"])

    def test_registered_import_binds_metadata_without_claiming_online_success(self):
        address = "legacy-import@example.test"
        access_token = token()

        result = import_registered_email_accounts([
            {"email": address, "code_url": "https://fixture.test/inbox", "access_token": access_token},
        ], "generic_api", _service_fact_confirmed=True)

        self.assertEqual((1, 0), result)
        account = credential_lifecycle_facts.imported_account_by_email(address)
        self.assertEqual(account["token_revision"], account["token_metadata_revision"])
        self.assertEqual("2099-01-01T00:00:00Z", account["token_expires_at"])
        self.assertEqual("unverified", token_state(account))
        pool = credential_lifecycle_facts.imported_generic_mailbox_by_email(address)
        self.assertEqual(account["id"], pool["registered_account_id"])
        self.assertEqual(access_token, pool["access_token"])

    def test_registration_credential_write_failure_rolls_back_account_and_checkpoint(self):
        attempt = registration.create_attempt("legacy-rollback@example.test")
        with patch.object(credentials, "save_session", side_effect=RuntimeError("fixture_credential_failure")):
            with self.assertRaisesRegex(RuntimeError, "fixture_credential_failure"):
                registration.persist_core_account(attempt["id"], access_token=token())

        self.assertEqual(0, account_record_access.account_count())
        self.assertEqual("created", registration.get_attempt(attempt["id"])["checkpoint"])

    def test_registered_import_credential_write_failure_rolls_back_account_and_pool(self):
        with patch.object(credentials, "save_session", side_effect=RuntimeError("fixture_credential_failure")):
            with self.assertRaisesRegex(RuntimeError, "fixture_credential_failure"):
                import_registered_email_accounts([
                    {"email": "legacy-import-rollback@example.test", "code_url": "https://fixture.test/inbox", "access_token": token()},
                ], "generic_api", _service_fact_confirmed=True)

        self.assertEqual(0, account_record_access.account_count())
        self.assertEqual(0, credential_lifecycle_facts.generic_mailbox_count())
