"""套餐查验保存、投影稳定性与写入原子性。"""

from decimal import Decimal
from core import db
from core.accounts.plans.countries import aggregate_country_results
from core.storage.accounts import plan_countries
from tests.accounts.promotion_offer_support import PromotionOfferFixture, _PLUS_OFFER
from tests.storage_support import account_record_fixtures
from tests.storage_support import account_record_access, promotion_records


class PromotionOfferPlanUpdateTests(PromotionOfferFixture):
    def test_plan_save_preserves_unrounded_legacy_duration_for_dynamic_offer(self):
        from core.storage.accounts.promotion_offers import offer_key

        for index, duration in enumerate((1.5, 2.5)):
            with self.subTest(duration=duration):
                account_id = account_record_fixtures.create_account({"email": f"legacy-saved-fraction-{index}@example.test"})
                self.assertTrue(db.update_account_plan_check(acc_id=account_id, result={
                    "ok": True, "current_plan_type": "free", "plus_trial_discount_percentage": 50,
                    "plus_trial_duration_num_periods": duration, "plus_trial_duration_period": "month",
                }))
                account = account_record_fixtures.snapshot_account(account_id)
                self.assertIn(account["plus_promo_duration_num_periods"], (2, 3))
                self.assertEqual(account["plus_trial_duration_num_periods"], duration)
                row, = self._offers(account_id)
                self.assertEqual(row["duration_num_periods"], Decimal(str(duration)))
                self.assertEqual(row["offer_key"], offer_key("plus", "discount", 50, duration, "month"))
                legacy_periods = account["plus_promo_duration_num_periods"]
                self.assertEqual(row["legacy_filter_values"], ["plus_50", f"plus_50_{legacy_periods}m"])
                explicit_periods = 1 if duration == 1.5 else 4
                self.assertTrue(account_record_fixtures.update_account(account_id, {
                    "plus_promo_duration_num_periods": explicit_periods,
                }))
                updated, = self._offers(account_id)
                self.assertEqual(updated["duration_num_periods"], explicit_periods)
                expected = ["plus_50", "plus_50_1m"] if explicit_periods == 1 else ["plus_50"]
                self.assertEqual(updated["legacy_filter_values"], expected)

    def test_plan_save_recovers_positive_fraction_rounded_to_zero(self):
        from core.storage.accounts.promotion_offers import offer_key

        account_id = account_record_fixtures.create_account({"email": "legacy-subperiod@example.test"})
        self.assertTrue(db.update_account_plan_check(acc_id=account_id, result={
            "ok": True, "current_plan_type": "free", "plus_trial_discount_percentage": 50,
            "plus_trial_duration_num_periods": 0.25, "plus_trial_duration_period": "month",
        }))
        account = account_record_fixtures.snapshot_account(account_id)
        self.assertEqual(account["plus_promo_duration_num_periods"], 0)
        row, = self._offers(account_id)
        self.assertEqual(row["duration_num_periods"], Decimal("0.25"))
        self.assertEqual(row["offer_key"], offer_key("plus", "discount", 50, 0.25, "month"))
        self.assertEqual(row["legacy_filter_values"], ["plus_50"])

    def test_plan_save_preserves_new_plus_duration_until_explicit_periods_change(self):
        from core.storage.accounts.promotion_offers import offer_key

        for duration, promoted_periods, legacy_codes in (
            (1.5, 2, ["plus_50", "plus_50_2m"]),
            (0.25, 0, ["plus_50"]),
        ):
            with self.subTest(duration=duration):
                account_id = account_record_fixtures.create_account({"email": f"new-plus-fraction-{promoted_periods}@example.test"})
                self.assertTrue(db.update_account_plan_check(acc_id=account_id, result={
                    "ok": True, "current_plan_type": "free", "plus_promo_kind": "discount",
                    "plus_promo_discount_percentage": 50, "plus_promo_duration_num_periods": duration,
                    "plus_promo_duration_period": "month",
                }))
                account = account_record_fixtures.snapshot_account(account_id)
                self.assertEqual(account["plus_promo_duration_num_periods"], promoted_periods)
                self.assertIsNone(account.get("plus_trial_duration_num_periods"))
                original, = self._offers(account_id)
                self.assertEqual(original["duration_num_periods"], Decimal(str(duration)))
                self.assertEqual(original["offer_key"], offer_key("plus", "discount", 50, duration, "month"))
                self.assertEqual(original["legacy_filter_values"], legacy_codes)

                self.assertTrue(account_record_fixtures.update_account(account_id, {"plus_promo_duration_num_periods": 1}))
                changed, = self._offers(account_id)
                self.assertEqual(changed["duration_num_periods"], 1)
                self.assertEqual(changed["offer_key"], offer_key("plus", "discount", 50, 1, "month"))
                self.assertEqual(changed["legacy_filter_values"], ["plus_50", "plus_50_1m"])

                self.assertTrue(account_record_fixtures.update_account(account_id, {"plus_promo_duration_num_periods": promoted_periods}))
                changed_again, = self._offers(account_id)
                self.assertEqual(changed_again["duration_num_periods"], promoted_periods or None)
                self.assertEqual(changed_again["legacy_filter_values"], legacy_codes)

    def test_plan_success_without_offer_fields_keeps_new_plus_duration(self):
        account_id = account_record_fixtures.create_account({"email": "new-plus-fraction-unchanged@example.test"})
        self.assertTrue(db.update_account_plan_check(acc_id=account_id, result={
            "ok": True, "checked_at": "2026-11-20T02:00:00+00:00", "plus_promo_kind": "discount",
            "plus_promo_discount_percentage": 50, "plus_promo_duration_num_periods": 1.5,
            "plus_promo_duration_period": "month",
        }))
        original, = self._offers(account_id)
        self.assertEqual(original["duration_num_periods"], Decimal("1.5"))
        self.assertTrue(db.update_account_plan_check(acc_id=account_id, result={
            "ok": True, "checked_at": "2026-11-21T02:00:00+00:00", "current_plan_type": "free",
        }))
        self.assertEqual(self._offers(account_id), [original])

    def test_evidence_only_changes_keep_identical_projection_rows(self):
        account_id = account_record_fixtures.create_account({
            "email": "evidence-only@example.test", "account_promotions": [_PLUS_OFFER],
        })
        before = self._offers(account_id)
        self.assertEqual(len(before), 1)
        self.assertTrue(account_record_fixtures.update_account(account_id, {
            "account_promotions": [{**_PLUS_OFFER, "title": "更新活动名", "checkout_status": "ready"}],
        }))
        self.assertEqual(self._offers(account_id), before)

    def test_unrelated_patch_and_archive_keep_projection_rows(self):
        account_id = account_record_fixtures.create_account({
            "email": "archive@example.test", "account_promotions": [_PLUS_OFFER],
        })
        rows = self._offers(account_id)
        self.assertEqual(len(rows), 1)
        self.assertTrue(account_record_fixtures.update_account(account_id, {"note": "已核对"}))
        self.assertTrue(account_record_fixtures.update_account(account_id, {"archived": True}))
        self.assertTrue(account_record_fixtures.snapshot_account(account_id)["archived"])
        self.assertEqual(self._offers(account_id), rows)
        self.assertEqual(account_record_access.delete_accounts([account_id]), 1)
        self.assertEqual(self._offers(account_id), [])

    def test_country_checkpoint_does_not_publish_offer_until_summary_is_saved(self):
        account_id = account_record_fixtures.create_account({
            "email": "country-checkpoint@example.test", "account_promotions": [_PLUS_OFFER],
        })
        rows = self._offers(account_id)
        plan_countries.initialize_country_checks(account_id, ["JP"])
        countries = plan_countries.record_country_result(account_id, "JP", {
            "ok": True, "current_plan_type": "free", "account_promotions": [{
                **_PLUS_OFFER, "duration_num_periods": 2,
            }],
        })
        self.assertEqual(self._offers(account_id), rows)

        self.assertTrue(plan_countries.save_country_summary(account_id, aggregate_country_results(countries)))
        self.assertEqual([(r["country"], r["duration_num_periods"]) for r in self._offers(account_id)], [("JP", 2)])

    def test_collection_insert_and_versioned_write_are_atomic_with_the_account(self):
        with promotion_records.transaction() as transaction:
            account, = transaction.insert_accounts([{
                "email": "collection@example.test", "account_promotions": [_PLUS_OFFER],
            }])
            account_id = account["id"]
            self.assertEqual(len(self._offers(account_id, transaction=transaction)), 1)
        previous = self._offers(account_id)
        version = account_record_fixtures.snapshot_account(account_id, include_version=True)["__record_version"]
        with self.assertRaisesRegex(RuntimeError, "模拟回滚"):
            with promotion_records.transaction() as transaction:
                self.assertTrue(transaction.update_account_if_version(account_id, {
                    "data": {"account_promotions": []},
                }, version))
                self.assertEqual(self._offers(account_id, transaction=transaction), [])
                raise RuntimeError("模拟回滚")
        self.assertEqual(self._offers(account_id), previous)
        self.assertEqual(account_record_fixtures.snapshot_account(account_id)["account_promotions"], [_PLUS_OFFER])
        self.assertTrue(account_record_access.update_account_if_version(account_id, {
            "data": {"account_promotions": []},
        }, version))
        self.assertEqual(self._offers(account_id), [])
