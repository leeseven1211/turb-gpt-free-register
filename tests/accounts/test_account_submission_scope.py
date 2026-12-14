"""账号受理只向业务层提供领域能力。"""
from core.storage.accounts import bulk_submission
from tests.support_pg import PostgresTestCase
from tests.storage_support import account_record_fixtures, account_business_transaction, account_history_facts


class AccountSubmissionScopeTests(PostgresTestCase):
    def test_scope_hides_database_operations_and_expires_after_exit(self):
        with bulk_submission.submission_scope() as batch:
            for name in ("cursor", "execute", "commit", "rollback", "connection", "conn"):
                self.assertFalse(hasattr(batch, name), name)
            self.assertEqual({}, batch.lock_accounts([]))
        with self.assertRaisesRegex(RuntimeError, "已结束"):
            batch.lock_accounts([])

    def test_final_receipt_failure_rolls_back_claim_batch_task_and_run(self):
        from unittest.mock import patch
        from core.accounts.bulk_submission import submit_accounts
        from core.storage.operations import common

        account_record_fixtures.seed_accounts([{
            "id": 7, "email": "scope@example.test", "access_token": "synthetic",
        }])
        with patch.object(bulk_submission.SubmissionBatch, "finish_batch", side_effect=RuntimeError("receipt failure")), \
                patch("core.operations.task_gateway.notify_dispatch") as notify:
            with self.assertRaisesRegex(RuntimeError, "receipt failure"):
                submit_accounts([7], operation="live")
        notify.assert_not_called()
        self.assertIsNone(account_record_fixtures.snapshot_account(7)["live_check_status"])
        for table, count in account_history_facts.submission_counts():
            self.assertEqual(0, count, table)

    def test_device_capture_sql_failure_preserves_callers_previous_write(self):
        from unittest.mock import patch
        from core.accounts.device_capture import persist_captured_snapshot
        from core.storage.accounts import device_snapshots

        account_record_fixtures.seed_accounts([{"id": 8, "email": "snapshot@example.test"}])
        with account_business_transaction.record_transaction() as transaction:
            transaction.update_note(8, "before snapshot")
            with patch.object(device_snapshots, "save_snapshot", side_effect=account_business_transaction.fail_snapshot_sql):
                result = transaction.persist_captured_snapshot(8, "snapshot@example.test", {"raw_payload": {}})
            self.assertFalse(result["ok"])
            self.assertEqual("before snapshot", transaction.account_snapshot(8)["note"])
            transaction.update_note(8, "after snapshot")
        self.assertEqual("after snapshot", account_record_fixtures.snapshot_account(8)["note"])
