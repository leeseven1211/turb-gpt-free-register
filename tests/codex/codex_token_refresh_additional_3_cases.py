"""CodexOauthRefreshApiTests：additional_3 场景，沿用原测试类收集与夹具。"""
from unittest.mock import patch
from core.storage import admin_repository
from core.operations import task_gateway
from tests.storage_support import record_fixtures
from tests.storage_support import integration_record_reads
from tests.storage_support import codex_compatibility
from tests.storage_support import integration_private_facts


class CodexTokenRefreshAdditional3Cases:
    def test_bulk_endpoint_creates_token_refresh_tasks(self):
        account_id = 2**53 + 1
        filename = "codex-a@example.com-free.json"
        record_fixtures.create_account( {"id": account_id, "email": "a@example.com"})
        codex_compatibility.save_codex_credential_record(filename, {
            "email": "a@example.com",
            "type": "codex",
            "access_token": "test-access",
            "refresh_token": "test-refresh",
            "expired": "2099-01-01T00:00:00Z",
        })
        endpoint = "/api/codex/refresh-token-bulk"
        with patch.object(task_gateway, "notify_dispatch"):
            response = self.client.post(endpoint, json={"filenames": [filename]})
            busy = self.client.post(endpoint, json={"filenames": [filename]})

        self.assertEqual(202, response.status_code)
        result = response.get_json()
        self.assertEqual(1, result["started_count"])
        started = result["started"][0]
        self.assertEqual(filename, started["filename"])
        self.assertEqual(str(account_id), started["account_id"])
        self.assertRegex(started["task_id"], r"^[1-9][0-9]*$")
        self.assertRegex(started["run_id"], r"^[1-9][0-9]*$")
        run = integration_private_facts.operations_store_get_run(int(started["run_id"]))
        self.assertEqual("codex_token_refresh", run["task_type"])
        self.assertEqual(str(run["batch_id"]), result["batch_id"])
        self.assertEqual(409, busy.status_code)
        skipped = busy.get_json()["skipped"][0]
        self.assertEqual("account_busy", skipped["reason_code"])
        self.assertEqual(started["task_id"], skipped["task_id"])
        self.assertEqual(started["run_id"], skipped["run_id"])


    def test_full_oauth_save_clears_stale_refresh_error(self):
        filename = "codex-a@example.com-free.json"
        codex_compatibility.save_codex_credential_record(filename, {
            "email": "a@example.com",
            "type": "codex",
            "access_token": "old-access",
            "refresh_token": "old-refresh",
            "account_id": "acct-a",
            "expired": "2026-09-05T00:00:00Z",
        })
        row = integration_record_reads.find_codex_credential_by_filename( filename)
        record_fixtures.update_codex_credential( row["id"], {
            "oauth_refresh_attempted_at": "2026-08-26T13:41:40",
            "oauth_refresh_error": "refresh_token_invalidated: session has ended",
        })

        codex_compatibility.save_codex_credential_record(filename, {
            "email": "a@example.com",
            "type": "codex",
            "access_token": "new-access",
            "refresh_token": "new-refresh",
            "account_id": "acct-a",
            "expired": "2099-01-01T00:00:00Z",
        })

        stored = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertIsNone(stored.get("oauth_refresh_attempted_at"))
        self.assertIsNone(stored.get("oauth_refresh_error"))
        listing = admin_repository.list_codex(
            integration_private_facts.admin_repository_PageRequest(page=1, page_size=20, filters={"archived": "0"})
        )
        item = listing["accounts"][0]
        self.assertEqual("valid", item["oauth_status"])
        self.assertFalse(item["oauth_reauth_required"])


    def test_oauth_save_cannot_clear_deactivated_account_projection(self):
        record_fixtures.create_account( {
            "email": "dead-save@example.com",
            "account_status": "deactivated",
            "account_status_reason": "account_deactivated",
        })
        filename = "codex-dead-save@example.com-free.json"

        codex_compatibility.save_codex_credential_record(filename, {
            "email": "dead-save@example.com",
            "type": "codex",
            "access_token": "new-access",
            "refresh_token": "new-refresh",
            "expired": "2099-01-01T00:00:00Z",
        })

        stored = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertEqual("deactivated", stored["oauth_status"])
        self.assertEqual("deactivated", stored["oauth_account_status"])
        self.assertTrue(stored["oauth_reauth_required"])


    def test_sub2_upload_tracking_increments_after_refresh(self):
        filename = "codex-count@example.com-free.json"
        codex_compatibility.save_codex_credential_record(filename, {
            "email": "count@example.com",
            "type": "codex",
            "access_token": "access",
            "refresh_token": "refresh",
            "account_id": "acct-count",
            "expired": "2026-09-05T00:00:00Z",
        })

        updated = codex_compatibility.mark_codex_sub2_uploaded(filename)

        self.assertEqual(1, updated["sub2_uploaded_count"])
        stored = integration_record_reads.find_codex_credential_by_filename( filename)
        self.assertEqual(1, stored["sub2_uploaded_count"])
