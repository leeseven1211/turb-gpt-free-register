"""TotpSecretTests 的分组测试；原测试类保留收集身份和生命周期。"""

import json
from core import db
from tests.storage_support import db_storage_backend_row_facts1


class TotpSecretTestsCases1:
    def test_secret_lands_on_both_account_and_mailbox(self):
        self.assertTrue(db.update_account_totp_secret("totp@example.test", "SECRET123"))
        self.assertEqual(
            db_storage_backend_row_facts1.secret_lands_on_both_account_and_mailbox_get_row_by_29()["totp_secret"],
            "SECRET123",
        )
        self.assertEqual(
            db_storage_backend_row_facts1.secret_lands_on_both_account_and_mailbox_get_row_by_30()["totp_secret"],
            "SECRET123",
        )

    def test_missing_mailbox_still_updates_the_account(self):
        db_storage_backend_row_facts1.missing_mailbox_still_updates_the_account_insert_row_31(
            {"email": "lonely@example.test"}
        )
        self.assertTrue(db.update_account_totp_secret("lonely@example.test", "ONLYACC"))
        self.assertEqual(
            db_storage_backend_row_facts1.missing_mailbox_still_updates_the_account_get_row_by_32()["totp_secret"],
            "ONLYACC",
        )

    def test_setup_pending_flag_round_trips_through_extra_json(self):
        db.update_account_totp_secret("totp@example.test", "S1", setup_pending=True)
        row = db_storage_backend_row_facts1.setup_pending_flag_round_trips_through_extra_json_get_row_by_33()
        self.assertIn("totp_setup_pending", json.loads(row["extra_json"]))

        db.update_account_totp_secret("totp@example.test", "S1", setup_pending=False)
        row = db_storage_backend_row_facts1.setup_pending_flag_round_trips_through_extra_json_get_row_by_34()
        self.assertIsNone(row["extra_json"])

    def test_successful_twofa_checkpoint_clears_previous_pending_flag(self):
        db.update_account_totp_secret("totp@example.test", "S1", setup_pending=True)

        db.insert_account(
            email="totp@example.test",
            access_token="token-1",
            totp_secret="S1",
            extra={
                "twofa": {
                    "status": "success",
                    "ok": True,
                    "message": "2FA 已启用",
                },
            },
        )

        row = db_storage_backend_row_facts1.successful_twofa_checkpoint_clears_previous_pending_flag_get_row_by_35()
        extra = json.loads(row.get("extra_json") or "{}")
        self.assertNotIn("totp_setup_pending", extra)
        self.assertEqual(extra["twofa"]["status"], "success")

    def test_replacement_secret_stays_pending_until_activation(self):
        self.assertTrue(db.update_account_totp_secret("totp@example.test", "OLDSECRET"))
        self.assertTrue(db.mark_account_totp_disabled_for_rotation("totp@example.test"))
        row = db_storage_backend_row_facts1.replacement_secret_stays_pending_until_activation_get_row_by_36()
        self.assertIsNone(row.get("totp_secret"))
        self.assertEqual("OLDSECRET", json.loads(row["extra_json"])["totp_previous_secret"])
        self.assertTrue(db.stage_account_totp_secret("totp@example.test", "NEWSECRET"))
        row = db_storage_backend_row_facts1.replacement_secret_stays_pending_until_activation_get_row_by_37()
        self.assertEqual("NEWSECRET", json.loads(row["extra_json"])["totp_pending_secret"])

        self.assertTrue(db.clear_account_totp_pending("totp@example.test"))
        row = db_storage_backend_row_facts1.replacement_secret_stays_pending_until_activation_get_row_by_38()
        self.assertNotIn("totp_pending_secret", json.loads(row.get("extra_json") or "{}"))

        self.assertTrue(db.update_account_totp_secret("totp@example.test", "NEWSECRET", setup_pending=False))
        row = db_storage_backend_row_facts1.replacement_secret_stays_pending_until_activation_get_row_by_39()
        self.assertEqual("NEWSECRET", row.get("totp_secret"))
        self.assertNotIn("totp_previous_secret", json.loads(row.get("extra_json") or "{}"))

    def test_empty_secret_and_unknown_email_are_rejected(self):
        self.assertFalse(db.update_account_totp_secret("totp@example.test", "  "))
        self.assertFalse(db.update_account_totp_secret("nobody@example.test", "X"))
