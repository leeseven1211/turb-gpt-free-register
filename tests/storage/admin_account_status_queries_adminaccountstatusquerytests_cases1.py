"""AdminAccountStatusQueryTests 的分组测试；原测试类保留收集身份和生命周期。"""

from core.storage import admin_repository as repo
from tests.storage.admin_repository_support import _QueryCounter
from tests.storage_support import admin_account_status_queries_row_facts1


class AdminAccountStatusQueryTestsCases1:
    def test_combined_account_search_uses_historical_method_and_country(self):
        account_ids = {}
        for name, driver, region in (
            ("protocol-jp", "protocol", "JP"),
            ("protocol-us", "protocol", "US"),
            ("browser-jp", "roxy", "JP"),
            ("missing-country", "protocol", None),
            ("missing-method", None, "JP"),
        ):
            account_id = admin_account_status_queries_row_facts1.combined_account_search_uses_historical_method_and_country_insert_row_1(
                {
                    "email": f"{name}@search.test",
                    "email_source": "outlook",
                    "registration_proxy_region": region,
                    "note": "协议 jp 待整理",
                }
            )
            account_ids[name] = account_id
            if driver:
                admin_account_status_queries_row_facts1.combined_account_search_uses_historical_method_and_country_insert_row_2(
                    {
                        "job_uuid": f"search-{name}",
                        "account_id": account_id,
                        "job_type": "registration",
                        "data": {"config_snapshot": {"registration_driver": driver}},
                    }
                )
        for query, expected in (
            ("协议 jp", "protocol-jp"),
            ("协议/jp注册", "protocol-jp"),
            ("方式:协议 地区:日本", "protocol-jp"),
            ("浏览器 JP", "browser-jp"),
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
        account_id = (
            admin_account_status_queries_row_facts1.account_method_search_uses_latest_registration_attempt_insert_row_3(
                {"email": "latest-attempt@example.test", "registration_driver": "protocol"}
            )
        )
        for index, (job_type, driver) in enumerate(
            (
                ("registration", "protocol"),
                ("REGISTRATION_RESUME", "API"),
                ("codex", "roxy"),
            )
        ):
            admin_account_status_queries_row_facts1.account_method_search_uses_latest_registration_attempt_insert_row_5(
                {
                    "job_uuid": f"latest-attempt-{index}",
                    "account_id": account_id,
                    "job_type": job_type,
                    "data": {"config_snapshot": {"registration_driver": driver}},
                }
            )
        self.assertEqual(repo.account_query_count({"q": "方式:协议"}), 1)
        admin_account_status_queries_row_facts1.account_method_search_uses_latest_registration_attempt_insert_row_4(
            {"job_uuid": "latest-attempt-without-driver", "account_id": account_id, "data": {"config_snapshot": {}}}
        )
        self.assertEqual(repo.account_query_count({"q": "方式:协议"}), 0)

    def test_account_search_reuses_full_scope_for_total_and_facets_on_empty_page(self):
        for index in range(2):
            admin_account_status_queries_row_facts1.account_search_reuses_full_scope_for_total_and_facets_on_empty_page_insert_row_6(
                {
                    "email": f"shared-search-{index}@example.test",
                    "email_source": "outlook",
                    "updated_at": f"2026-11-1{index}",
                }
            )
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
            account_id = admin_account_status_queries_row_facts1.combined_account_search_keeps_pagination_archive_and_column_filters_insert_row_7(
                {
                    "email": f"page-{index}@search.test",
                    "email_source": "outlook" if index < 3 else "icloud_hide",
                    "registration_proxy_region": "JP",
                    "archived": index == 2,
                }
            )
            admin_account_status_queries_row_facts1.combined_account_search_keeps_pagination_archive_and_column_filters_insert_row_8(
                {
                    "job_uuid": f"search-page-{index}",
                    "account_id": account_id,
                    "data": {"config_snapshot": {"registration_driver": "protocol"}},
                }
            )
            if index < 2:
                expected.append(account_id)
        for query_fn in (repo.list_accounts, repo.list_account_statuses):
            pages = [
                query_fn(repo.PageRequest(page=page, page_size=1, filters={"source": "outlook"}), q="协议/jp")
                for page in (1, 2)
            ]
            self.assertEqual([result["total"] for result in pages], [2, 2])
            self.assertEqual({result["items"][0]["id"] for result in pages}, set(expected))

    def test_scoped_account_search_preserves_literal_text_and_field_boundaries(self):
        target = admin_account_status_queries_row_facts1.scoped_account_search_preserves_literal_text_and_field_boundaries_insert_row_9(
            {"email": "literal@search.test", "user_name": "Alice Smith", "note": "jp a/b 100% ready_one"}
        )
        admin_account_status_queries_row_facts1.scoped_account_search_preserves_literal_text_and_field_boundaries_insert_row_10(
            {
                "email": "jp@search.test",
                "user_name": "Alice Jones",
                "note": "a b 1000 readyXone",
                "access_token": "credential-only-marker",
            }
        )
        for query in (
            "备注:jp",
            '姓名:"Alice Smith"',
            '备注:"a/b"',
            "备注:100%",
            "备注:ready_one",
            f"ID:{target}",
            '"jp" 姓名:Smith',
        ):
            with self.subTest(query=query):
                result = repo.list_accounts(repo.PageRequest(), q=query)
                self.assertEqual([row["id"] for row in result["items"]], [target])
        for query in ("备注:credential-only-marker", "邮箱:jp 姓名:Smith"):
            self.assertEqual(repo.list_accounts(repo.PageRequest(), q=query)["total"], 0)

    def test_registration_query_uses_latest_registration_attempt_driver(self):
        account_id = admin_account_status_queries_row_facts1.registration_query_uses_latest_registration_attempt_driver_insert_row_11(
            {"email": "driver-history@example.test"}
        )
        admin_account_status_queries_row_facts1.registration_query_uses_latest_registration_attempt_driver_insert_row_12(
            {
                "job_uuid": "driver-history-protocol",
                "email": "driver-history@example.test",
                "account_id": account_id,
                "job_type": "registration",
                "data": {"config_snapshot": {"registration_driver": "protocol"}},
            }
        )
        admin_account_status_queries_row_facts1.registration_query_uses_latest_registration_attempt_driver_insert_row_13(
            {
                "job_uuid": "driver-history-roxy",
                "email": "driver-history@example.test",
                "account_id": account_id,
                "job_type": "registration_resume",
                "data": {"config_snapshot": {"registration_driver": "roxy"}},
            }
        )

        protocol = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q="protocol")
        roxy = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q="roxy")
        self.assertNotIn(account_id, {item["id"] for item in protocol["items"]})
        self.assertIn(account_id, {item["id"] for item in roxy["items"]})
