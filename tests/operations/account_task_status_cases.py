"""账号废号、凭据与查活持久化回归。"""
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from core.accounts import token_refresh as token_refresh_service
from core.storage import accounts as account_store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_account_facts as fixture

from tests.operations.account_task_time_support import _jwt_with_exp


class AccountStatusTests(PostgresTestCase):
    def test_mark_account_deactivated_propagates_to_codex_credential(self):
        account_id = record_fixtures.seed_accounts([{
            "email": "dead-codex@example.com",
            "codex_status": "success",
        }])[0]
        fixture.seed_valid_codex_credential("dead-codex@example.com")

        self.assertTrue(account_store.mark_account_deactivated(
            account_id,
            reason="account_deactivated",
            source="account_setup",
        ))

        credential = fixture.credential_by_filename("codex-dead-codex@example.com-free.json")
        self.assertEqual("deactivated", credential["oauth_status"])
        self.assertEqual("deactivated", credential["oauth_account_status"])
        self.assertTrue(credential["oauth_reauth_required"])

    def test_mark_account_deactivated_updates_status_and_source(self):
        account_id = record_fixtures.seed_accounts([{
            "email": "dead@example.com",
            "codex_status": "skipped",
            "codex_credential_state": "valid",
        }])[0]

        self.assertTrue(account_store.mark_account_deactivated(
            account_id,
            reason="account_deactivated",
            source="account_setup",
        ))

        row = record_fixtures.snapshot_account(account_id)
        self.assertEqual("deactivated", row["account_status"])
        self.assertEqual("deactivated", row["codex_status"])
        self.assertEqual("deactivated", row["codex_credential_state"])
        self.assertEqual("account_deactivated", row["account_status_reason"])
        self.assertEqual("account_setup", row["account_status_source"])

    def test_deactivated_liveness_propagates_to_codex_credential(self):
        account_id = record_fixtures.seed_accounts([{
            "email": "dead-live-codex@example.com",
            "codex_status": "success",
        }])[0]
        fixture.seed_valid_codex_credential("dead-live-codex@example.com")

        self.assertTrue(account_store.update_account_liveness(account_id, {
            "ok": False,
            "status": "deactivated",
            "error": "account_deactivated",
        }))

        credential = fixture.credential_by_filename("codex-dead-live-codex@example.com-free.json")
        self.assertEqual("deactivated", credential["oauth_status"])
        self.assertEqual("deactivated", credential["oauth_account_status"])

    def test_liveness_persists_only_safe_auth_fingerprint_summary(self):
        record_fixtures.seed_accounts([{"id": 7, "email": "safe@example.com", "access_token": "old"}])
        self.assertTrue(account_store.update_account_liveness(7, {
            "ok": True,
            "status": "live",
            "auth_method": "password_totp",
            "fingerprint": {
                "source": "protocol",
                "profile_ref": "abc123",
                "screen_width": 1440,
                "device_id": "private-device-id",
                "oai_session_id": "private-session-id",
                "proxy_url": "http://user:password@example.test:8080",
            },
        }))
        row = record_fixtures.snapshot_account(7)

        self.assertEqual("protocol", row["last_auth_fingerprint"]["source"])
        self.assertEqual(1440, row["last_auth_fingerprint"]["screen_width"])
        self.assertNotIn("device_id", row["last_auth_fingerprint"])
        self.assertNotIn("oai_session_id", row["last_auth_fingerprint"])
        self.assertNotIn("proxy_url", row["last_auth_fingerprint"])
        self.assertNotIn("private-device-id", row["last_auth_fingerprint_text"])

    def test_deactivated_liveness_result_persists_independent_account_status(self):
        record_fixtures.seed_accounts([{"id": 7, "email": "dead@example.com", "access_token": "old"}])
        self.assertTrue(account_store.update_account_liveness(7, {
            "ok": False,
            "status": "deactivated",
            "checked_at": "2026-08-14T12:00:00",
            "error": "account_deactivated",
        }))
        row = record_fixtures.snapshot_account(7)
        self.assertEqual("deactivated", row["account_status"])
        self.assertEqual("account_deactivated", row["account_status_reason"])
        self.assertTrue(account_store.account_is_deactivated(row))

    def test_non_deactivated_failure_does_not_mark_account(self):
        record_fixtures.seed_accounts([{"id": 7, "email": "maybe@example.com", "access_token": "old"}])
        account_store.update_account_liveness(7, {
            "ok": False,
            "status": "failed",
            "http_status": 403,
            "error": "AT rejected",
        })
        row = record_fixtures.snapshot_account(7)
        self.assertNotEqual("deactivated", row.get("account_status"))
        self.assertEqual(403, row.get("live_check_http_status"))

    def test_only_due_token_is_force_refreshed(self):
        now = datetime.now(timezone.utc)
        accounts = [
            {"id": 1, "email": "due@example.com", "access_token": _jwt_with_exp(now + timedelta(hours=3))},
            {"id": 2, "email": "later@example.com", "access_token": _jwt_with_exp(now + timedelta(days=5))},
        ]
        with (
            patch.object(token_refresh_service.db, "list_accounts", return_value=accounts),
            patch.object(token_refresh_service.db, "sync_account_token_metadata", return_value=2),
            patch("core.accounts.liveness.service.enqueue_account_live_check", return_value={"accepted": True}) as enqueue,
            patch.object(token_refresh_service, "_REFRESH_BEFORE_HOURS", 24),
        ):
            result = token_refresh_service.enqueue_due_accounts()
        self.assertEqual(1, result["started"])
        enqueue.assert_called_once_with(
            account_id=1,
            email="due@example.com",
            trigger="token_refresh_scheduled",
            proxy=None,
            force_refresh=True,
        )
