"""优惠历史证据的兼容投影与回填。"""

from decimal import Decimal
from core import db
from core.storage import records as rs
from core.storage.email.collections import insert_many
from tests.accounts.promotion_offer_support import PromotionOfferFixture


class PromotionOfferHistoryTests(PromotionOfferFixture):
    def test_legacy_none_remains_rebuildable_after_success_without_offer_fields(self):
        from core.storage.accounts.promotion_offers import TABLE_NAME, ensure_schema

        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "legacy-none-rebuild@example.test", "plus_promo_kind": "none",
            "plan_check_status": "success",
        })
        self.assertEqual([(r["kind"], r["eligible"]) for r in self._offers(account_id)], [("none", False)])
        self.assertTrue(db.update_account_plan_check(acc_id=account_id, result={
            "ok": True, "current_plan_type": "free",
        }))
        self.assertEqual([(r["kind"], r["eligible"]) for r in self._offers(account_id)], [("none", False)])
        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute(f"DELETE FROM {rs.postgres_store.qualified(TABLE_NAME)} WHERE account_id = %s", (account_id,))
            ensure_schema(conn)
        self.assertEqual([(r["kind"], r["eligible"]) for r in self._offers(account_id)], [("none", False)])

    def test_failed_recheck_preserves_legacy_none_without_a_success_timestamp(self):
        evidence = {"status": {"plan_check_status": "success"}, "flag": {"plan_check_ok": True}}
        for source, legacy in evidence.items():
            with self.subTest(source=source):
                account_id = rs.insert_row(rs.ACCOUNTS, {
                    "email": f"legacy-{source}@example.test", "current_plan_type": "free",
                    "plus_promo_kind": "none", **legacy,
                })
                previous = self._offers(account_id)
                self.assertEqual([(r["plan"], r["kind"]) for r in previous], [("plus", "none")])
                self.assertIsNone(rs.get_row(rs.ACCOUNTS, account_id)["plan_last_success_at"])
                self.assertTrue(db.claim_account_plan_check(acc_id=account_id))
                self.assertEqual(self._offers(account_id), previous)
                self.assertTrue(db.update_account_plan_check(acc_id=account_id, result={
                    "ok": False, "error": "HTTP 503",
                }))
                self.assertEqual(self._offers(account_id), previous)

    def test_collection_insert_projects_legacy_plus_metadata_without_promoted_columns(self):
        with rs.transaction() as conn:
            by_percentage, by_campaign, by_flag = insert_many(conn, rs.ACCOUNTS, [
                {
                    "email": "legacy-percentage@example.test", "plus_trial_discount_percentage": "50",
                    "plus_trial_duration_num_periods": 1.5, "plus_trial_duration_period": "months",
                    "plus_trial_campaign_id": None, "plus_trial_eligible": False,
                }, {
                    "email": "legacy-campaign@example.test", "plus_trial_discount_percentage": None,
                    "plus_trial_duration_num_periods": 1, "plus_trial_duration_period": "month",
                    "plus_trial_campaign_id": "legacy-plus-trial", "plus_trial_eligible": True,
                }, {
                    "email": "legacy-flag@example.test", "plus_trial_discount_percentage": None,
                    "plus_trial_duration_num_periods": None, "plus_trial_duration_period": None,
                    "plus_trial_campaign_id": None, "plus_trial_eligible": True,
                },
            ])
            for row, kind, eligible, percentage, periods, unit in [
                (by_percentage, "discount", True, 50, Decimal("1.5"), "month"),
                (by_campaign, "free_trial", True, None, 1, "month"),
                (by_flag, "unknown", False, None, None, None),
            ]:
                with self.subTest(kind=kind):
                    self.assertEqual([
                        (o["kind"], o["eligible"], o["discount_percentage"], o["duration_num_periods"], o["duration_period"])
                        for o in self._offers(row["id"], conn=conn)
                    ], [(kind, eligible, percentage, periods, unit)])

    def test_direct_patch_updates_legacy_duration_when_only_json_keeps_the_value(self):
        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "legacy-duration-patch@example.test", "plus_promo_kind": "discount",
            "plus_promo_discount_percentage": 50, "plus_trial_duration_num_periods": 1.5,
            "plus_promo_duration_period": "month",
        })
        self.assertTrue(rs.patch_row(rs.ACCOUNTS, account_id, {"plus_trial_duration_num_periods": "2.25"}))
        rows = self._offers(account_id)
        self.assertEqual([r["duration_num_periods"] for r in rows], [Decimal("2.25")])

    def test_legacy_float_key_is_independent_of_session_precision(self):
        from core.storage.accounts.promotion_offers import offer_key

        percentage = 49.99999999999999
        with rs.transaction() as conn:
            with conn.cursor() as cur:
                cur.execute("SET LOCAL extra_float_digits = 0")
            account_id = rs.insert_row(rs.ACCOUNTS, {
                "email": "legacy-float@example.test", "plus_promo_kind": "discount",
                "plus_promo_discount_percentage": percentage,
            }, conn=conn)
            rows = self._offers(account_id, conn=conn)
            self.assertEqual([r["offer_key"] for r in rows], [offer_key("plus", "discount", percentage, None, None)])
            self.assertEqual(rows[0]["discount_percentage"], Decimal("49.99999999999999"))
