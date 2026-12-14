# -*- coding: utf-8 -*-

from core import db
from core.storage.accounts.promotion_offers import offer_key
from tests.support_pg import PostgresTestCase
from tests.webui.dashboard_api_fixture import DashboardApiFixture


from tests.storage_support import ancillary_record_facts

class DashboardAccountFiltersApiTests(DashboardApiFixture, PostgresTestCase):
    def test_plan_details_are_read_on_demand_with_empty_state(self):
        ancillary_record_facts.seed_accounts([{"email": "detail@example.test", "account_promotions": [],
            "plan_check_country_results": [], "promotion_query_snapshot": {"version": 1}}])
        account = db.get_account_by_email("detail@example.test")
        response = self.client.get(f"/api/accounts/{account['id']}/plan-details", headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["item"]["account_promotions"], [])
        self.assertEqual(response.get_json()["item"]["promotion_query_snapshot"], {"version": 1})
        self.assertEqual(self.client.get("/api/accounts/999999/plan-details", headers=self.headers).status_code, 404)

    def test_accounts_filter_by_matching_plan_and_discount(self):
        from core.storage.admin_repository import account_query_count, account_query_facets

        def offer(plan, percentage, *, eligible=True, months=None):
            result = {"plan": plan, "discount_percentage": percentage, "eligible": eligible}
            if months is not None:
                result.update(duration_num_periods=months, duration_period="month")
            return result

        ancillary_record_facts.seed_accounts([
            {"email": "go-half@example.test", "email_source": "outlook", "account_promotions": [offer("plus", 100), offer("go", 50), offer("go", 50)]},
            {"email": "plus-half@example.test", "email_source": "icloud_hide", "account_promotions": [offer("plus", 50), offer("go", 100)]},
            {"email": "go-other@example.test", "account_promotions": [offer("go", 25)]},
            {"email": "plus-1m@example.test", "account_promotions": [offer("plus", 50, months=1)]},
            {"email": "plus-2m@example.test", "account_promotions": [offer("plus", 50, months=2)]},
            {"email": "plus-3m@example.test", "account_promotions": [offer("plus", 50, months=3)]},
            {"email": "go-1m@example.test", "account_promotions": [offer("go", 50, months=1)]},
            {"email": "unknown@example.test", "account_promotions": [offer("go", None), offer("go", 50, eligible=False)]},
            {"email": "legacy@example.test", "plus_promo_kind": "discount", "plus_promo_discount_percentage": 50, "plus_discount_eligible": True},
        ])
        for value, expected in (
            ("go_50", {"go-half", "go-1m"}), ("plus_50", {"plus-half", "legacy", "plus-1m", "plus-2m", "plus-3m"}),
            ("plus_50_1m", {"plus-1m"}), ("plus_50_2m", {"plus-2m"}), ("plus_50_3m", {"plus-3m"}),
            ("go_other", {"go-other"}), ("go_100,plus_100", {"go-half", "plus-half"}),
        ):
            with self.subTest(value=value):
                response = self.client.get(f"/api/accounts?paged=1&promotion={value}", headers=self.headers)
                payload = response.get_json()
                self.assertEqual(response.status_code, 200)
                self.assertEqual({row["email"].split("@")[0] for row in payload["items"]}, expected)
                self.assertEqual(account_query_count({"filters": {"promotion": value}}), len(expected))
        expected_sources = {"icloud_hide": 1, "outlook": 1}
        self.assertEqual({item["value"]: item["count"] for item in payload["facets"]["source"]}, expected_sources)
        legacy = self.client.get("/api/accounts?paged=1&trial=go_100,plus_100", headers=self.headers).get_json()
        self.assertEqual(legacy["facets"], payload["facets"])
        batch_facets = account_query_facets({"filters": {"promotion": ["go_100", "plus_100"]}})
        self.assertEqual({item["value"]: item["count"] for item in batch_facets["source"]}, expected_sources)

    def test_accounts_column_filters_are_combined(self):
        ancillary_record_facts.seed_accounts([
            {"email": "target@example.com", "email_source": "outlook", "access_token": "token", "totp_secret": "JBSWY3DPEHPK3PXP", "codex_status": "success", "plan_type": "free", "current_plan_type": "free", "plan_check_status": "success", "plus_promo_kind": "free_trial", "plus_trial_eligible": True, "quota_status": "success", "quota_type": "月限额", "quota_windows": [{"kind": "monthly", "label": "月限额", "used_percent": 25, "remaining_percent": 75}], "extra_json": '{"account_password":"Account123!abcd"}'},
            {"email": "other@example.com", "email_source": "icloud_hide", "access_token": "", "totp_enabled": False, "codex_status": "failed", "plan_type": "plus", "current_plan_type": "plus"},
        ])
        response = self.client.get(
            "/api/accounts?paged=1&page=1&page_size=20&email=target&source=outlook&token=has&password=has&promotion=free_trial&totp=enabled&codex=success",
            headers=self.headers,
        )
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["email"], "target@example.com")
        # 每列 facets 只忽略自身条件，邮箱与其他列仍限制候选范围。
        self.assertEqual(payload["facets"]["source"], [{"value": "outlook", "count": 1}])
        alternatives = self.client.get("/api/accounts?paged=1&source=outlook", headers=self.headers).get_json()
        self.assertEqual(alternatives["total"], 1)
        self.assertEqual({item["value"]: item["count"] for item in alternatives["facets"]["source"]},
                         {"outlook": 1, "icloud_hide": 1})
        for key, value in (("codex", "success"), ("password", "has")):
            self.assertEqual(payload["facets"][key], [{"value": value, "count": 1}])
        free_offer = offer_key("plus", "free_trial", None, None, None)
        self.assertEqual(
            {item["value"]: item["count"] for item in payload["facets"]["promotion"]},
            {"free_trial": 1, free_offer: 1},
        )
        unfiltered = self.client.get("/api/accounts?paged=1", headers=self.headers).get_json()
        self.assertEqual(unfiltered["total"], 2)
        self.assertEqual({item["value"] for item in unfiltered["facets"]["codex"]}, {"success", "failed"})
        self.assertEqual({item["value"] for item in unfiltered["facets"]["password"]}, {"has", "none"})
        self.assertEqual(
            {item["value"]: item["count"] for item in unfiltered["facets"]["promotion"]},
            {"free_trial": 1, "not_applicable": 1, free_offer: 1},
        )
        self.assertTrue(payload["items"][0]["has_account_password"])
        self.assertTrue(payload["items"][0]["totp_enabled"])
        self.assertEqual(payload["items"][0]["quota_type"], "月限额")
        self.assertEqual(payload["items"][0]["quota_windows"][0]["remaining_percent"], 75)
        status_response = self.client.get(
            "/api/accounts/plan-check-status?page=1&page_size=20",
            headers=self.headers,
        )
        status_payload = status_response.get_json()
        status_item = next(item for item in status_payload["items"] if item["email"] == "target@example.com")
        self.assertEqual(status_item["quota_type"], "月限额")

    def test_accounts_promotion_filter_distinguishes_trial_discount_and_history(self):
        ancillary_record_facts.seed_accounts([
            {"email": "eligible@example.com", "plan_type": "free", "current_plan_type": "free", "plan_check_status": "success", "plus_promo_kind": "free_trial", "plus_trial_eligible": True},
            {"email": "half-price@example.com", "plan_type": "free", "current_plan_type": "free", "plan_check_status": "success", "plus_promo_kind": "discount", "plus_promo_discount_percentage": 50, "plus_trial_eligible": False},
            {"email": "discount@example.com", "plan_type": "free", "current_plan_type": "free", "plan_check_status": "success", "plus_promo_kind": "discount", "plus_promo_discount_percentage": 20, "plus_trial_eligible": False},
            {"email": "history@example.com", "plan_type": "free", "current_plan_type": "free", "plan_check_status": "success", "plus_trial_eligible": True},
            {"email": "used@example.com", "plan_type": "free", "current_plan_type": "free", "plan_check_status": "success", "plus_trial_eligible": False},
            {"email": "plus@example.com", "plan_type": "plus", "current_plan_type": "plus"},
        ])
        response = self.client.get(
            "/api/accounts?paged=1&page=1&page_size=20&promotion=half_price",
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["email"], "half-price@example.com")
        self.assertEqual(payload["items"][0]["plus_promo_kind"], "discount")
        self.assertFalse(payload["items"][0]["plus_trial_eligible"])
        self.assertEqual(
            {item["value"] for item in payload["facets"]["promotion"]},
            {
                "free_trial", "half_price", "other_discount", "unknown", "none", "not_applicable",
                offer_key("plus", "free_trial", None, None, None),
                offer_key("plus", "discount", 50, None, None),
                offer_key("plus", "discount", 20, None, None),
            },
        )

        other_discount = self.client.get(
            "/api/accounts?paged=1&page=1&page_size=20&promotion=other_discount",
            headers=self.headers,
        ).get_json()
        self.assertEqual(other_discount["total"], 1)
        self.assertEqual(other_discount["items"][0]["email"], "discount@example.com")

        all_discounts = self.client.get(
            "/api/accounts?paged=1&page=1&page_size=20&promotion=discount",
            headers=self.headers,
        ).get_json()
        self.assertEqual(all_discounts["total"], 2)

        status = self.client.get(
            "/api/accounts/plan-check-status?page=1&page_size=20&promotion=half_price",
            headers=self.headers,
        ).get_json()
        self.assertEqual(status["total"], 1)
        self.assertEqual(status["items"][0]["email"], "half-price@example.com")

    def test_accounts_token_filter_distinguishes_valid_expired_and_missing(self):
        ancillary_record_facts.seed_accounts([
            {
                "email": "valid@example.com",
                "access_token": "valid-token",
                "token_expires_at": "2099-01-01T00:00:00Z",
                "token_expired": False,
            },
            {
                "email": "expired-by-time@example.com",
                "access_token": "expired-token",
                "token_expires_at": "2000-01-01T00:00:00Z",
                "token_expired": False,
            },
            {
                "email": "expired-by-flag@example.com",
                "access_token": "rejected-token",
                "token_expires_at": "2099-01-01T00:00:00Z",
                "token_expired": True,
            },
            {
                "email": "invalid-401@example.com",
                "access_token": "rejected-401-token",
                "token_expires_at": "2099-01-01T00:00:00Z",
                "live_check_status": "failed",
                "live_check_http_status": 401,
            },
            {
                "email": "invalid-403@example.com",
                "access_token": "rejected-403-token",
                "token_expires_at": "2000-01-01T00:00:00Z",
                "token_expired": True,
                "live_check_status": "failed",
                "live_check_http_status": 403,
            },
            {
                "email": "invalid-other@example.com",
                "access_token": "rejected-other-token",
                "token_expires_at": "2099-01-01T00:00:00Z",
                "live_check_status": "failed",
                "live_check_http_status": 429,
            },
            {"email": "missing@example.com", "access_token": ""},
        ])

        expected = {
            "has": {"valid@example.com"},
            "expired": {"expired-by-time@example.com", "expired-by-flag@example.com"},
            "invalid_401": {"invalid-401@example.com"},
            "invalid_403": {"invalid-403@example.com"},
            "invalid_other": {"invalid-other@example.com"},
            "none": {"missing@example.com"},
        }
        for token_filter, emails in expected.items():
            with self.subTest(token_filter=token_filter):
                response = self.client.get(
                    f"/api/accounts?paged=1&page=1&page_size=20&token={token_filter}",
                    headers=self.headers,
                )
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                self.assertEqual(payload["total"], len(emails))
                self.assertEqual({item["email"] for item in payload["items"]}, emails)
                self.assertEqual(
                    {item["value"]: item["count"] for item in payload["facets"]["token"]},
                    {
                        "has": 1,
                        "expired": 2,
                        "invalid_401": 1,
                        "invalid_403": 1,
                        "invalid_other": 1,
                        "none": 1,
                    },
                )
