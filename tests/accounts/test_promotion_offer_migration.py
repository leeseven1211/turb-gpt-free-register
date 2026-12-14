"""现有账号优惠快照与历史字段的版本回填。"""

from decimal import Decimal
from unittest.mock import patch
from core.storage import records as rs
from tests.accounts.promotion_offer_support import PromotionOfferFixture, _PLUS_OFFER


from tests.storage_support import account_record_access, promotion_migration


class PromotionOfferMigrationTests(PromotionOfferFixture):

    def test_v2_backfill_uses_current_snapshot_and_legacy_fields_without_reapplying_v1(self):
        from core.storage.accounts import promotion_offers
        from core.storage.email import inventory_indexes

        promotion_migration.prepare_prior_offer_rows(_PLUS_OFFER)

        account_record_access.reset_record_schema_cache()
        with (
            patch.object(rs, "_apply_record_schema", side_effect=AssertionError("v1 已完成")),
            patch.object(inventory_indexes, "ensure_indexes", side_effect=AssertionError("v2 已完成")),
        ):
            account_record_access.initialize_record_schema()
        legacy = self._offers(10)
        self.assertEqual([(r["country"], r["plan"], r["duration_num_periods"]) for r in legacy], [("", "plus", 2)])
        self.assertEqual(promotion_offers.offer_label(legacy[0]), "Plus 半价 2个月")
        self.assertEqual(self._offers(20), [])
        self.assertEqual([(r["country"], r["duration_num_periods"], r["stale"]) for r in self._offers(30)], [
            ("VN", 3, True),
        ])
        fractional = self._offers(40)
        self.assertEqual(fractional[0]["duration_num_periods"], Decimal("1.5"))
        self.assertEqual(promotion_offers.offer_label(fractional[0]), "Plus 半价 1.5个月")
        self.assertIsNone(self._offers(50)[0]["duration_num_periods"])
        self.assertEqual([(r["kind"], r["eligible"]) for r in self._offers(60)], [("none", False)])
        for account_id, expected, legacy_codes in (
            (70, Decimal("1.5"), ["plus_50", "plus_50_2m"]), (80, 1, ["plus_50", "plus_50_1m"]),
            (90, 2, ["plus_50", "plus_50_2m"]), (100, Decimal("0.25"), ["plus_50"]),
        ):
            with self.subTest(history=account_id):
                projected, = self._offers(account_id)
                self.assertEqual(projected["duration_num_periods"], expected)
                self.assertEqual(projected["offer_key"], promotion_offers.offer_key("plus", "discount", 50, expected, "month"))
                self.assertEqual(projected["legacy_filter_values"], legacy_codes)
        self.assertTrue(promotion_migration.migration_completed(rebuild=True))
        self.assertEqual(self._offers(10), legacy)


    def test_v2_backfill_accepts_history_containing_json_not_convertible_to_jsonb(self):
        account_id = promotion_migration.prepare_prior_escaped_result()

        account_record_access.reset_record_schema_cache()
        account_record_access.initialize_record_schema()
        self.assertTrue(promotion_migration.migration_completed())
        self.assertEqual([(r["kind"], r["eligible"]) for r in self._offers(account_id)], [("none", False)])


    def test_snapshot_presence_upgrade_replaces_previous_function_on_existing_schema(self):
        promotion_migration.prepare_prior_snapshot_presence()

        with patch.object(rs, "_READY_KEY", ""):
            account_record_access.initialize_record_schema()
        presence, completed = promotion_migration.observe_escaped_snapshot_presence()
        self.assertEqual(presence, "unknown")
        self.assertTrue(completed)
