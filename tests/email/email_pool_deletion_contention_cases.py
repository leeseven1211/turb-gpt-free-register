"""邮箱 Contention 用例；由原测试类组合以保持公开节点身份。"""
from concurrent.futures import ThreadPoolExecutor
import os
from threading import Event
from unittest.mock import patch
from core.email.email_butler import service_facts as sync
from core.storage import records as store
from core.storage.email import local_imports
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_collection_transactions as transactions


class EmailPoolDeletionContentionCases:
    def test_pending_return_rechecks_late_usage_unknown_attempt_and_true_success(self):
        for evidence in ('usage', 'unknown_attempt', 'token'):
            with self.subTest(evidence=evidence):
                address = evidence + '@example.test'
                row = self.row(address, status='available', used_at=None)
                self.assertTrue(local_imports.delete_butler_email(address))
                self.assertEqual(sync.sync_status('email_butler', address)['state'], 'pending')
                if evidence == 'usage':
                    self.usage_report(address)
                elif evidence == 'unknown_attempt':
                    self.attempt(address)
                else:
                    other_records.create_account( {'email': address, 'access_token': 'late-fixture-at'})
                with patch('core.email.email_butler.client.return_account') as release:
                    self.assertTrue(sync.dispatch_once())
                release.assert_not_called()
                status = sync.sync_status('email_butler', address)
                self.assertEqual(status['state'], 'local_only')
                self.assertEqual(status['error_code'],
                    'registration_confirmed' if evidence == 'token' else 'registration_result_unverified')
                self.assertTrue(status['lease_retained'])
                self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'tombstone')


    def test_parent_and_derived_child_usage_are_independent(self):
        used = self.row('parent@icloud.test')
        untouched = self.row('parent+child@icloud.test', status='available', used_at=None)
        self.usage_report(used['email'])
        self.assertTrue(local_imports.delete_butler_email(used['email']))
        self.assertTrue(local_imports.delete_butler_email(untouched['email']))
        with patch.dict(os.environ, {'DELETE_TEST_KEY': 'fixture'}), patch(
                'config.runtime.read_persisted_values', return_value={}), patch(
                'core.email.email_butler.client.return_account', return_value={
                    'email': untouched['email'], 'service': 'openai', 'released': True}) as release:
            self.assertTrue(sync.dispatch_once())
        release.assert_called_once()
        self.assertEqual(release.call_args.args[0], untouched['email'])
        self.assertEqual(sync.sync_status('email_butler', used['email'])['error_code'],
            'registration_result_unverified')
        self.assertEqual(sync.sync_status('email_butler', untouched['email'])['state'], 'delivered')


    def test_delete_rechecks_success_committed_while_waiting_for_address_lock(self):
        row = self.row()
        success_ready, commit_success, delete_waiting = Event(), Event(), Event()
        original_lock = store.advisory_xact_lock

        def save_success():
            transactions.commit_account_under_address_lock(
                row['email'], success_ready, commit_success, self.assertTrue)

        def observed_lock(conn, key):
            if key == 'registered-account:' + row['email']:
                delete_waiting.set()
            return original_lock(conn, key)

        with ThreadPoolExecutor(2) as workers:
            success = workers.submit(save_success)
            try:
                self.assertTrue(success_ready.wait(5))
                with patch.object(store, 'advisory_xact_lock', side_effect=observed_lock):
                    deletion = workers.submit(local_imports.delete_butler_email, row['email'])
                    self.assertTrue(delete_waiting.wait(5))
                    commit_success.set()
                    success.result(timeout=10)
                    self.assertFalse(deletion.result(timeout=10))
            finally:
                commit_success.set()
        self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'used')
        self.assertIsNone(email_queries.email_service_sync_by_event_key(f"return:email_butler:{row['id']}"))
