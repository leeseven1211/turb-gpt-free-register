"""套餐查询只在账号进入 Plus 时解除旧归档。"""
from core import db
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures, account_business_transaction


class AccountPlanArchiveTransitionTests(PostgresTestCase):
    def test_only_successful_transition_to_plus_clears_archive(self):
        account_id, = record_fixtures.seed_accounts([{
            "email": "transition@example.test", "current_plan_type": "free",
            "archived": True, "archived_at": "2026-10-01",
        }])
        for result in (
            {"ok": False, "current_plan_type": "plus"},
            {"ok": True, "current_plan_type": "free (Plus trial)"},
            {"ok": True, "current_plan_type": "pro"},
            {"ok": True},
        ):
            with self.subTest(result=result):
                self.assertTrue(db.update_account_plan_check(acc_id=account_id, result=result))
                self.assertEqual("2026-10-01", db.get_account(account_id)["archived_at"])

        self.assertTrue(db.update_account_plan_check(
            email="transition@example.test", result={"ok": True, "current_plan_type": " ChatGPT_Plus "},
        ))
        updated = db.get_account(account_id)
        self.assertFalse(updated["archived"])
        self.assertIsNone(updated.get("archived_at"))

        self.assertTrue(db.archive_account(account_id))
        archive_time = db.get_account(account_id)["archived_at"]
        for result in (
            {"ok": False, "current_plan_type": "free"},
            {"ok": True, "current_plan_type": "plus"},
            {"ok": True, "current_plan_type": "free"},
        ):
            with self.subTest(result=result):
                self.assertTrue(db.update_account_plan_check(acc_id=account_id, result=result))
                row = db.get_account(account_id)
                self.assertTrue(row["archived"])
                self.assertEqual(archive_time, row["archived_at"])

    def test_historical_plus_and_blank_current_plan_keep_manual_archive(self):
        account_id, = record_fixtures.seed_accounts([{
            "email": "legacy@example.test", "current_plan_type": "  ", "plan_type": "CHATGPT_PLUS",
            "archived": True, "archived_at": "2026-10-01",
        }])
        with account_business_transaction.record_transaction() as transaction:
            self.assertTrue(transaction.update_plan_check(
                account_id, {"ok": True, "current_plan_type": "plus"},
            ))
        self.assertTrue(db.get_account(account_id)["archived"])
        self.assertEqual("2026-10-01", db.get_account(account_id)["archived_at"])
