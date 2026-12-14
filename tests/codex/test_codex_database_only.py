# -*- coding: utf-8 -*-
"""Codex 凭证和操作状态只在 PostgreSQL 中持久化。"""
from concurrent.futures import ThreadPoolExecutor
import json

from core.storage import compat_export
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records
from tests.storage_support import integration_record_reads
from tests.storage_support import codex_database_only_scenario
from tests.storage_support import codex_compatibility, integration_lifecycle


class CodexDatabaseOnlyTests(PostgresTestCase):
    def setUp(self):
        integration_lifecycle.record_reset_ready()
        integration_lifecycle.record_init()
        self.filename = "codex-database-only@example.test-free.json"
        self.content = {
            "email": "database-only@example.test",
            "account_id": "acct-database-only",
            "type": "codex",
            "access_token": "synthetic-access",
            "refresh_token": "synthetic-refresh",
        }

    def assert_no_codex_snapshots(self):
        compat_export.flush()
        self.assertFalse(codex_compatibility.legacy_codex_directory().exists(), "业务写入不得生成凭证目录")
        self.assertFalse(codex_compatibility.legacy_codex_export_state().exists(), "业务写入不得生成导出状态文件")
        self.assert_no_collection_copies()

    def assert_no_collection_copies(self):
        observed_1 = codex_database_only_scenario.assert_no_collection_copies_database_1()
        self.assertEqual(observed_1, 0, 'Codex 操作不得生成全量集合副本')

    def test_credential_lifecycle_persists_without_generating_snapshots(self):
        codex_compatibility.save_codex_credential_record(self.filename, self.content)
        self.assert_no_codex_snapshots()
        updated = {**self.content, "access_token": "synthetic-updated"}
        codex_compatibility.write_codex_credential(self.filename, updated)
        self.assert_no_codex_snapshots()
        raw, filename = codex_compatibility.read_codex_credential(self.filename)
        self.assertEqual(filename, self.filename)
        self.assertEqual(json.loads(raw)["access_token"], "synthetic-updated")

        def increment(index):
            if index % 2:
                return codex_compatibility.mark_codex_exported(self.filename)
            return codex_compatibility.mark_codex_sub2_uploaded(self.filename)

        with ThreadPoolExecutor(max_workers=6) as executor:
            list(executor.map(increment, range(16)))
        stored = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(stored["exported_count"], 8)
        self.assertEqual(stored["sub2_uploaded_count"], 8)
        self.assertTrue(stored["exported_at"])
        self.assertTrue(stored["sub2_uploaded_at"])
        self.assert_no_codex_snapshots()

        codex_compatibility.mark_codex_sub2_sync_error(self.filename, "测试同步失败")
        codex_compatibility.mark_codex_oauth_refresh(self.filename, error="测试刷新失败")
        self.assertTrue(codex_compatibility.archive_codex(self.filename, True)["archived"])
        self.assertEqual(codex_compatibility.list_codex_accounts(), [])
        self.assertEqual(len(codex_compatibility.list_codex_accounts(archived="1")), 1)
        self.assert_no_codex_snapshots()
        codex_compatibility.archive_codex(self.filename, False)
        codex_compatibility.reset_codex_exported(self.filename)
        stored = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(stored["exported_count"], 0)
        self.assertIsNone(stored["exported_at"])
        self.assertEqual(stored["sub2_uploaded_count"], 8)
        self.assertEqual(stored["sub2_sync_error"], "测试同步失败")
        self.assertEqual(stored["oauth_refresh_error"], "测试刷新失败")
        self.assertFalse(stored["archived"])
        self.assertEqual(codex_compatibility.codex_accounts_summary(), {"total": 1, "exported": 1, "pending": 0})
        self.assert_no_codex_snapshots()
        self.assertTrue(codex_compatibility.delete_codex_credential(self.filename))
        self.assertIsNone(integration_record_reads.find_codex_credential_by_filename( self.filename))
        self.assert_no_codex_snapshots()

    def test_summary_counts_upload_receipt_without_download_and_excludes_failed_or_archived(self):
        codex_compatibility.save_codex_credential_record(self.filename, self.content)
        codex_compatibility.mark_codex_sub2_sync_error(self.filename, "测试上传失败，尚未收到成功回执")
        self.assertEqual(codex_compatibility.codex_accounts_summary(), {"total": 1, "exported": 0, "pending": 1})

        codex_compatibility.mark_codex_sub2_uploaded(self.filename)
        self.assertEqual(codex_compatibility.codex_accounts_summary(), {"total": 1, "exported": 1, "pending": 0})
        stored = integration_record_reads.find_codex_credential_by_filename( self.filename)
        self.assertEqual(stored["exported_count"], 0)
        self.assertEqual(stored["sub2_uploaded_count"], 1)
        self.assertIsNone(stored["sub2_sync_error"])

        codex_compatibility.archive_codex(self.filename, True)
        self.assertEqual(codex_compatibility.codex_accounts_summary(), {"total": 0, "exported": 0, "pending": 0})
        self.assert_no_codex_snapshots()

    def test_legacy_files_do_not_change_database_or_get_rewritten_or_deleted(self):
        other_records.create_codex_credential( {
            "filename": self.filename,
            "email": self.content["email"],
            "account_id": self.content["account_id"],
            "content": self.content,
            "exported_count": 0,
        })
        codex_compatibility.legacy_codex_directory().mkdir()
        legacy_credential = codex_compatibility.legacy_codex_directory() / self.filename
        credential_text = json.dumps({**self.content, "access_token": "stale-file-access"})
        state_text = json.dumps({self.filename: {"exported_count": 99, "archived": True}})
        legacy_credential.write_text(credential_text, encoding="utf-8")
        codex_compatibility.legacy_codex_export_state().write_text(state_text, encoding="utf-8")

        raw, _filename = codex_compatibility.read_codex_credential(self.filename)
        self.assertEqual(json.loads(raw)["access_token"], "synthetic-access")
        listing = codex_compatibility.list_codex_accounts()
        self.assertEqual(len(listing), 1)
        self.assertEqual(listing[0]["exported_count"], 0)
        codex_compatibility.mark_codex_exported(self.filename)
        codex_compatibility.mark_codex_sub2_uploaded(self.filename)
        self.assertTrue(codex_compatibility.delete_codex_credential(self.filename))
        self.assertFalse(codex_compatibility.delete_codex_credential(self.filename))
        compat_export.flush()
        self.assertTrue(legacy_credential.exists(), "删除数据库凭证不得删除历史文件")
        self.assertEqual(legacy_credential.read_text(encoding="utf-8"), credential_text)
        self.assertEqual(codex_compatibility.legacy_codex_export_state().read_text(encoding="utf-8"), state_text)
        self.assertIsNone(integration_record_reads.find_codex_credential_by_filename( self.filename))
        self.assert_no_collection_copies()
