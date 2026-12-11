"""现有账号优惠快照与历史字段的版本回填。"""

import json
from decimal import Decimal
from unittest.mock import patch
from core.storage import records as rs
from tests.accounts.promotion_offer_support import PromotionOfferFixture, _PLUS_OFFER


class PromotionOfferMigrationTests(PromotionOfferFixture):
    def test_v2_backfill_uses_current_snapshot_and_legacy_fields_without_reapplying_v1(self):
        from core.storage.accounts import promotion_offers
        from core.storage.email import inventory_indexes

        rs.init()
        accounts = rs.postgres_store.qualified(rs.ACCOUNTS.name)
        migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
        offers = rs.postgres_store.qualified(promotion_offers.TABLE_NAME)
        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute(f"DROP TRIGGER sync_account_promotion_offers ON {accounts}")
            cur.execute(f"DROP TABLE {offers}")
            cur.execute(
                f"DELETE FROM {migrations} WHERE version >= %s",
                (rs._PROMOTION_OFFERS_SCHEMA_VERSION,),
            )
            for account_id, periods, snapshot in [
                (10, 2, {}),
                (20, 2, {"account_promotions": []}),
                (30, 2, {"account_promotions": [
                    {**_PLUS_OFFER, "duration_num_periods": 3, "country": "VN", "stale": True},
                ]}),
                (40, None, {"plus_trial_duration_num_periods": 1.5}),
                (50, None, {"plus_trial_duration_num_periods": "不是数字"}),
            ]:
                cur.execute(
                    f"""INSERT INTO {accounts} (
                        id, email, created_at, updated_at, plus_promo_kind,
                        plus_promo_discount_percentage, plus_promo_duration_num_periods,
                        plus_promo_duration_period, data
                    ) VALUES (%s, %s, '', '', 'discount', 50, %s, 'months', %s::jsonb)""",
                    (account_id, f"fixture-{account_id}@example.test", periods, json.dumps(snapshot)),
                )
            cur.execute(f"""INSERT INTO {accounts} (
                    id, email, created_at, updated_at, plan_check_status, plus_promo_kind
                ) VALUES (60, 'legacy-none-backfill@example.test', '', '', 'success', 'none')""")
            checked_at = "2026-11-20T02:00:00+00:00"
            for account_id, periods, raw_periods, result_checked_at in (
                (70, 2, 1.5, checked_at),
                (80, 1, 1.5, checked_at),
                (90, 2, 1.5, "2026-11-19T02:00:00+00:00"),
                (100, 0, 0.25, None),
            ):
                result = {
                    "ok": True, "plus_promo_kind": "discount", "plus_promo_discount_percentage": 50,
                    "plus_promo_duration_num_periods": raw_periods, "plus_promo_duration_period": "month",
                }
                if result_checked_at is not None:
                    result["checked_at"] = result_checked_at
                cur.execute(
                    f"""INSERT INTO {accounts} (
                        id, email, created_at, updated_at, plan_check_status, plan_last_success_at,
                        plus_promo_kind, plus_promo_discount_percentage, plus_promo_duration_num_periods,
                        plus_promo_duration_period, data
                    ) VALUES (%s, %s, '', '', 'success', %s, 'discount', 50, %s, 'month', %s::jsonb)""",
                    (account_id, f"fixture-{account_id}@example.test", checked_at, periods, json.dumps({
                        "plan_last_success_result_json": json.dumps(result),
                    })),
                )

        rs.reset_ready()
        with (
            patch.object(rs, "_apply_record_schema", side_effect=AssertionError("v1 已完成")),
            patch.object(inventory_indexes, "ensure_indexes", side_effect=AssertionError("v2 已完成")),
        ):
            rs.init()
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
        with rs._connect() as conn:
            self.assertTrue(rs._migration_completed(conn, rs._PROMOTION_OFFERS_SCHEMA_VERSION))
            promotion_offers.ensure_schema(conn)
        self.assertEqual(self._offers(10), legacy)

    def test_v2_backfill_accepts_history_containing_json_not_convertible_to_jsonb(self):
        from core.storage.accounts.promotion_offers import TABLE_NAME

        rs.init()
        accounts = rs.postgres_store.qualified(rs.ACCOUNTS.name)
        migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
        offers = rs.postgres_store.qualified(TABLE_NAME)
        prior_result = json.dumps({"details": chr(0)})
        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute(f"DROP TRIGGER sync_account_promotion_offers ON {accounts}")
            cur.execute(f"DROP TABLE {offers}")
            cur.execute(
                f"DELETE FROM {migrations} WHERE version >= %s",
                (rs._PROMOTION_OFFERS_SCHEMA_VERSION,),
            )
            cur.execute(
                f"""INSERT INTO {accounts} (
                    email, created_at, updated_at, plan_check_status, plus_promo_kind, data
                ) VALUES ('legacy-escaped-result@example.test', '', '', 'success', 'none', %s::JSONB)
                RETURNING id""",
                (json.dumps({"plan_last_success_result_json": prior_result}),),
            )
            account_id = cur.fetchone()["id"]

        rs.reset_ready()
        rs.init()
        with rs._connect() as conn:
            self.assertTrue(rs._migration_completed(conn, rs._PROMOTION_OFFERS_SCHEMA_VERSION))
        self.assertEqual([(r["kind"], r["eligible"]) for r in self._offers(account_id)], [("none", False)])

    def test_snapshot_presence_upgrade_replaces_previous_function_on_existing_schema(self):
        rs.init()
        function = rs.postgres_store.qualified("project_account_snapshot_presence")
        accounts = rs.postgres_store.qualified(rs.ACCOUNTS.name)
        migrations = rs.postgres_store.qualified(rs._SCHEMA_MIGRATIONS)
        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT pg_get_functiondef(%s::regprocedure) AS ddl", (f"{function}(jsonb)",))
            old_ddl = cur.fetchone()["ddl"].replace(" OR untranslatable_character", "")
            cur.execute(old_ddl)
            cur.execute(
                f"DELETE FROM {migrations} WHERE version > %s",
                (rs._RETIRED_FEATURES_SCHEMA_VERSION,),
            )
        with patch.object(rs, "_READY_KEY", ""):
            rs.init()
        prior_result = json.dumps({"ok": True, "details": chr(0)})
        with rs._connect() as conn, conn.cursor() as cur:
            cur.execute(
                f"""INSERT INTO {accounts} (email, created_at, updated_at, data)
                    VALUES ('legacy-nul-upgrade@example.test', '', '', %s::jsonb)
                    RETURNING account_snapshot_presence""",
                (json.dumps({"plan_last_success_result_json": prior_result}),),
            )
            self.assertEqual(cur.fetchone()["account_snapshot_presence"], "unknown")
            self.assertTrue(rs._migration_completed(conn, rs._SNAPSHOT_PRESENCE_ENCODING_SCHEMA_VERSION))
