"""邮箱池与 Codex 凭证的管理投影。"""

import json

from core import db
from core.storage import admin_repository as repo
from core.storage import records as rs
from tests.storage.admin_repository_support import AdminRepositoryFixture
from tests.storage_support import admin_inventory_queries_row_facts1


class AdminInventoryQueryTests(AdminRepositoryFixture):
    def test_email_pool_is_unified_and_does_not_return_secrets(self):
        result = repo.list_email_pool(repo.PageRequest(page=1, page_size=20, filters={"source": "all"}))
        self.assertEqual(result["total"], 3)
        self.assertEqual({row["source"] for row in result["items"]}, {"outlook", "cloudflare_domain", "icloud_hide"})
        for row in result["items"]:
            self.assertNotIn("password", row)
            self.assertNotIn("code_url", row)

    def test_email_pool_exposes_usage_and_resource_metadata_without_account_token(self):
        admin_inventory_queries_row_facts1.email_pool_exposes_usage_and_resource_metadata_without_account_token_insert_row_1(
            {
                "email": "user0@example.test",
                "status": "used",
                "password": "mail-password",
                "client_id": "client-id",
                "refresh_token": "refresh-secret",
            }
        )

        result = repo.list_email_pool(repo.PageRequest(page=1, page_size=20, filters={"source": "outlook"}))
        item = next(row for row in result["items"] if row["email"] == "user0@example.test")

        self.assertEqual(item["usage_state"], "bound")
        self.assertEqual(item["registered_account_id"], self.account_ids[0])
        self.assertEqual(
            item["resource_meta"],
            {
                "password": True,
                "client_id": True,
                "refresh_token": True,
                "code_url": False,
            },
        )
        self.assertEqual(item["linked_account_status"], "active")
        self.assertNotIn("has_access_token", item)
        self.assertNotIn("refresh_token", item)
        self.assertNotIn("account_copy_line", item)

    def test_email_pool_bound_filter_follows_account_identity_in_any_pool_status(self):
        admin_inventory_queries_row_facts1.email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_2(
            {"email": "history-available@example.test", "status": "available"}
        )
        admin_inventory_queries_row_facts1.email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_3(
            {"email": "history-available@example.test"}
        )
        admin_inventory_queries_row_facts1.email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_4(
            {"email": "bound-filter@example.test", "status": "used"}
        )
        admin_inventory_queries_row_facts1.email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_5(
            {"email": "bound-filter@example.test"}
        )

        result = repo.list_email_pool(
            repo.PageRequest(
                page=1,
                page_size=20,
                filters={"source": "outlook", "usage": "bound"},
            )
        )

        self.assertEqual(
            {"bound-filter@example.test", "history-available@example.test"},
            {row["email"] for row in result["items"]},
        )

    def test_email_pool_can_filter_replaced_mailboxes(self):
        admin_inventory_queries_row_facts1.email_pool_can_filter_replaced_mailboxes_insert_row_6(
            {"email": "changed@example.test", "status": "replaced", "note": "邮箱已换绑，原邮箱不再使用"}
        )

        result = repo.list_email_pool(
            repo.PageRequest(
                page=1,
                page_size=20,
                filters={"source": "outlook", "status": "replaced"},
            )
        )

        self.assertEqual(1, result["total"])
        self.assertEqual("changed@example.test", result["items"][0]["email"])
        self.assertEqual("replaced", result["items"][0]["status"])
        self.assertIn("replaced", {item["value"] for item in result["facets"]["status"]})

    def test_codex_list_uses_relational_table_and_hides_content(self):
        result = repo.list_codex(repo.PageRequest(page=1, page_size=20, filters={"archived": "0"}))
        self.assertEqual(result["total"], 1)
        self.assertEqual(result["summary"], {"total": 1, "exported": 0, "pending": 1})
        self.assertNotIn("content", result["accounts"][0])
        self.assertEqual(result["accounts"][0]["access_token_preview"], "已保存")

    def test_codex_list_shows_deactivated_account_over_token_expiry(self):
        account_id = (
            admin_inventory_queries_row_facts1.codex_list_shows_deactivated_account_over_token_expiry_insert_row_7(
                {
                    "email": "dead-list@example.test",
                    "account_status": "deactivated",
                    "account_status_reason": "account_deactivated",
                }
            )
        )
        db.save_codex_credential_record(
            "codex-dead-list@example.test-free.json",
            {
                "email": "dead-list@example.test",
                "type": "codex",
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "expired": "2099-01-01T00:00:00Z",
            },
        )

        result = repo.list_codex(repo.PageRequest(page=1, page_size=20, filters={"archived": "0"}))

        item = next(row for row in result["accounts"] if row["email"] == "dead-list@example.test")
        self.assertEqual("deactivated", item["oauth_status"])
        self.assertTrue(item["oauth_reauth_required"])

    def test_codex_list_exposes_and_filters_sub2api_id_from_account_metadata(self):
        db.save_codex_credential_record(
            "codex-user2.json",
            {"email": "user2@example.test", "type": "codex", "access_token": "secret-token-2"},
        )
        admin_inventory_queries_row_facts1.codex_list_exposes_and_filters_sub2api_id_from_account_metadata_patch_row_8(
            self.account_ids[1], {"extra_json": json.dumps({"sub2api_account_id": 77})}
        )
        admin_inventory_queries_row_facts1.codex_list_exposes_and_filters_sub2api_id_from_account_metadata_patch_row_9(
            self.account_ids[2], {"extra_json": json.dumps({"sub2api_account_id": 145})}
        )

        listing = repo.list_codex(repo.PageRequest(page=1, page_size=20, filters={"archived": "0", "sub2api_id": "77"}))

        self.assertEqual(listing["total"], 1)
        self.assertEqual(listing["accounts"][0]["sub2api_account_id"], 77)

    def test_codex_list_treats_sub2api_link_as_exported_without_local_download(self):
        filename = "codex-user3.json"
        db.save_codex_credential_record(
            filename,
            {"email": "user3@example.test", "type": "codex", "access_token": "secret-token-3"},
        )
        admin_inventory_queries_row_facts1.codex_list_treats_sub2api_link_as_exported_without_local_download_patch_row_10(
            self.account_ids[3], {"extra_json": json.dumps({"sub2api_account_id": 207})}
        )

        exported = repo.list_codex(
            repo.PageRequest(page=1, page_size=20, filters={"archived": "0", "status": "exported"})
        )
        linked = next(row for row in exported["accounts"] if row["filename"] == filename)
        self.assertTrue(linked["exported"])
        self.assertEqual(linked["exported_count"], 0)
        self.assertEqual(linked["sub2api_account_id"], 207)
        self.assertEqual(exported["summary"], {"total": 2, "exported": 1, "pending": 1})
        self.assertEqual(
            {item["value"] for item in exported["facets"]["status"]},
            {"exported", "unexported"},
        )

        unexported = repo.list_codex(
            repo.PageRequest(page=1, page_size=20, filters={"archived": "0", "status": "unexported"})
        )
        self.assertNotIn(filename, {row["filename"] for row in unexported["accounts"]})

    def test_dashboard_codex_summary_counts_sub2api_link_as_exported(self):
        db.save_codex_credential_record(
            "codex-user4.json",
            {"email": "user4@example.test", "type": "codex", "access_token": "secret-token-4"},
        )
        admin_inventory_queries_row_facts1.dashboard_codex_summary_counts_sub2api_link_as_exported_patch_row_11(
            self.account_ids[4], {"extra_json": json.dumps({"sub2api_account_id": 308})}
        )

        result = repo.dashboard_aggregates()

        self.assertEqual(result["codex"], {"total": 2, "exported": 1, "pending": 1})

    def test_codex_saved_upload_receipt_counts_as_exported_in_list_filters_and_summaries(self):
        filename = "codex-user5.json"
        db.save_codex_credential_record(
            filename,
            {"email": "user5@example.test", "type": "codex", "access_token": "synthetic-uploaded-token"},
        )
        db.mark_codex_sub2_uploaded(filename)

        listing = repo.list_codex(repo.PageRequest(filters={"archived": "0"}))
        uploaded = next(row for row in listing["accounts"] if row["filename"] == filename)
        self.assertTrue(uploaded["exported"])
        self.assertEqual(uploaded["exported_count"], 0)
        self.assertIsNone(uploaded["exported_at"])
        self.assertEqual(uploaded["sub2_uploaded_count"], 1)
        self.assertTrue(uploaded["sub2_uploaded_at"])
        self.assertIsNone(uploaded["sub2api_account_id"])
        self.assertEqual(listing["summary"], {"total": 2, "exported": 1, "pending": 1})
        self.assertEqual(
            {item["value"]: item["count"] for item in listing["facets"]["status"]},
            {"exported": 1, "unexported": 1},
        )

        exported = repo.list_codex(repo.PageRequest(filters={"status": "exported"}))
        self.assertEqual(exported["total"], 1)
        self.assertEqual([row["filename"] for row in exported["accounts"]], [filename])
        unexported = repo.list_codex(repo.PageRequest(filters={"status": "unexported"}))
        self.assertEqual(unexported["total"], 1)
        self.assertEqual([row["filename"] for row in unexported["accounts"]], ["codex-user1.json"])
        self.assertEqual(repo.dashboard_aggregates()["codex"], listing["summary"])

    def test_codex_failed_upload_without_success_receipt_stays_unexported(self):
        filename = "codex-user1.json"
        db.mark_codex_sub2_sync_error(filename, "测试上传失败，尚未收到成功回执")

        unexported = repo.list_codex(repo.PageRequest(filters={"status": "unexported"}))
        self.assertEqual(unexported["total"], 1)
        self.assertFalse(unexported["accounts"][0]["exported"])
        self.assertEqual(unexported["accounts"][0]["sub2_uploaded_count"], 0)
        self.assertEqual(unexported["summary"], {"total": 1, "exported": 0, "pending": 1})
        self.assertEqual(
            {item["value"]: item["count"] for item in unexported["facets"]["status"]},
            {"unexported": 1},
        )
        exported = repo.list_codex(repo.PageRequest(filters={"status": "exported"}))
        self.assertEqual(exported["total"], 0)
        self.assertEqual(repo.dashboard_aggregates()["codex"], unexported["summary"])

    def test_codex_reset_download_mark_keeps_saved_upload_fact(self):
        filename = "codex-user1.json"
        db.mark_codex_exported(filename)
        receipt = db.mark_codex_sub2_uploaded(filename)
        db.reset_codex_exported(filename)

        exported = repo.list_codex(repo.PageRequest(filters={"status": "exported"}))
        self.assertEqual(exported["total"], 1)
        uploaded = exported["accounts"][0]
        self.assertTrue(uploaded["exported"])
        self.assertEqual(uploaded["exported_count"], 0)
        self.assertIsNone(uploaded["exported_at"])
        self.assertEqual(uploaded["sub2_uploaded_count"], 1)
        self.assertEqual(uploaded["sub2_uploaded_at"], receipt["sub2_uploaded_at"])
        self.assertEqual(exported["summary"], {"total": 1, "exported": 1, "pending": 0})
        self.assertEqual(repo.list_codex(repo.PageRequest(filters={"status": "unexported"}))["total"], 0)
