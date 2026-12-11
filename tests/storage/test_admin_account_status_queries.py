"""账号搜索、状态与优惠读模型。"""

import json

from core.storage import admin_repository as repo
from core.storage import records as rs
from tests.storage.admin_repository_support import AdminRepositoryFixture, _QueryCounter


class AdminAccountStatusQueryTests(AdminRepositoryFixture):
    def test_combined_account_search_uses_historical_method_and_country(self):
        account_ids = {}
        for name, driver, region in (
            ("protocol-jp", "protocol", "JP"),
            ("protocol-us", "protocol", "US"),
            ("browser-jp", "roxy", "JP"),
            ("missing-country", "protocol", None),
            ("missing-method", None, "JP"),
        ):
            account_id = rs.insert_row(rs.ACCOUNTS, {
                "email": f"{name}@search.test", "email_source": "outlook",
                "registration_proxy_region": region, "note": "协议 jp 待整理",
            })
            account_ids[name] = account_id
            if driver:
                rs.insert_row(rs.JOBS, {
                    "job_uuid": f"search-{name}", "account_id": account_id,
                    "job_type": "registration", "data": {"config_snapshot": {"registration_driver": driver}},
                })
        for query, expected in (
            ("协议 jp", "protocol-jp"), ("协议/jp注册", "protocol-jp"),
            ("方式:协议 地区:日本", "protocol-jp"), ("浏览器 JP", "browser-jp"),
            ("协议 jp 备注:待整理 邮箱:search.test 来源:outlook", "protocol-jp"),
        ):
            with self.subTest(query=query, endpoint="account_query_count"):
                self.assertEqual(repo.account_query_count({"q": query}), 1)
            for query_fn in (repo.list_accounts, repo.list_account_statuses):
                with self.subTest(query=query, endpoint=query_fn.__name__):
                    result = query_fn(repo.PageRequest(page_size=1), q=query)
                    self.assertEqual(result["total"], 1)
                    self.assertEqual(result["items"][0]["id"], account_ids[expected])

    def test_account_method_search_uses_latest_registration_attempt(self):
        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "latest-attempt@example.test",
            "registration_driver": "protocol",
        })
        for index, (job_type, driver) in enumerate((
            ("registration", "protocol"),
            ("REGISTRATION_RESUME", "API"),
            ("codex", "roxy"),
        )):
            rs.insert_row(rs.JOBS, {
                "job_uuid": f"latest-attempt-{index}", "account_id": account_id,
                "job_type": job_type, "data": {"config_snapshot": {"registration_driver": driver}},
            })
        self.assertEqual(repo.account_query_count({"q": "方式:协议"}), 1)
        rs.insert_row(rs.JOBS, {
            "job_uuid": "latest-attempt-without-driver", "account_id": account_id,
            "data": {"config_snapshot": {}},
        })
        self.assertEqual(repo.account_query_count({"q": "方式:协议"}), 0)

    def test_account_search_reuses_full_scope_for_total_and_facets_on_empty_page(self):
        for index in range(2):
            rs.insert_row(rs.ACCOUNTS, {
                "email": f"shared-search-{index}@example.test",
                "email_source": "outlook", "updated_at": f"2026-11-1{index}",
            })
        with _QueryCounter() as counter:
            result = repo.list_accounts(repo.PageRequest(page=3, page_size=1), q="邮箱:shared-search")

        self.assertEqual(result["items"], [])
        self.assertEqual(result["total"], 2)
        self.assertTrue(result["revision"].startswith("2:2026-11-11:"))
        self.assertEqual(result["facets"]["source"], [{"value": "outlook", "count": 2}])
        account_queries = [sql for sql in counter.queries if '"registered_accounts" a' in sql]
        self.assertEqual(len(account_queries), 1)

    def test_combined_account_search_keeps_pagination_archive_and_column_filters(self):
        expected = []
        for index in range(4):
            account_id = rs.insert_row(rs.ACCOUNTS, {
                "email": f"page-{index}@search.test", "email_source": "outlook" if index < 3 else "icloud_hide",
                "registration_proxy_region": "JP", "archived": index == 2,
            })
            rs.insert_row(rs.JOBS, {
                "job_uuid": f"search-page-{index}", "account_id": account_id,
                "data": {"config_snapshot": {"registration_driver": "protocol"}},
            })
            if index < 2:
                expected.append(account_id)
        for query_fn in (repo.list_accounts, repo.list_account_statuses):
            pages = [query_fn(repo.PageRequest(page=page, page_size=1, filters={"source": "outlook"}), q="协议/jp") for page in (1, 2)]
            self.assertEqual([result["total"] for result in pages], [2, 2])
            self.assertEqual({result["items"][0]["id"] for result in pages}, set(expected))

    def test_scoped_account_search_preserves_literal_text_and_field_boundaries(self):
        target = rs.insert_row(rs.ACCOUNTS, {
            "email": "literal@search.test", "user_name": "Alice Smith", "note": "jp a/b 100% ready_one",
        })
        rs.insert_row(rs.ACCOUNTS, {
            "email": "jp@search.test", "user_name": "Alice Jones", "note": "a b 1000 readyXone",
            "access_token": "credential-only-marker",
        })
        for query in ('备注:jp', '姓名:"Alice Smith"', '备注:"a/b"', '备注:100%', '备注:ready_one', f'ID:{target}', '"jp" 姓名:Smith'):
            with self.subTest(query=query):
                result = repo.list_accounts(repo.PageRequest(), q=query)
                self.assertEqual([row["id"] for row in result["items"]], [target])
        for query in ('备注:credential-only-marker', '邮箱:jp 姓名:Smith'):
            self.assertEqual(repo.list_accounts(repo.PageRequest(), q=query)["total"], 0)

    def test_registration_query_uses_latest_registration_attempt_driver(self):
        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "driver-history@example.test",
        })
        rs.insert_row(rs.JOBS, {
            "job_uuid": "driver-history-protocol",
            "email": "driver-history@example.test",
            "account_id": account_id,
            "job_type": "registration",
            "data": {"config_snapshot": {"registration_driver": "protocol"}},
        })
        rs.insert_row(rs.JOBS, {
            "job_uuid": "driver-history-roxy",
            "email": "driver-history@example.test",
            "account_id": account_id,
            "job_type": "registration_resume",
            "data": {"config_snapshot": {"registration_driver": "roxy"}},
        })

        protocol = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q="protocol")
        roxy = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q="roxy")
        self.assertNotIn(account_id, {item["id"] for item in protocol["items"]})
        self.assertIn(account_id, {item["id"] for item in roxy["items"]})

    def test_account_list_does_not_return_full_chatgpt_session(self):
        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "session-hidden@example.test",
            "chatgpt_session": json.dumps({"accessToken": "session-token"}),
        })

        result = repo.list_accounts(repo.PageRequest(page=1, page_size=100, filters={}))
        item = next(row for row in result["items"] if row["id"] == account_id)
        self.assertNotIn("chatgpt_session", item)

    def test_compact_status_bounds_payload_and_clears_removed_state(self):
        promotion = {"plan": "plus", "kind": "discount", "discount_percentage": 50,
                     "campaign_id": "campaign", "stale": True, "summary": "详情" * 1500,
                     "checkout_status": "success", "payment_method_types": ["card"]}
        promotions = [{**promotion, "plan": plan} for plan in ("go", "plus", "team")]
        countries = [{"country": country, "status": "success", "result": {
            "account_promotions": promotions, "promotion_query_snapshot": {"raw": "x" * 20000}}}
            for country in ("US", "IN", "JP", "GB", "CA", "AU", "DE", "FR", "BR", "MX")]
        for index in range(10):
            rs.insert_row(rs.ACCOUNTS, {"email": f"compact{index}@example.test",
                "plan_check_status": "success", "account_promotions": promotions,
                "plan_check_countries": ["US", "IN", "JP"], "plan_check_country_results": countries})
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
        self.assertEqual([row["plan"] for row in item["plan_summary"]["countries"][1]["promotions"]], ["go", "plus", "team"])
        self.assertEqual(item["plan_summary"]["countries"][1]["country"], "IN")
        self.assertEqual(item["plan_summary"]["countries"][1]["promotions"][0]["discount_percentage"], 50)
        self.assertTrue(item["plan_details_revision"])
        self.assertIs(item["plan_summary"]["promotions"][0]["stale"], True)
        rs.patch_row(rs.ACCOUNTS, item["id"], {"account_promotions": [], "plan_check_countries": [],
            "plan_check_country_results": [], "plan_check_error": None})
        refreshed = repo.list_account_statuses(repo.PageRequest(1, 10, {}), compact=True)["items"][0]
        self.assertEqual(refreshed["plan_summary"], {"promotions": [], "countries": []})
        self.assertIsNone(refreshed["plan_check_error"])
        self.assertNotEqual(item["plan_details_revision"], refreshed["plan_details_revision"])

    def test_account_promotions_are_returned_by_list_and_status_projection(self):
        promotions = [{
            "plan": "go", "kind": "free_trial", "eligible": True,
            "campaign_id": "go-free-1-month", "summary": "免费1个月",
        }, {
            "plan": "plus", "kind": "discount", "eligible": True,
            "campaign_id": "plus-50-off-1-month", "summary": "50%折扣1个月",
        }]
        snapshot = {
            "version": 1,
            "source": "accounts_check",
            "eligible_promo_campaigns": {
                "go": {"campaign_id": "go-free-1-month"},
                "plus": {"campaign_id": "plus-50-off-1-month"},
            },
        }
        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "promotion-query@example.test",
            "account_promotions": promotions,
            "promotion_query_snapshot": snapshot,
        })

        for query in (repo.list_accounts, repo.list_account_statuses):
            with self.subTest(query=query.__name__):
                result = query(repo.PageRequest(page=1, page_size=100))
                item = next(row for row in result["items"] if row["id"] == account_id)
                self.assertEqual(item["account_promotions"], promotions)
                self.assertEqual(item["promotion_query_snapshot"], snapshot)

    def test_status_projection_keeps_explicitly_empty_promotions(self):
        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "promotion-empty@example.test",
            "account_promotions": [],
            "promotion_query_snapshot": {
                "version": 1, "source": "accounts_check", "eligible_promo_campaigns": {},
            },
        })

        result = repo.list_account_statuses(repo.PageRequest(page=1, page_size=100))
        item = next(row for row in result["items"] if row["id"] == account_id)

        self.assertEqual(item["account_promotions"], [])
        self.assertEqual(item["promotion_query_snapshot"]["eligible_promo_campaigns"], {})

    def test_accounts_can_filter_and_report_account_status(self):
        account_id = rs.insert_row(rs.ACCOUNTS, {
            "email": "deactivated@example.test",
            "account_status": "deactivated",
            "account_status_reason": "account_deactivated",
        })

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
