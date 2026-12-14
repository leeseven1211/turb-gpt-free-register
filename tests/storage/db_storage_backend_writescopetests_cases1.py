"""WriteScopeTests 的分组测试；原测试类保留收集身份和生命周期。"""

from core import db
from core.storage import records as rs
from tests.storage_support import db_storage_backend_scenario
from tests.storage_support import db_storage_backend_row_facts1
from tests.storage_support import db_storage_backend_database_facts1
from tests.storage_support import db_storage_backend_transaction_facts1


class WriteScopeTestsCases1:
    def test_single_field_update_touches_exactly_one_row(self):
        """改造前这里会重写整个集合；现在只应有一行被物理写入。"""
        before = self._row_versions()
        db.update_account_note(self.ids[2], "只改这一条")
        after = self._row_versions()

        changed = sorted(i for i in after if before.get(i) != after[i])
        self.assertEqual(changed, [self.ids[2]])

    def test_note_survives_an_unrelated_concurrent_update(self):
        db.update_account_note(self.ids[0], "备注保留")
        db.update_account_note(self.ids[1], "另一条备注")
        self.assertEqual(db.get_account(self.ids[0])["note"], "备注保留")
        self.assertEqual(db.get_account(self.ids[1])["note"], "另一条备注")

    def test_quota_snapshot_round_trips_and_failed_refresh_keeps_last_success(self):
        account_id = self.ids[0]
        quota_windows = [
            {
                "kind": "five_hour",
                "label": "5小时限额",
                "used_percent": 12,
                "remaining_percent": 88,
                "window_seconds": 18000,
            }
        ]
        self.assertTrue(
            db.update_account_plan_check(
                acc_id=account_id,
                result={
                    "ok": True,
                    "checked_at": "2026-09-14T10:00:00",
                    "current_plan_type": "free",
                    "plus_trial_eligible": False,
                    "quota_status": "success",
                    "quota_checked_at": "2026-09-14T10:00:00",
                    "quota_type": "5小时限额",
                    "quota_windows": quota_windows,
                },
            )
        )
        self.assertTrue(
            db.update_account_plan_check(
                acc_id=account_id,
                result={
                    "ok": True,
                    "checked_at": "2026-09-14T10:05:00",
                    "current_plan_type": "free",
                    "plus_trial_eligible": False,
                    "quota_status": "failed",
                    "quota_checked_at": "2026-09-14T10:05:00",
                    "quota_error": "HTTP 503",
                },
            )
        )

        row = db.get_account(account_id)
        self.assertEqual(row["quota_status"], "failed")
        self.assertEqual(row["quota_type"], "5小时限额")
        self.assertEqual(row["quota_windows"], quota_windows)
        self.assertEqual(row["quota_error"], "HTTP 503")

    def test_half_price_promotion_is_persisted_without_legacy_trial_eligibility(self):
        account_id = self.ids[0]
        self.assertTrue(
            db.update_account_plan_check(
                acc_id=account_id,
                result={
                    "ok": True,
                    "checked_at": "2026-09-21T10:00:00",
                    "current_plan_type": "free",
                    "plus_promo_kind": "discount",
                    "plus_promo_eligible": True,
                    "plus_discount_eligible": True,
                    "plus_promo_campaign_id": "plus-50-off-2-months",
                    "plus_promo_discount_percentage": 50,
                    "plus_promo_duration_num_periods": 2,
                    "plus_promo_duration_period": "month",
                },
            )
        )

        row = db.get_account(account_id)
        self.assertEqual(row["plus_promo_kind"], "discount")
        self.assertTrue(row["plus_promo_eligible"])
        self.assertTrue(row["plus_discount_eligible"])
        self.assertFalse(row["plus_trial_eligible"])
        self.assertEqual(row["plus_promo_discount_percentage"], 50)
        stored = (
            db_storage_backend_scenario.half_price_promotion_is_persisted_without_legacy_trial_eligibility_database_9(
                account_id
            )
        )
        self.assertEqual(stored["plus_promo_kind"], "discount")
        self.assertEqual(stored["plus_promo_discount_percentage"], 50)
        self.assertEqual(stored["account_promotion_value"], "half_price")
        self.assertNotIn("plus_promo_kind", stored["data"])
        self.assertNotIn("plus_promo_discount_percentage", stored["data"])

    def test_legacy_promotion_json_is_backfilled_into_indexed_columns(self):
        account_id = (
            db_storage_backend_row_facts1.legacy_promotion_json_is_backfilled_into_indexed_columns_insert_row_13(
                {
                    "email": "legacy-half-price@example.test",
                    "plan_type": "free",
                    "current_plan_type": "free",
                    "plan_check_status": "success",
                    "plan_check_ok": True,
                    "plus_trial_eligible": False,
                    "plus_trial_campaign_id": "plus-50-off-2-months",
                    "plus_trial_discount_percentage": 50,
                    "plus_trial_duration_num_periods": 2,
                    "plus_trial_duration_period": "month",
                }
            )
        )

        rs.reset_ready()
        db_storage_backend_row_facts1.legacy_promotion_json_is_backfilled_into_indexed_columns_init_14()

        indexes, stored = (
            db_storage_backend_transaction_facts1.legacy_promotion_json_is_backfilled_into_indexed_columns_facts_2(
                account_id
            )
        )

        self.assertEqual(stored["plus_promo_kind"], "discount")
        self.assertTrue(stored["plus_promo_eligible"])
        self.assertTrue(stored["plus_discount_eligible"])
        self.assertEqual(stored["plus_promo_discount_percentage"], 50)
        self.assertEqual(stored["account_promotion_value"], "half_price")
        self.assertEqual(stored["data"]["plus_trial_discount_percentage"], 50)
        self.assertIn("idx_registered_accounts_archived_plus_promo_kind", indexes)
        self.assertIn(
            "idx_registered_accounts_archived_account_promotion_value_id",
            indexes,
        )

        # 迁移和 WebUI 重启之间，旧进程可能仍把新字段写回 JSONB；下次初始化要
        # 以该片段为准重新归一化，并清掉重复键，避免列和 JSONB 长期漂移。
        db_storage_backend_database_facts1.legacy_promotion_json_is_backfilled_into_indexed_columns_facts_1(account_id)
        rs.reset_ready()
        db_storage_backend_row_facts1.legacy_promotion_json_is_backfilled_into_indexed_columns_init_15()
        reconciled = db_storage_backend_scenario.legacy_promotion_json_is_backfilled_into_indexed_columns_database_16(
            account_id
        )
        self.assertEqual(reconciled["plus_promo_discount_percentage"], 20)
        self.assertEqual(reconciled["account_promotion_value"], "other_discount")
        self.assertNotIn("plus_promo_kind", reconciled["data"])
        self.assertNotIn("plus_promo_discount_percentage", reconciled["data"])
