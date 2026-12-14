"""RegistrationDailyAnalyticsTests 的分组测试；原测试类保留收集身份和生命周期。"""

import json
from unittest.mock import patch
from core.storage import admin_repository
from core.storage.accounts import promotion_offers, query
from core.storage.registration import analytics


class RegistrationDailyAnalyticsTestsCases1:
    def test_accounts_belong_only_to_first_created_date_without_requiring_tasks(self):
        old = self._account("old@example.test", created_at="2026-11-25T15:59:59+00:00")
        current = self._account("current@example.test", created_at="2026-11-25T16:00:00Z")
        self._account("archived@example.test", created_at="2026-11-26T15:59:59+00:00", archived=True)
        self._account("next@example.test", created_at="2026-11-26T16:00:00+00:00")
        self._job("old@example.test", "2026-11-26T01:00:00+00:00", old)
        self._job("current@example.test", "2026-11-27T01:00:00+00:00", current)
        self._job("current@example.test", "2026-11-28T01:00:00+00:00", current)

        with patch.object(query, "_registration_cohort_source_sql", side_effect=AssertionError("must not read jobs")):
            result = analytics.registration_daily_analytics(date_from="2026-11-26", date_to="2026-11-28")

        self.assertEqual(result["cohort_basis"], "account_created_at")
        self.assertEqual(result["cohort_basis_label"], "按账号首次入库日期统计")
        self.assertEqual([row["accounts_total"] for row in result["rows"]], [2, 1])
        self.assertEqual([row["date"] for row in result["rows"]], ["2026-11-26", "2026-11-27"])
        self.assertEqual(result["summary"]["accounts_total"], 3)
        self.assertEqual(result["summary"]["total"], 3)
        self.assertEqual(result["summary"]["counts"], {})
        self.assertEqual(result["data_day_count"], 2)

    def test_invalid_created_dates_are_ignored_and_naive_dates_use_beijing(self):
        for index, created_at in enumerate(
            (
                "2026-11-26",
                "2026-11-26T01:00:00+0800",
                "2026-11-26T02:00:00z",
                "2026-11-26 03:00:00",
                "2026-11-26T23:59:59.5+08:00",
            )
        ):
            self._account(f"valid-{index}@example.test", created_at=created_at)
        for index, created_at in enumerate(("", "2026-99-99T99:99:99", "2026-02-30", "not-a-date")):
            self._account(f"invalid-{index}@example.test", created_at=created_at)
        result = analytics.registration_daily_analytics(date_from="2026-11-26", date_to="2026-11-26")
        self.assertEqual(result["summary"]["accounts_total"], 5)

    def test_presence_is_mutually_exclusive_and_none_requires_complete_success_snapshot(self):
        from tests.storage.test_registration_daily_analytics import _none_snapshot, _offer

        self._account("fresh@example.test", account_promotions=[_offer()])
        self._account("none@example.test", plan_last_success_result_json=json.dumps(_none_snapshot()))
        self._account("none-object@example.test", plan_last_success_result_json=_none_snapshot())
        self._account(
            "plus-none@example.test",
            plus_promo_kind="none",
            plan_check_ok=True,
            plan_check_status="success",
            plan_last_success_result_json=json.dumps(
                {
                    "ok": True,
                    "account_promotions": [{"plan": "plus", "kind": "none", "eligible": False}],
                }
            ),
        )
        self._account("unqueried@example.test")
        self._account("stale@example.test", account_promotions=[_offer(stale=True)])
        self._account("broken@example.test", plan_last_success_result_json="not-json")
        result = analytics.registration_daily_analytics(date_from="2026-11-26", date_to="2026-11-27")
        for row in (result["rows"][0], result["summary"]):
            self.assertEqual(row["promotion_presence"], {"eligible": 1, "none": 2, "unknown": 4})
            self.assertEqual(row["promoted_accounts_total"], 1)
            self.assertEqual(sum(row["promotion_presence"].values()), row["accounts_total"])

    def test_fresh_offer_counts_all_plans_and_deduplicates_countries_but_excludes_stale_only(self):
        from tests.storage.test_registration_daily_analytics import _offer

        plus = _offer()
        team = _offer("team", "free_trial", percentage=100, periods=1)
        go = _offer("go", percentage=25, periods=1.5)
        self._account(
            "a@example.test",
            account_promotions=[
                {**plus, "country": "US", "stale": True},
                {**plus, "country": "JP", "duration_period": "months"},
                {**team, "country": "IN"},
                {**team, "country": "VN"},
                {**go, "eligible": False},
            ],
        )
        self._account(
            "b@example.test",
            created_at="2026-11-27T01:00:00",
            archived=True,
            account_promotions=[
                {**plus, "country": "US", "stale": True},
                {**plus, "country": "JP", "stale": True},
                {**go, "country": "IN"},
            ],
        )
        self._account(
            "c@example.test",
            account_promotions=[
                {**plus, "eligible": False},
                {**team, "kind": "none"},
                {**go, "kind": "unknown"},
            ],
        )
        result = analytics.registration_daily_analytics(date_from="2026-11-26", date_to="2026-11-28")
        keys = {
            "plus": promotion_offers.offer_key("plus", "discount", 50, 2, "month"),
            "team": promotion_offers.offer_key("team", "free_trial", 100, 1, "month"),
            "go": promotion_offers.offer_key("go", "discount", 25, 1.5, "month"),
        }
        expected = {
            keys["plus"]: {
                "key": keys["plus"],
                "plan": "plus",
                "label": "Plus 半价 2个月",
                "count": 1,
                "stale_count": 0,
            },
            keys["team"]: {
                "key": keys["team"],
                "plan": "team",
                "label": "Team 免费 1个月",
                "count": 1,
                "stale_count": 0,
            },
            keys["go"]: {"key": keys["go"], "plan": "go", "label": "Go 减 25% 1.5个月", "count": 1, "stale_count": 0},
        }
        self.assertEqual({offer["key"]: offer for offer in result["summary"]["offers"]}, expected)
        self.assertEqual({offer["key"] for offer in result["rows"][0]["offers"]}, {keys["plus"], keys["team"]})
        self.assertEqual({offer["key"] for offer in result["rows"][1]["offers"]}, {keys["go"]})
        self.assertEqual(len(result["rows"]), 2)
        self.assertEqual(result["summary"]["promotion_presence"], {"eligible": 2, "none": 0, "unknown": 1})
        for field in ("accounts_total", "promoted_accounts_total", "unpromoted_count"):
            self.assertEqual(result["summary"][field], sum(row[field] for row in result["rows"]))
        for category in ("eligible", "none", "unknown"):
            self.assertEqual(
                result["summary"]["promotion_presence"][category],
                sum(row["promotion_presence"][category] for row in result["rows"]),
            )

    def test_plus_none_batch_query_uses_account_created_dates_and_matches_counts(self):
        for email, fields in (
            ("match@example.test", {}),
            ("utc-match@example.test", {"created_at": "2026-11-25T16:00:00Z"}),
            ("outside@example.test", {"created_at": "2026-11-26T16:00:00Z"}),
            ("archived@example.test", {"archived": True}),
            ("queued@example.test", {"plan_check_status": "Queued"}),
            ("promoted@example.test", {"plus_promo_kind": "free_trial", "plus_trial_eligible": True}),
        ):
            self._account(
                email,
                **{
                    "current_plan_type": "free",
                    "plus_promo_kind": "none",
                    "plan_check_status": "success",
                    "plan_check_ok": True,
                    **fields,
                },
            )
        result = analytics.registration_daily_analytics(date_from="2026-11-26", date_to="2026-11-26")
        summary = result["summary"]
        query = summary["query"]
        self.assertEqual(query["q"], "")
        self.assertEqual((query["date_from"], query["date_to"]), ("2026-11-26", "2026-11-26"))
        self.assertEqual(query["filters"]["promotion"], ["none"])
        self.assertEqual(summary["unpromoted_count"], 2)
        self.assertEqual(admin_repository.account_query_count(query), summary["unpromoted_count"])
        self.assertEqual(result["rows"][0]["unpromoted_count"], summary["unpromoted_count"])
