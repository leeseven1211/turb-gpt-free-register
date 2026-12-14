"""Sub2ApiSyncStorageTests：concurrency 场景，沿用原测试类收集与夹具。"""
import threading
from unittest.mock import patch
from tests.storage_support import record_fixtures
from tests.storage_support import integration_record_reads, sub2api_email_fact_lock


class Sub2ApiSyncConcurrencyCases:
    def test_new_sync_accounts_inherit_parent_and_full_address_ledger_failures(self):
        from core.integrations.sub2api.sync import sync_sub2api_records

        parent_id = record_fixtures.create_icloud_mailbox( {
            "email": "invalid-parent@example.test", "account_id": "test-subaccount",
            "status": "used", "email_invalid": True, "email_invalid_reason": "母邮箱失效",
            "email_invalid_source": "manual", "email_invalid_at": "2026-10-25T10:00:00Z",
        })
        child = "valid-parent+invalid-child@example.test"
        record_fixtures.create_email_address_allocation( {
            "address": child, "address_norm": child, "source": "icloud_hide",
            "parent_kind": "email_pool_icloud_hide", "parent_id": parent_id,
            "parent_address": "invalid-parent@example.test", "inbox_profile_id": 1,
            "strategy": "plus_tag", "tag": "invalid-child", "acquisition_id": "test-sync-ledger",
            "owner_kind": "registration_root", "owner_id": "test-sync-root", "state": "used",
            "email_invalid": True, "email_invalid_reason": "完整地址失效",
            "email_invalid_source": "manual", "email_invalid_at": "2026-10-25T11:00:00Z",
        })
        with patch("core.integrations.sub2api.sync.db.list_codex_accounts", return_value=[]):
            result = sync_sub2api_records([
                self._sync_record("invalid-parent@example.test", email_invalid=False),
                self._sync_record(child, email_invalid=False),
            ], email_source="icloud_hide", sync_codex=False)
        self.assertEqual(0, result["failed_count"])
        self.assertEqual(2, result["accounts_created"])
        for email, reason in (("invalid-parent@example.test", "母邮箱失效"), (child, "完整地址失效")):
            with self.subTest(email=email):
                row = integration_record_reads.find_account_by_email( email)
                self.assertIs(row["email_invalid"], True)
                self.assertEqual(reason, row["email_invalid_reason"])
                self.assertEqual(email, row["email_invalid_email"])


    def test_sync_existing_account_preserves_local_email_fact_and_ignores_external_marker(self):
        from core.integrations.sub2api.sync import sync_sub2api_records

        for invalid in (False, True):
            email = f"existing-{invalid}@example.test"
            record_fixtures.create_account( {
                "email": email, "email_source": "outlook", "email_invalid": invalid,
                "email_invalid_reason": "本地依据" if invalid else None,
                "email_invalid_source": "manual", "email_invalid_at": "2026-10-25T10:00:00Z",
                "email_invalid_email": email,
            })
            with patch("core.integrations.sub2api.sync.db.list_codex_accounts", return_value=[]):
                result = sync_sub2api_records([
                    self._sync_record(email, email_invalid=not invalid, email_invalid_reason="外部字段"),
                ], email_source="icloud_hide", sync_codex=False)
            self.assertEqual(0, result["failed_count"])
            self.assertEqual(1, result["accounts_updated"])
            row = integration_record_reads.find_account_by_email( email)
            self.assertIs(row["email_invalid"], invalid)
            self.assertEqual("本地依据" if invalid else None, row.get("email_invalid_reason"))
            self.assertEqual("outlook", row["email_source"])


    def test_new_sync_uses_actual_email_source_and_ignores_untrusted_external_marker(self):
        from core.integrations.sub2api.sync import sync_sub2api_records

        email = "different-source@example.test"
        record_fixtures.create_icloud_mailbox( {
            "email": email, "status": "used", "email_invalid": True,
        })
        with patch("core.integrations.sub2api.sync.db.list_codex_accounts", return_value=[]):
            result = sync_sub2api_records([
                self._sync_record(email, email_invalid=True, email_invalid_reason="外部字段"),
            ], email_source="email_butler", sync_codex=False)
        self.assertEqual(0, result["failed_count"])
        row = integration_record_reads.find_account_by_email( email)
        self.assertIs(row["email_invalid"], False)
        self.assertNotEqual("外部字段", row.get("email_invalid_reason"))


    def test_sync_waits_for_email_facts_before_taking_account_lock_and_inherits_commit(self):
        from core.integrations.sub2api.sync import sync_sub2api_records

        email = "locked-sync@example.test"
        parent_id = record_fixtures.create_icloud_mailbox( {
            "email": email, "status": "used",
        })
        results, failures = [], []

        def synchronize():
            try:
                results.append(sync_sub2api_records([self._sync_record(email)], email_source="icloud_hide", sync_codex=False))
            except BaseException as error:
                failures.append(error)

        worker = threading.Thread(target=synchronize, daemon=True)
        observed_wait = False
        with patch("core.integrations.sub2api.sync.db.list_codex_accounts", return_value=[]):
            try:
                observed_wait, account_lock_available = sub2api_email_fact_lock.wait_and_invalidate_parent(worker, email, parent_id)
                worker.join(10)
            finally:
                if worker.ident is not None:
                    worker.join(10)
        self.assertTrue(observed_wait, "同步绕过邮箱事实共享锁")
        self.assertTrue(account_lock_available, "等待邮箱事实时已提前取得账号锁")
        self.assertFalse(worker.is_alive())
        self.assertEqual([], failures)
        self.assertEqual(0, results[0]["failed_count"])
        row = integration_record_reads.find_account_by_email( email)
        self.assertIs(row["email_invalid"], True)
        self.assertEqual("事务内确认失效", row["email_invalid_reason"])


    def test_sync_repairs_identity_sequence_before_inserting_new_account(self):
        record_fixtures.seed_accounts( [{
            "id": 455,
            "email": "existing@example.test",
            "created_at": "2026-01-01T00:00:00",
            "updated_at": "2026-01-01T00:00:00",
        }])

        from core.integrations.sub2api.sync import sync_sub2api_records

        raw = {
            "name": "new@example.test",
            "platform": "openai",
            "type": "oauth",
            "credentials": {
                "email": "new@example.test",
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "chatgpt_account_id": "account-new",
                "plan_type": "free",
            },
        }
        with patch("core.integrations.sub2api.sync.db.list_codex_accounts", return_value=[]):
            result = sync_sub2api_records([raw])

        self.assertEqual(result["failed_count"], 0)
        self.assertEqual(result["accounts_created"], 1)
        stored = integration_record_reads.find_account_by_email( "new@example.test", lower=True)
        self.assertIsNotNone(stored)
        self.assertGreater(int(stored["id"]), 455)
        self.assertEqual(stored["registration_proxy_region"], "US")


    def test_sync_persists_sub2api_401_on_codex_credential(self):
        from core.integrations.sub2api.sync import sync_sub2api_records

        raw = {
            "name": "revoked@example.test",
            "platform": "openai",
            "type": "oauth",
            "status": "error",
            "error_message": "Token revoked (401): invalidated oauth token",
            "credentials": {
                "email": "revoked@example.test",
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "chatgpt_account_id": "account-revoked",
                "plan_type": "free",
            },
        }
        with patch("core.integrations.sub2api.sync.db.list_codex_accounts", return_value=[]):
            result = sync_sub2api_records([raw])

        self.assertEqual(result["failed_count"], 0)
        stored = integration_record_reads.find_codex_credential_by_filename(

            "codex-revoked@example.test-free.json",
        )
        self.assertEqual(stored["sub2api_status"], "error")
        self.assertEqual(stored["sub2api_http_status"], 401)
