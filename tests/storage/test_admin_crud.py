# -*- coding: utf-8 -*-
from concurrent.futures import ThreadPoolExecutor

from core.storage import admin_repository
from core import db
from core.storage import records as record_store
from tests.support_pg import PostgresTestCase
from webui.app import create_app
from tests.storage_support import record_fixtures
from tests.storage_support import record_reads
from tests.storage_support import admin_crud_row_facts1


class AdminCrudTests(PostgresTestCase):
    def setUp(self):
        record_store.reset_ready()
        admin_crud_row_facts1.setUp_init_1()

    def test_account_bulk_mutations_touch_only_selected_rows(self):
        first = record_fixtures.create_account({"email": "a@example.test"})
        second = record_fixtures.create_account({"email": "b@example.test"})

        updated, skipped = db.update_accounts_note([first, 99999], "reviewed")
        self.assertEqual([item["id"] for item in updated], [first])
        self.assertEqual(skipped, [{"id": 99999, "reason": "账号不存在"}])
        self.assertEqual(db.get_account(first)["note"], "reviewed")
        self.assertEqual(db.get_account(second)["note"], "")

        archived, skipped = db.archive_accounts([first, 99999], True)
        self.assertEqual([item["id"] for item in archived], [first])
        self.assertEqual(len(skipped), 1)
        deleted, skipped = db.delete_accounts([first, 99999])
        self.assertEqual([item["id"] for item in deleted], [first])
        self.assertIsNone(db.get_account(first))
        self.assertIsNotNone(db.get_account(second))

    def test_pool_claim_is_atomic_across_workers(self):
        record_fixtures.create_outlook_mailbox(
            {
                "email": "only@example.test",
                "status": "available",
                "password": "secret",
            }
        )
        with ThreadPoolExecutor(max_workers=6) as executor:
            results = list(executor.map(lambda _index: db.claim_next_outlook(), range(6)))
        claimed = [row for row in results if row]
        self.assertEqual(len(claimed), 1)
        self.assertEqual(claimed[0]["email"], "only@example.test")

    def test_email_list_is_compact_and_secret_endpoint_is_explicit(self):
        record_fixtures.create_outlook_mailbox(
            {
                "email": "pool@example.test",
                "status": "available",
                "password": "mail-password",
                "client_id": "client-id",
                "refresh_token": "refresh-secret",
            }
        )
        listing = admin_repository.list_email_pool(
            admin_repository.PageRequest(page=1, page_size=20, filters={"source": "outlook"})
        )
        item = listing["items"][0]
        self.assertTrue(item["has_password"])
        self.assertNotIn("password", item)
        self.assertNotIn("refresh_token", item)

        app = create_app(auth_code="test-auth")
        legacy_list = app.test_client().get(
            "/api/outlook?source=outlook&limit=20",
            headers={"X-Auth-Code": "test-auth"},
        )
        self.assertEqual(legacy_list.status_code, 200)
        self.assertNotIn("password", legacy_list.get_json()[0])
        self.assertNotIn("refresh_token", legacy_list.get_json()[0])

        response = app.test_client().get(
            "/api/outlook/secret?source=outlook&email=pool@example.test&field=copy_line",
            headers={"X-Auth-Code": "test-auth"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["value"],
            "pool@example.test----mail-password----client-id----refresh-secret",
        )

    def test_replaced_email_cannot_be_restored_to_available(self):
        record_fixtures.create_outlook_mailbox(
            {
                "email": "replaced@example.test",
                "status": "replaced",
                "note": "邮箱已换绑，原邮箱不再使用",
            }
        )
        app = create_app(auth_code="test-auth")
        response = app.test_client().post(
            "/api/outlook/status",
            json={
                "email": "replaced@example.test",
                "source": "outlook",
                "status": "available",
            },
            headers={"X-Auth-Code": "test-auth"},
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            "replaced",
            record_reads.find_outlook_mailbox_by_email(
                "replaced@example.test",
                lower=True,
            )["status"],
        )

    def test_email_import_preview_is_resource_only_and_reports_duplicates(self):
        record_fixtures.create_outlook_mailbox({"email": "existing@example.test", "status": "available"})
        app = create_app(auth_code="test-auth")
        text = "\n".join(
            [
                "new@example.test----password----client-id----refresh-token",
                "new@example.test====password-2====client-id-2====refresh-token-2",
                "existing@example.test----password----client-id----refresh-token",
                "not-an-email",
            ]
        )

        preview = app.test_client().post(
            "/api/outlook/import-preview",
            json={"source": "outlook", "text": text},
            headers={"X-Auth-Code": "test-auth"},
        )
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview.get_json()["total_lines"], 4)
        self.assertEqual(preview.get_json()["valid"], 3)
        self.assertEqual(preview.get_json()["invalid"], 1)
        self.assertEqual(preview.get_json()["duplicate_in_input"], 1)
        self.assertEqual(preview.get_json()["existing"], 1)
        self.assertEqual(preview.get_json()["new"], 1)

        imported = app.test_client().post(
            "/api/outlook/import",
            json={"source": "outlook", "text": text},
            headers={"X-Auth-Code": "test-auth"},
        )
        self.assertEqual(imported.status_code, 200)
        self.assertEqual(imported.get_json()["inserted"], 1)
        self.assertEqual(imported.get_json()["invalid"], 1)
        self.assertFalse(imported.get_json()["as_registered"])
        self.assertIsNotNone(record_reads.find_outlook_mailbox_by_email("new@example.test"))
        self.assertIsNone(record_reads.find_account_by_email("new@example.test"))

    def test_codex_crud_uses_database_and_atomic_counters(self):
        filename = "codex-user@example.test-free.json"
        content = {
            "email": "user@example.test",
            "type": "codex",
            "access_token": "access-secret",
            "refresh_token": "refresh-secret",
            "account_id": "acct-1",
        }
        db.save_codex_credential_record(filename, content)
        listing = admin_repository.list_codex(
            admin_repository.PageRequest(page=1, page_size=20, filters={"archived": "0"})
        )
        self.assertEqual(listing["total"], 1)
        self.assertNotIn("content", listing["accounts"][0])
        self.assertEqual(listing["accounts"][0]["access_token_preview"], "已保存")

        with ThreadPoolExecutor(max_workers=5) as executor:
            list(executor.map(lambda _index: db.mark_codex_exported(filename), range(5)))
        stored = record_reads.find_codex_credential_by_filename(filename)
        self.assertEqual(stored["exported_count"], 5)

        raw, actual = db.read_codex_credential(filename)
        self.assertEqual(actual, filename)
        self.assertIn("access-secret", raw)
        self.assertTrue(db.archive_codex(filename, True)["archived"])
        self.assertTrue(db.delete_codex_credential(filename))
        self.assertIsNone(record_reads.find_codex_credential_by_filename(filename))

    def test_codex_save_merges_email_case_variant_for_same_account(self):
        old_filename = "codex-User@example.test-free.json"
        old_content = {
            "email": "User@example.test",
            "type": "codex",
            "access_token": "old-access",
            "refresh_token": "old-refresh",
            "account_id": "acct-case-merge",
            "expired": "2026-09-08T00:00:00Z",
        }
        db.save_codex_credential_record(old_filename, old_content)
        old_row = record_reads.find_codex_credential_by_filename(old_filename)

        new_filename = "codex-user@example.test-free.json"
        db.save_codex_credential_record(
            new_filename,
            {
                **old_content,
                "email": "user@example.test",
                "access_token": "new-access",
                "refresh_token": "new-refresh",
                "expired": "2099-01-01T00:00:00Z",
            },
        )

        rows = admin_crud_row_facts1.codex_save_merges_email_case_variant_for_same_account_list_rows_2(
            ("acct-case-merge",)
        )
        self.assertEqual(1, len(rows))
        self.assertEqual(old_row["id"], rows[0]["id"])
        self.assertEqual(new_filename, rows[0]["filename"])
        self.assertEqual("user@example.test", rows[0]["email"])
        self.assertEqual("new-access", rows[0]["content"]["access_token"])
        self.assertEqual("new-refresh", rows[0]["content"]["refresh_token"])

    def test_job_batch_delete_has_atomic_running_guard(self):
        terminal = record_fixtures.create_registration_job(
            {
                "job_uuid": "terminal-job",
                "status": "failed",
            }
        )
        running = record_fixtures.create_registration_job(
            {
                "job_uuid": "running-job",
                "status": "running",
            }
        )
        deleted, skipped = db.delete_jobs([terminal, running, 99999], delete_log=False)
        self.assertEqual([int(row["id"]) for row in deleted], [terminal])
        self.assertEqual({item["reason"] for item in skipped}, {"运行中，不能删除", "任务不存在"})
        self.assertIsNotNone(db.get_job(running))


if __name__ == "__main__":
    import unittest

    unittest.main()
