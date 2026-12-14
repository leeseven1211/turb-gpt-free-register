# -*- coding: utf-8 -*-
from core.storage import registration
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import record_fixtures
from tests.storage_support import account_record_access


class AccountSearchApiTests(PostgresTestCase):
    def setUp(self):
        account_record_access.reset_record_schema_cache()
        account_record_access.initialize_record_schema()
        registration.init()
        self.client = create_app(auth_code="test-auth").test_client()
        self.headers = {"X-Auth-Code": "test-auth"}

    def test_list_returns_removable_conditions_and_status_uses_the_same_query(self):
        account_id = record_fixtures.create_account({
            "email": "search-api@example.test", "registration_proxy_region": "JP", "note": "a/b 待整理",
        })
        record_fixtures.create_registration_job({
            "job_uuid": "search-api-protocol", "account_id": account_id,
            "data": {"config_snapshot": {"registration_driver": "protocol"}},
        })
        query = '协议/jp 备注:"a/b 待整理"'
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            response = self.client.get(endpoint, query_string={"paged": "1", "q": query}, headers=self.headers)
            self.assertEqual(response.status_code, 200)
            payload = response.get_json()
            self.assertEqual(payload["total"], 1)
            self.assertEqual(payload["items"][0]["id"], account_id)
            if endpoint == "/api/accounts":
                self.assertEqual(payload["search_terms"][1]["display_value"], "日本 JP")
                self.assertEqual(payload["search_terms"][1]["query_without"], '协议 备注:"a/b 待整理"')

    def test_open_source_and_optimized_protocol_search_are_distinct(self):
        account_ids = {}
        for driver, email in (
            ("protocol", "optimized-search@example.test"),
            ("protocol_oss", "open-source-search@example.test"),
        ):
            account_id = record_fixtures.create_account({"email": email})
            account_ids[driver] = account_id
            record_fixtures.create_registration_job({
                "job_uuid": f"search-api-{driver}",
                "email": email,
                "account_id": account_id,
                "job_type": "registration",
                "data": {"config_snapshot": {"registration_driver": driver}},
            })

        for query, driver in (
            ("优化协议", "protocol"),
            ("协议", "protocol"),
            ("开源协议", "protocol_oss"),
            ("方式:protocol_oss", "protocol_oss"),
        ):
            with self.subTest(query=query):
                response = self.client.get(
                    "/api/accounts",
                    query_string={"paged": "1", "q": query},
                    headers=self.headers,
                )
                self.assertEqual(response.status_code, 200)
                payload = response.get_json()
                self.assertEqual(payload["total"], 1)
                self.assertEqual(payload["items"][0]["id"], account_ids[driver])

    def test_both_endpoints_report_invalid_search_as_a_client_error(self):
        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            for query in ("地区:JJ", "错误字段:内容", '备注:"未闭合'):
                with self.subTest(endpoint=endpoint, query=query):
                    response = self.client.get(endpoint, query_string={"paged": "1", "q": query}, headers=self.headers)
                    self.assertEqual(response.status_code, 400)
                    payload = response.get_json()
                    self.assertEqual(payload["code"], "account_search_invalid")
                    self.assertTrue(payload["error"])

    def test_roxy_source_search_is_exact_and_browser_category_includes_both_sources(self):
        account_ids = {}
        for driver in ("roxy", "roxy_oss"):
            email = f"{driver}-search@example.test"
            account_id = record_fixtures.create_account({"email": email})
            account_ids[driver] = account_id
            record_fixtures.create_registration_job({
                "job_uuid": f"search-api-{driver}",
                "email": email,
                "account_id": account_id,
                "job_type": "registration",
                "data": {"config_snapshot": {"registration_driver": driver}},
            })

        for endpoint in ("/api/accounts", "/api/accounts/plan-check-status"):
            for query, driver in (("roxy", "roxy"), ("方式:roxy", "roxy"), ("本地Roxy", "roxy"),
                                  ("开源Roxy", "roxy_oss"), ("方式:roxy_oss", "roxy_oss")):
                with self.subTest(endpoint=endpoint, query=query):
                    response = self.client.get(
                        endpoint, query_string={"paged": "1", "q": query}, headers=self.headers,
                    )
                    self.assertEqual(response.status_code, 200)
                    payload = response.get_json()
                    self.assertEqual(payload["total"], 1)
                    self.assertEqual(payload["items"][0]["id"], account_ids[driver])
            for query in ("browser", "浏览器"):
                with self.subTest(endpoint=endpoint, query=query):
                    response = self.client.get(
                        endpoint, query_string={"paged": "1", "q": query}, headers=self.headers,
                    )
                    self.assertEqual(response.status_code, 200)
                    payload = response.get_json()
                    self.assertEqual(payload["total"], 2)
                    self.assertEqual({row["id"] for row in payload["items"]}, set(account_ids.values()))

    def test_legacy_unpaged_list_still_returns_an_array(self):
        response = self.client.get("/api/accounts", query_string={"q": "协议/jp"}, headers=self.headers)
        self.assertEqual(response.status_code, 200)
        self.assertIsInstance(response.get_json(), list)

    def test_registration_task_date_search_uses_task_created_at_cohort(self):
        account_id = record_fixtures.create_account({"email": "registration-date@example.test"})
        record_fixtures.create_registration_job({
            "job_uuid": "registration-date-search",
            "email": "registration-date@example.test",
            "account_id": account_id,
            "job_type": "registration",
            "created_at": "2026-11-25T16:30:00+00:00",
        })
        response = self.client.get(
            "/api/accounts",
            query_string={"paged": "1", "q": "注册任务日期:2026-11-26..2026-11-26"},
            headers=self.headers,
        )
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"][0]["id"], account_id)
        self.assertEqual(payload["search_terms"][0]["label"], "注册任务日期")
