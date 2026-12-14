"""RegistrationDailyAnalyticsTests 的分组测试；原测试类保留收集身份和生命周期。"""

import json
from datetime import datetime
from core.storage.accounts import promotion_offers
from core.storage.registration import analytics


class RegistrationDailyAnalyticsTestsCases2:
    def test_snapshot_only_positive_offers_are_counted_and_deduplicated(self):
        from tests.storage.test_registration_daily_analytics import _offer

        team = _offer("team", "free_trial", percentage="100.0", periods="1", period="months")
        go = _offer("go", percentage="25", periods="1.5", period="个月")
        self._account(
            "snapshot-top@example.test",
            plan_last_success_result_json=json.dumps(
                {
                    "ok": True,
                    "account_promotions": [
                        {**team, "country": "US"},
                        {**team, "country": "JP", "duration_period": "month"},
                    ],
                }
            ),
        )
        self._account(
            "snapshot-countries@example.test",
            plan_last_success_result_json={
                "ok": True,
                "plan_check_partial": True,
                "plan_check_country_results": [
                    {"country": "IN", "status": "success", "result": {"ok": True, "account_promotions": [go]}},
                    {"country": "JP", "status": "success", "result": {"ok": True, "account_promotions": [go]}},
                    {"country": "US", "status": "failed", "result": {"ok": True, "account_promotions": [team]}},
                    {
                        "country": "VN",
                        "status": "success",
                        "result": {
                            "ok": True,
                            "account_promotions": [{**team, "stale": True}, {**team, "expired": True}],
                        },
                    },
                ],
            },
        )
        result = analytics.registration_daily_analytics(date_from="2026-11-26", date_to="2026-11-26")
        team_key = promotion_offers.offer_key("team", "free_trial", 100, 1, "month")
        go_key = promotion_offers.offer_key("go", "discount", 25, 1.5, "month")
        expected = {
            team_key: {"key": team_key, "plan": "team", "label": "Team 免费 1个月", "count": 1, "stale_count": 0},
            go_key: {"key": go_key, "plan": "go", "label": "Go 减 25% 1.5个月", "count": 1, "stale_count": 0},
        }
        for row in (result["rows"][0], result["summary"]):
            self.assertEqual(row["promotion_presence"], {"eligible": 2, "none": 0, "unknown": 0})
            self.assertEqual({offer["key"]: offer for offer in row["offers"]}, expected)

    def test_recent_data_days_include_sparse_archived_none_and_unknown_dates_but_not_future(self):
        from tests.storage.test_registration_daily_analytics import _none_snapshot, _offer

        self._account("old@example.test", created_at="2022-12-31T23:59:59+08:00", account_promotions=[_offer()])
        self._account(
            "none@example.test",
            created_at="2024-02-29T01:00:00+08:00",
            archived=True,
            plan_last_success_result_json=_none_snapshot(),
        )
        self._account("unknown@example.test", created_at="2026-11-25T15:59:59Z")
        self._account("today@example.test", created_at="2026-11-25T16:00:00Z", account_promotions=[_offer()])
        self._account("future@example.test", created_at="2026-11-26T16:00:00Z")
        self._account("invalid@example.test", created_at="not-a-date")

        result = analytics.registration_daily_analytics(
            recent_data_days=3,
            now=datetime.fromisoformat("2026-11-25T16:00:00+00:00"),
        )

        self.assertEqual([row["date"] for row in result["rows"]], ["2024-02-29", "2026-11-25", "2026-11-26"])
        self.assertEqual((result["date_from"], result["date_to"]), ("2024-02-29", "2026-11-26"))
        self.assertEqual(result["recent_data_days"], 3)
        self.assertEqual(result["data_day_count"], 3)
        self.assertEqual(result["summary"]["accounts_total"], 3)
        self.assertEqual(result["summary"]["promotion_presence"], {"eligible": 1, "none": 1, "unknown": 1})
        self.assertEqual([offer["count"] for offer in result["summary"]["offers"]], [1])

    def test_recent_data_days_recompute_the_dates_and_return_actual_count_when_short(self):
        self._account("one@example.test", created_at="2023-01-01T08:00:00+08:00")
        first = analytics.registration_daily_analytics(recent_data_days=7, now=datetime(2026, 11, 26))
        self.assertEqual(first["data_day_count"], 1)
        self.assertEqual((first["date_from"], first["date_to"]), ("2023-01-01", "2023-01-01"))

        self._account("two@example.test", created_at="2026-11-26T08:00:00+08:00")
        second = analytics.registration_daily_analytics(recent_data_days=7, now=datetime(2026, 11, 26))
        self.assertEqual([row["date"] for row in second["rows"]], ["2023-01-01", "2026-11-26"])
        self.assertEqual(second["data_day_count"], 2)
        self.assertEqual(second["summary"]["accounts_total"], 2)

    def test_empty_recent_data_days_have_no_invented_date_range(self):
        result = analytics.registration_daily_analytics(recent_data_days=30, now=datetime(2026, 11, 26))
        self.assertEqual(result["rows"], [])
        self.assertEqual(result["data_day_count"], 0)
        self.assertIsNone(result["date_from"])
        self.assertIsNone(result["date_to"])
        self.assertEqual(result["summary"]["accounts_total"], 0)
        self.assertIsNone(result["summary"]["query"])
