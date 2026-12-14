"""现有凭据保存入口统一维护当前 Token 元数据与核验归属。"""
import json
from unittest.mock import patch

from core.storage import accounts, records
from core.storage.accounts import password_recovery, protocol_sessions
from core.storage.accounts import credentials
from tests.accounts import test_password_change_completion_store as fixtures
from tests.support_pg import PostgresTestCase


CLAIMS = {"token_expires_at": "2099-01-01T00:00:00Z", "token_expired": False}


class CredentialWritePathTests(PostgresTestCase):
    def setUp(self):
        records.init()
        self.account_id = records.insert_row(records.ACCOUNTS, {
            "email": "writer@example.test", "access_token": "old-token",
            "live_check_status": "failed", "live_check_error": "credential_expired",
            "token_expired": True, "token_expires_at": "2000-01-01T00:00:00Z",
        })

    def assert_current_metadata(self, account_id, token):
        row = records.get_row(records.ACCOUNTS, account_id)
        self.assertEqual(token, row["access_token"])
        self.assertGreater(row.get("token_revision", 0), 0)
        self.assertEqual(row["token_revision"], row.get("token_metadata_revision"))
        self.assertEqual("2099-01-01T00:00:00Z", row["token_expires_at"])
        self.assertFalse(row["token_expired"])
        self.assertIsNone(row.get("token_verification_revision"))
        return row

    def test_compat_session_save_binds_metadata_without_claiming_online_success(self):
        session = {"accessToken": "new-token", "user": {"email": "writer@example.test"}}
        with patch("core.accounts.plans.client.token_claims", return_value=CLAIMS):
            self.assertTrue(accounts.update_account_session(
                "writer@example.test", "new-token", chatgpt_session=session,
            ))
        row = self.assert_current_metadata(self.account_id, "new-token")
        self.assertEqual("registered", json.loads(row["extra_json"])["registration_checkpoint"])

    def test_registration_write_binds_metadata_for_new_and_existing_accounts(self):
        with patch("core.accounts.plans.client.token_claims", return_value=CLAIMS):
            for email in ("new-writer@example.test", "writer@example.test"):
                with self.subTest(existing=email == "writer@example.test"):
                    account_id = accounts.insert_account(email=email, access_token="registered-token")
                    self.assert_current_metadata(account_id, "registered-token")

    def test_compat_session_checkpoint_failure_rolls_back_token_replacement(self):
        previous = records.get_row(records.ACCOUNTS, self.account_id)
        original = records.patch_row

        def reject_checkpoint(table, account_id, changes, **kwargs):
            if "extra_json" in changes:
                return False
            return original(table, account_id, changes, **kwargs)

        with patch.object(records, "patch_row", side_effect=reject_checkpoint):
            with self.assertRaisesRegex(RuntimeError, "检查点写回失败"):
                accounts.update_account_session("writer@example.test", "new-token")
        after = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(previous["access_token"], after["access_token"])
        self.assertEqual(previous["token_revision"], after["token_revision"])

    def test_email_change_uses_new_identity_and_keeps_replacement_metadata(self):
        with patch("core.accounts.plans.client.token_claims", return_value=CLAIMS):
            self.assertTrue(accounts.finish_account_email_change(
                self.account_id, ok=True, new_email="changed-writer@example.test",
                source="outlook", access_token="changed-token",
            ))
        row = self.assert_current_metadata(self.account_id, "changed-token")
        self.assertEqual("changed-writer@example.test", row["email"])

    def test_email_change_without_token_clears_credential(self):
        self.assertTrue(accounts.finish_account_email_change(
            self.account_id, ok=True, new_email="changed-writer@example.test", source="outlook",
        ))
        row = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertFalse(row.get("access_token"))
        self.assertIsNone(row.get("token_expires_at"))
        self.assertIsNone(row.get("token_verification_revision"))

    def test_email_change_does_not_reuse_session_from_previous_identity(self):
        credentials.save_session(self.account_id, "old-token", session_info={
            "accessToken": "old-token", "user": {"email": "writer@example.test"},
        })
        self.assertTrue(accounts.finish_account_email_change(
            self.account_id, ok=True, new_email="changed-writer@example.test",
            source="outlook", access_token="old-token",
        ))
        row = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertIsNone(row.get("chatgpt_session"))

    def test_email_change_retains_recent_login_token_with_previous_email_claim(self):
        with patch("core.accounts.plans.client.token_claims", return_value={
            **CLAIMS, "email": "writer@example.test",
        }):
            self.assertTrue(accounts.finish_account_email_change(
                self.account_id, ok=True, new_email="changed-writer@example.test",
                source="outlook", access_token="recent-login-token",
            ))
        row = self.assert_current_metadata(self.account_id, "recent-login-token")
        self.assertEqual("changed-writer@example.test", row["email"])


