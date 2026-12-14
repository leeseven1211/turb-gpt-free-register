"""账号列表与历史注册信息的仓储查询。"""

import json

from core.storage import admin_repository as repo
from core.storage import records as rs
from tests.storage.admin_repository_support import AdminRepositoryFixture, _QueryCounter as _QueryCounter
from tests.storage_support import admin_repository_row_facts1


class AdminRepositoryTests(AdminRepositoryFixture):
    def test_status_poll_preserves_separate_local_and_remote_password_facts(self):
        acc_id = (
            admin_repository_row_facts1.status_poll_preserves_separate_local_and_remote_password_facts_insert_row_1(
                {
                    "email": "credential-status@example.test",
                    "extra_json": json.dumps({"account_password": "private-value"}),
                    "last_password_auth_status": "verified",
                    "last_auth_method": "roxy_browser",
                    "live_checked_at": "2026-11-03T12:00:00",
                }
            )
        )
        result = repo.list_account_statuses(repo.PageRequest(page=1, page_size=100), q="credential-status")
        item = next(row for row in result["items"] if row["id"] == acc_id)
        self.assertTrue(item["has_account_password"])
        self.assertEqual(item["last_password_auth_status"], "verified")
        self.assertEqual(item["last_auth_method"], "roxy_browser")
        self.assertNotIn("private-value", json.dumps(item))

    def test_accounts_are_filtered_and_paginated_in_repository(self):
        result = repo.list_accounts(
            repo.PageRequest(page=2, page_size=7, filters={"source": "icloud_hide"}),
            archived="0",
        )
        self.assertEqual(result["total"], 15)
        self.assertEqual(len(result["items"]), 7)
        self.assertTrue(result["revision"])
        self.assertIn("source", result["facets"])
        self.assertTrue(all(item["email_source"] == "icloud_hide" for item in result["items"]))

    def test_account_query_matches_registration_driver_and_safe_display_fields(self):
        protocol_id = (
            admin_repository_row_facts1.account_query_matches_registration_driver_and_safe_display_fields_insert_row_2(
                {
                    "email": "protocol-search@example.test",
                    "email_source": "protocol-source",
                    "user_name": "协议用户",
                    "note": "协议注册样本",
                }
            )
        )
        roxy_id = (
            admin_repository_row_facts1.account_query_matches_registration_driver_and_safe_display_fields_insert_row_3(
                {
                    "email": "roxy-search@example.test",
                    "email_source": "outlook",
                    "user_name": "浏览器用户",
                    "note": "Roxy 样本",
                }
            )
        )
        open_source_id = (
            admin_repository_row_facts1.account_query_matches_registration_driver_and_safe_display_fields_insert_row_4(
                {
                    "email": "open-source-search@example.test",
                    "email_source": "outlook",
                    "user_name": "开源用户",
                    "note": "开源协议样本",
                }
            )
        )
        admin_repository_row_facts1.account_query_matches_registration_driver_and_safe_display_fields_insert_row_5(
            {"email": "contains-protocol@example.test", "email_source": "outlook"}
        )
        admin_repository_row_facts1.account_query_matches_registration_driver_and_safe_display_fields_insert_row_6(
            {
                "job_uuid": "driver-protocol-search",
                "email": "protocol-search@example.test",
                "account_id": protocol_id,
                "job_type": "registration",
                "data": {"config_snapshot": {"registration_driver": "protocol"}},
            }
        )
        admin_repository_row_facts1.account_query_matches_registration_driver_and_safe_display_fields_insert_row_7(
            {
                "job_uuid": "driver-roxy-search",
                "email": "roxy-search@example.test",
                "account_id": roxy_id,
                "job_type": "registration",
                "data": {"config_snapshot": {"registration_driver": "roxy"}},
            }
        )
        admin_repository_row_facts1.account_query_matches_registration_driver_and_safe_display_fields_insert_row_8(
            {
                "job_uuid": "driver-protocol-oss-search",
                "email": "open-source-search@example.test",
                "account_id": open_source_id,
                "job_type": "registration",
                "data": {"config_snapshot": {"registration_driver": "protocol_oss"}},
            }
        )

        for query in ("protocol", "协议注册"):
            with self.subTest(query=query):
                result = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q=query)
                self.assertEqual(result["total"], 1)
                self.assertEqual(result["items"][0]["id"], protocol_id)

        for query in ("roxy", "浏览器"):
            with self.subTest(query=query):
                result = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q=query)
                self.assertEqual(result["total"], 1)
                self.assertEqual(result["items"][0]["id"], roxy_id)

        for query in ("开源协议", "开源协议注册", "方式:protocol_oss"):
            with self.subTest(query=query):
                result = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q=query)
                self.assertEqual(result["total"], 1)
                self.assertEqual(result["items"][0]["id"], open_source_id)

        for query, expected in (
            (str(protocol_id), protocol_id),
            ("协议用户", protocol_id),
            ("protocol-source", protocol_id),
            ("协议注册样本", protocol_id),
        ):
            with self.subTest(query=query):
                result = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q=query)
                self.assertEqual(result["total"], 1)
                self.assertEqual(result["items"][0]["id"], expected)

        # 轻量状态接口必须沿用相同的账号搜索条件。
        status = repo.list_account_statuses(repo.PageRequest(page=1, page_size=20), q="protocol")
        self.assertEqual(status["total"], 1)
        self.assertEqual(status["items"][0]["id"], protocol_id)

    def test_account_registration_driver_projects_metadata_then_latest_registration_job(self):
        expected = {}
        for name, metadata, drivers, driver in (
            (
                "top-level",
                {"registration_driver": " ROXY ", "extra_json": {"registration_driver": "protocol"}},
                ["protocol_oss"],
                "roxy",
            ),
            (
                "extra-object",
                {"extra_json": {"registration_driver": "roxy_oss", "account_password": "private-value"}},
                ["protocol"],
                "roxy_oss",
            ),
            (
                "extra-string",
                {
                    "extra_json": json.dumps(
                        {"registration_driver": "protocol_oss", "account_password": "private-value"}
                    )
                },
                [],
                "protocol_oss",
            ),
            ("latest-job", {}, ["protocol", "protocol_oss_2"], "protocol_oss_2"),
            ("invalid-extra", {"extra_json": "{invalid-json"}, ["protocol"], "protocol"),
            ("unknown", {}, [], None),
            ("latest-unknown", {}, ["protocol", None], None),
        ):
            account_id = admin_repository_row_facts1.account_registration_driver_projects_metadata_then_latest_registration_job_insert_row_9(
                {"email": f"driver-{name}@example.test", **metadata}
            )
            expected[account_id] = driver
            for index, job_driver in enumerate(drivers):
                admin_repository_row_facts1.account_registration_driver_projects_metadata_then_latest_registration_job_insert_row_11(
                    {
                        "job_uuid": f"driver-projection-{name}-{index}",
                        "account_id": account_id,
                        "job_type": "registration_resume" if index else "registration",
                        "data": {"config_snapshot": {"registration_driver": job_driver}},
                    }
                )
            admin_repository_row_facts1.account_registration_driver_projects_metadata_then_latest_registration_job_insert_row_10(
                {
                    "job_uuid": f"driver-projection-{name}-non-registration",
                    "account_id": account_id,
                    "job_type": "account_setup",
                    "data": {"config_snapshot": {"registration_driver": "roxy"}},
                }
            )

        result = repo.list_accounts(repo.PageRequest(page_size=500))
        projected = {row["id"]: row for row in result["items"] if row["id"] in expected}
        self.assertEqual(set(projected), set(expected))
        for account_id, driver in expected.items():
            with self.subTest(account_id=account_id):
                row = projected[account_id]
                self.assertEqual(row.get("registration_driver"), driver)
                self.assertNotIn("extra_json", row)
                self.assertNotIn("private-value", json.dumps(row))

    def test_account_query_does_not_scan_arbitrary_json_or_credentials(self):
        admin_repository_row_facts1.account_query_does_not_scan_arbitrary_json_or_credentials_insert_row_12(
            {
                "email": "safe-fields-only@example.test",
                "access_token": "credential-only-marker",
                "secret_marker": "private-json-marker",
            }
        )

        for query in ("credential-only-marker", "private-json-marker"):
            with self.subTest(query=query):
                result = repo.list_accounts(repo.PageRequest(page=1, page_size=20), q=query)
                self.assertEqual(result["total"], 0)
