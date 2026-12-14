"""AdminAccountStatusQueryTests 的分组测试；原测试类保留收集身份和生命周期。"""

import json
from core.storage import admin_repository as repo
from tests.storage_support import admin_account_status_queries_row_facts1


class AdminAccountStatusQueryTestsCases2:
    def test_account_list_does_not_return_full_chatgpt_session(self):
        account_id = (
            admin_account_status_queries_row_facts1.account_list_does_not_return_full_chatgpt_session_insert_row_14(
                {
                    "email": "session-hidden@example.test",
                    "chatgpt_session": json.dumps({"accessToken": "session-token"}),
                }
            )
        )

        result = repo.list_accounts(repo.PageRequest(page=1, page_size=100, filters={}))
        item = next(row for row in result["items"] if row["id"] == account_id)
        self.assertNotIn("chatgpt_session", item)

    def test_compact_status_bounds_payload_and_clears_removed_state(self):
        promotion = {
            "plan": "plus",
            "kind": "discount",
            "discount_percentage": 50,
            "campaign_id": "campaign",
            "stale": True,
            "summary": "详情" * 1500,
            "checkout_status": "success",
            "payment_method_types": ["card"],
        }
        promotions = [{**promotion, "plan": plan} for plan in ("go", "plus", "team")]
        countries = [
            {
                "country": country,
                "status": "success",
                "result": {"account_promotions": promotions, "promotion_query_snapshot": {"raw": "x" * 20000}},
            }
            for country in ("US", "IN", "JP", "GB", "CA", "AU", "DE", "FR", "BR", "MX")
        ]
        for index in range(10):
            admin_account_status_queries_row_facts1.compact_status_bounds_payload_and_clears_removed_state_insert_row_16(
                {
                    "email": f"compact{index}@example.test",
                    "plan_check_status": "success",
                    "account_promotions": promotions,
                    "plan_check_countries": ["US", "IN", "JP"],
                    "plan_check_country_results": countries,
                }
            )
        result = repo.list_account_statuses(repo.PageRequest(1, 10, {}), compact=True)
        # 十账号、十国家、三套餐的轮询仅保留轻量摘要，不能夹带完整证据与支付字段。
        self.assertLess(len(json.dumps(result).encode()), 40000)
        for row in result["items"]:
            summary = row["plan_summary"]
            for values in [summary["promotions"], *(country["promotions"] for country in summary["countries"])]:
                for value in values:
                    for field in ("campaign_id", "summary", "checkout_status", "payment_method_types"):
                        self.assertNotIn(field, value)
            self.assertNotIn("promotion_query_snapshot", row)
        item = result["items"][0]
        self.assertNotIn("account_promotions", item)
        self.assertNotIn("plan_check_country_results", item)
        self.assertEqual([row["plan"] for row in item["plan_summary"]["promotions"]], ["go", "plus", "team"])
        self.assertEqual(
            [row["plan"] for row in item["plan_summary"]["countries"][1]["promotions"]], ["go", "plus", "team"]
        )
        self.assertEqual(item["plan_summary"]["countries"][1]["country"], "IN")
        self.assertEqual(item["plan_summary"]["countries"][1]["promotions"][0]["discount_percentage"], 50)
        self.assertTrue(item["plan_details_revision"])
        self.assertIs(item["plan_summary"]["promotions"][0]["stale"], True)
        admin_account_status_queries_row_facts1.compact_status_bounds_payload_and_clears_removed_state_patch_row_15(
            item["id"],
            {
                "account_promotions": [],
                "plan_check_countries": [],
                "plan_check_country_results": [],
                "plan_check_error": None,
            },
        )
        refreshed = repo.list_account_statuses(repo.PageRequest(1, 10, {}), compact=True)["items"][0]
        self.assertEqual(refreshed["plan_summary"], {"promotions": [], "countries": []})
        self.assertIsNone(refreshed["plan_check_error"])
        self.assertNotEqual(item["plan_details_revision"], refreshed["plan_details_revision"])

    def test_account_promotions_are_returned_by_list_and_status_projection(self):
        promotions = [
            {
                "plan": "go",
                "kind": "free_trial",
                "eligible": True,
                "campaign_id": "go-free-1-month",
                "summary": "免费1个月",
            },
            {
                "plan": "plus",
                "kind": "discount",
                "eligible": True,
                "campaign_id": "plus-50-off-1-month",
                "summary": "50%折扣1个月",
            },
        ]
        snapshot = {
            "version": 1,
            "source": "accounts_check",
            "eligible_promo_campaigns": {
                "go": {"campaign_id": "go-free-1-month"},
                "plus": {"campaign_id": "plus-50-off-1-month"},
            },
        }
        account_id = admin_account_status_queries_row_facts1.account_promotions_are_returned_by_list_and_status_projection_insert_row_17(
            {
                "email": "promotion-query@example.test",
                "account_promotions": promotions,
                "promotion_query_snapshot": snapshot,
            }
        )

        for query in (repo.list_accounts, repo.list_account_statuses):
            with self.subTest(query=query.__name__):
                result = query(repo.PageRequest(page=1, page_size=100))
                item = next(row for row in result["items"] if row["id"] == account_id)
                self.assertEqual(item["account_promotions"], promotions)
                self.assertEqual(item["promotion_query_snapshot"], snapshot)

    def test_status_projection_keeps_explicitly_empty_promotions(self):
        account_id = (
            admin_account_status_queries_row_facts1.status_projection_keeps_explicitly_empty_promotions_insert_row_18(
                {
                    "email": "promotion-empty@example.test",
                    "account_promotions": [],
                    "promotion_query_snapshot": {
                        "version": 1,
                        "source": "accounts_check",
                        "eligible_promo_campaigns": {},
                    },
                }
            )
        )

        result = repo.list_account_statuses(repo.PageRequest(page=1, page_size=100))
        item = next(row for row in result["items"] if row["id"] == account_id)

        self.assertEqual(item["account_promotions"], [])
        self.assertEqual(item["promotion_query_snapshot"]["eligible_promo_campaigns"], {})

    def test_accounts_can_filter_and_report_account_status(self):
        account_id = (
            admin_account_status_queries_row_facts1.accounts_can_filter_and_report_account_status_insert_row_19(
                {
                    "email": "deactivated@example.test",
                    "account_status": "deactivated",
                    "account_status_reason": "account_deactivated",
                }
            )
        )

        result = repo.list_accounts(
            repo.PageRequest(page=1, page_size=20, filters={"account_status": "deactivated"}),
            archived="0",
        )

        self.assertEqual(result["total"], 1)
        self.assertEqual(result["items"][0]["id"], account_id)
        self.assertEqual(result["items"][0]["account_status"], "deactivated")
        self.assertEqual(
            {item["value"] for item in result["facets"]["account_status"]},
            {"active", "deactivated"},
        )
        status_snapshot = repo.list_account_statuses(repo.PageRequest(page=1, page_size=50))
        status_item = next(item for item in status_snapshot["items"] if item["id"] == account_id)
        self.assertEqual(status_item["account_status"], "deactivated")
