from __future__ import annotations
from unittest.mock import patch
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_record_access




class EmailChangeStorageTestsCases1:
    def test_writeback_is_atomic_and_preserves_original_mailbox_material(self):
        from core.storage import accounts

        account_record_fixtures.create_outlook_mailbox(

            {
                "email": "old@example.test",
                "status": "used",
                "used_at": "2026-09-01T12:00:00",
                "registered_account_id": self.account_id,
            },
        )
        self.assertTrue(
            accounts.finish_account_email_change(
                self.account_id,
                ok=True,
                new_email="new@example.test",
                source="outlook",
                material_line="new@example.test----new-pass----new-client----new-refresh",
            )
        )
        row = account_record_access.account_snapshot(self.account_id)
        self.assertEqual("new@example.test", row["email"])
        self.assertEqual("outlook", row["email_source"])
        self.assertEqual("", row.get("access_token") or "")
        self.assertEqual(
            "old@example.test----mail-pass----client----refresh",
            row["original_email_line"],
        )
        self.assertEqual("new@example.test----new-pass----new-client----new-refresh", row["email_change_material_line"])
        self.assertIn("account_password", row["extra_json"])
        public_account = accounts.get_account(self.account_id)
        self.assertNotIn("email_change_material_line", public_account)

        old_pool = account_record_access.outlook_snapshot_by_email("old@example.test")
        self.assertEqual("replaced", old_pool["status"])
        self.assertEqual(self.account_id, old_pool["registered_account_id"])
        self.assertIn("邮箱已换绑", old_pool.get("note") or "")

        from core import db

        self.assertFalse(
            db.release_unconsumed_outlook("old@example.test", note="不应恢复")
        )
        old_pool_after_release = account_record_access.outlook_snapshot_by_email("old@example.test")
        self.assertEqual("replaced", old_pool_after_release["status"])

    def test_success_writeback_keeps_recent_login_token_for_post_change_live_check(self):
        from core.storage import accounts

        token = (
            "eyJhbGciOiJub25lIiwidHlwIjoiSldUIn0."
            "eyJleHAiOjQxMDAwMDAwMDAsInN1YiI6InRlc3QiLCJhY2NvdW50X2lkIjoiMSJ9."
            "signature"
        )
        with patch(
            "core.accounts.plans.client.token_claims",
            return_value={"token_expires_at": "2100-01-01T00:00:00+00:00", "token_expired": False},
        ):
            self.assertTrue(
                accounts.finish_account_email_change(
                    self.account_id,
                    ok=True,
                    new_email="new@example.test",
                    source="outlook",
                    access_token=token,
                )
            )
        row = account_record_access.account_snapshot(self.account_id)
        self.assertEqual(token, row["access_token"])
        self.assertEqual("2100-01-01T00:00:00+00:00", row["token_expires_at"])
        self.assertFalse(row["token_expired"])

    def test_failed_writeback_does_not_change_current_email(self):
        from core.storage import accounts

        self.assertTrue(
            accounts.finish_account_email_change(
                self.account_id,
                ok=False,
                new_email="new@example.test",
                source="outlook",
                error="remote rejected",
            )
        )
        row = account_record_access.account_snapshot(self.account_id)
        self.assertEqual("old@example.test", row["email"])
        self.assertEqual("old-at", row["access_token"])
        self.assertEqual("remote rejected", row["email_change_error"])

    def test_email_change_stage_claim_uses_jsonb_projection(self):
        from core.storage import db_legacy

        self.assertTrue(
            db_legacy.claim_account_email_change(
                self.account_id,
                "outlook",
                "test",
            )
        )
        self.assertTrue(
            db_legacy.mark_account_email_change_running(
                self.account_id,
                "new@example.test",
                source="outlook",
            )
        )
        row = account_record_access.account_snapshot(self.account_id)
        self.assertEqual("running", row["email_change_status"])
        self.assertEqual("new@example.test", row["email_change_target"])