class PasswordRecoveryCredentialWriteTests(PostgresTestCase):
    setUp = fixtures.PasswordChangeCompletionStoreTests.setUp
    make_owner = fixtures.PasswordChangeCompletionStoreTests.make_owner
    prepare_confirmed_pending = fixtures.PasswordChangeCompletionStoreTests.prepare_confirmed_pending

    def test_password_add_session_save_binds_metadata_without_confirming_token(self):
        checkpoint = password_recovery.prepare_password_recovery(
            **self.owner, candidate_factory=lambda: "candidate-password", intent="password_add",
        )
        with patch("core.accounts.plans.client.token_claims", return_value=CLAIMS):
            password_recovery.save_password_recovery_session(
                checkpoint.recovery_id, **self.owner, access_token="fresh-token",
                session_info=fixtures.matching_session(self.email),
            )
        after = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertGreater(after["token_revision"], 0)
        self.assertEqual(after["token_revision"], after["token_metadata_revision"])
        self.assertIsNone(after.get("token_verification_revision"))
        self.assertEqual("old-password", after["password"])

    def test_pending_reset_save_binds_metadata_and_completion_records_current_verification(self):
        checkpoint = self.prepare_confirmed_pending()
        session = fixtures.matching_session(self.email)
        with patch("core.accounts.plans.client.token_claims", return_value=CLAIMS):
            password_recovery.save_manual_password_change_session(
                checkpoint.recovery_id, **self.owner, access_token="fresh-token",
                session_info=session, protocol_session=fixtures.protocol_session(),
            )
        before = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertGreater(before.get("token_revision", 0), 0)
        self.assertEqual(before.get("token_revision"), before.get("token_metadata_revision"))
        self.assertIsNone(before.get("token_verification_revision"))
        self.assertEqual(fixtures.protocol_session(), protocol_sessions.load_session(self.account_id, self.email))
        password_recovery.complete_manual_password_change(
            checkpoint.recovery_id, **self.owner, expected_version=checkpoint.version,
            access_token="fresh-token",
        )
        after = records.get_row(records.ACCOUNTS, self.account_id)
        self.assertEqual(after.get("token_revision"), after.get("token_verification_revision"))
        self.assertEqual("verified", after.get("token_verification_state"))

    def test_completion_rejects_verification_from_previous_token_generation(self):
        checkpoint = self.prepare_confirmed_pending()
        password_recovery.save_manual_password_change_session(
            checkpoint.recovery_id, **self.owner, access_token="fresh-token",
            session_info=fixtures.matching_session(self.email), protocol_session=fixtures.protocol_session(),
        )
        observed = credentials.current_reference(self.account_id, expected_token="fresh-token")
        credentials.save_session(self.account_id, "other-token")
        credentials.save_session(self.account_id, "fresh-token", session_info=fixtures.matching_session(self.email))
        with self.assertRaisesRegex(password_recovery.PasswordRecoveryError, "session_token_conflict"):
            password_recovery.complete_manual_password_change(
                checkpoint.recovery_id, **self.owner, expected_version=checkpoint.version,
                access_token="fresh-token", verification_reference=observed,
            )
        self.assertTrue(password_recovery.resume_manual_password_change(**self.owner).completion_pending)
