"""邮箱 Protection 用例；由原测试类组合以保持公开节点身份。"""
import json
from unittest.mock import patch

from core.email.email_butler import service_facts as sync
from core.storage.email import local_imports
from tests.storage_support import other_records


from tests.storage_support import email_business_actions

class EmailPoolDeletionProtectionCases:
    def test_existing_candidate_account_keeps_local_inventory_protected(self):
        for status in ('used', 'failed', 'request_unknown', 'reserved', 'running'):
            with self.subTest(status=status):
                address = status + '@example.test'
                row = self.row(address, status=status)
                account_id = other_records.create_account( {'email': address, 'password': 'fixture',
                    'refresh_token': 'outlook-mailbox-refresh-token', 'email_source': 'outlook'})
                other_records.update_butler_mailbox( row['id'], {'registered_account_id': account_id})
                self.attempt(address)
                self.assertFalse(local_imports.delete_butler_email(address))
                self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], status)
                self.assertIsNotNone(other_records.snapshot_account( account_id))


    def test_existing_success_protects_delete_and_historical_success_retains_lease(self):
        for evidence in ('token', 'imported', 'local_token', 'local_persisted', 'historical_event'):
            with self.subTest(evidence=evidence):
                address = evidence + '@example.test'
                row = self.row(address, status='failed')
                if evidence == 'token':
                    other_records.create_account( {'email': address, 'access_token': 'fixture-at'})
                elif evidence == 'imported':
                    other_records.create_account( {'email': address,
                        'extra_json': json.dumps({'imported_registered': True})})
                elif evidence in {'local_token', 'local_persisted'}:
                    self.attempt(address, checkpoint='failed', local_account_state=(
                        'token_obtained' if evidence == 'local_token' else 'persisted'))
                else:
                    attempt = self.attempt(address, checkpoint='failed')
                    self.persisted_event(attempt, address)
                if evidence in {'token', 'imported'}:
                    self.assertFalse(local_imports.delete_butler_email(address))
                    self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'failed')
                    continue
                with patch('core.email.email_butler.client.return_account') as release:
                    self.assertTrue(local_imports.delete_butler_email(address))
                    self.assertFalse(sync.dispatch_once())
                release.assert_not_called()
                self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'tombstone')
                status = sync.sync_status('email_butler', address)
                self.assertEqual((status['state'], status['error_code']),
                    ('local_only', 'registration_confirmed'))
                self.assertTrue(status['lease_retained'])


    def test_usage_or_remote_only_history_allows_local_delete_without_releasing_lease(self):
        for evidence in ('usage_delivered', 'usage_local_only', 'remote_confirmed', 'account_confirmed'):
            with self.subTest(evidence=evidence):
                address = evidence + '@example.test'
                row = self.row(address)
                report = None
                if evidence.startswith('usage_'):
                    report_id = self.usage_report(address, state=evidence.removeprefix('usage_'))
                    report = other_records.snapshot_email_usage_report( report_id)
                elif evidence == 'remote_confirmed':
                    self.attempt(address, checkpoint='failed', remote_account_state='confirmed')
                else:
                    self.attempt(address, checkpoint='account_confirmed', remote_account_state='not_started')
                with patch('core.email.email_butler.client.return_account') as release:
                    self.assertTrue(local_imports.delete_butler_email(address))
                    self.assertFalse(sync.dispatch_once())
                release.assert_not_called()
                self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'tombstone')
                status = sync.sync_status('email_butler', address)
                self.assertEqual((status['state'], status['error_code']),
                    ('local_only', 'registration_result_unverified'))
                self.assertTrue(status['lease_retained'])
                if report is not None:
                    self.assertEqual(other_records.snapshot_email_usage_report( report['id']), report)


    def test_used_unknown_and_placeholder_history_never_releases_lease(self):
        for evidence in ('used_without_history', 'request_unknown', 'candidate_account', 'failed_attempt'):
            with self.subTest(evidence=evidence):
                address = evidence + '@example.test'
                row = self.row(address, status='request_unknown' if evidence == 'request_unknown' else 'used')
                if evidence == 'candidate_account':
                    account_id = other_records.create_account( {'email': address, 'password': 'fixture'})
                    other_records.update_butler_mailbox( row['id'], {'registered_account_id': account_id})
                elif evidence == 'failed_attempt':
                    self.attempt(address, checkpoint='failed', remote_account_state='not_started')
                if evidence == 'candidate_account':
                    self.assertFalse(local_imports.delete_butler_email(address))
                    self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'used')
                    continue
                with patch('core.email.email_butler.client.return_account') as release:
                    self.assertTrue(local_imports.delete_butler_email(address))
                    self.assertFalse(sync.dispatch_once())
                release.assert_not_called()
                self.assertEqual(sync.sync_status('email_butler', address)['error_code'],
                    'registration_result_unverified')


    def test_restored_available_stock_with_history_does_not_release_lease(self):
        """人为恢复 available 并清空 used_at，不能抹掉其他表中的使用历史。"""
        for evidence in ('usage_ok', 'usage_provider_error', 'candidate_account', 'job',
                         'attempt', 'otp_request', 'local_claim', 'batch_claim',
                         'legacy_claim_intent', 'legacy_claim_intent_empty_address', 'duplicate'):
            with self.subTest(evidence=evidence):
                address = evidence + '@example.test'
                row = self.row(address, status='available', used_at=None)
                if evidence.startswith('usage_'):
                    self.usage_report(address, result=evidence.removeprefix('usage_'))
                elif evidence == 'candidate_account':
                    other_records.create_account( {'email': address, 'password': 'fixture'})
                elif evidence == 'job':
                    other_records.create_registration_job( {'email': address, 'status': 'failed'})
                elif evidence == 'attempt':
                    self.attempt(address, checkpoint='failed', remote_account_state='not_started')
                elif evidence == 'otp_request':
                    other_records.create_email_otp_request( {
                        'address_key': address, 'owner_kind': 'test', 'owner_id': address,
                        'challenge_id': 'historical-challenge', 'send_generation': 1,
                        'requested_at': '2026-11-01T00:00:00', 'send_state': 'sent',
                        'state': 'expired', 'submission_state': 'result_unknown',
                        'execution_token': 'fixture-execution', 'fence': 1,
                        'lease_expires_at': '2026-11-01T00:01:00',
                    })
                elif evidence == 'local_claim':
                    other_records.create_local_email_claim( {
                        'acquisition_id': address, 'owner_kind': 'test', 'owner_id': address,
                        'source': 'email_butler', 'pool_id': row['id'],
                        'address_norm': address, 'status': 'failed',
                    })
                elif evidence == 'batch_claim':
                    other_records.create_registration_batch_email_claim( {
                        'claim_key': address, 'batch_id': 'historical-batch', 'email': address,
                        'email_source': 'email_butler', 'claimed_at': '2026-11-01T00:00:00',
                    })
                elif evidence.startswith('legacy_claim_intent'):
                    other_records.create_butler_claim_intent( {
                        'acquisition_id': address, 'owner_kind': 'test', 'owner_id': address,
                        'status': 'claimed', 'address_norm': (
                            '' if evidence.endswith('_empty_address') else address),
                        'api_base': 'https://fixture.test/v2', 'credential_ref': 'DELETE_TEST_KEY',
                        'mailbox': {'email': address},
                    })
                else:
                    other_records.create_generic_api_mailbox( {
                        'email': address, 'status': 'available', 'used_at': None,
                    })
                if evidence == 'candidate_account':
                    self.assertFalse(local_imports.delete_butler_email(address))
                    self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'available')
                    continue
                with patch('core.email.email_butler.client.return_account') as release:
                    self.assertTrue(local_imports.delete_butler_email(address))
                    self.assertFalse(sync.dispatch_once())
                release.assert_not_called()
                self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'tombstone')
                status = sync.sync_status('email_butler', address)
                self.assertEqual((status['state'], status['error_code']),
                    ('local_only', 'registration_result_unverified'))
                self.assertTrue(status['lease_retained'])


    def test_deleted_account_allows_local_delete_while_retaining_its_lease(self):
        row = self.row()
        account_id = other_records.create_account( {'email': row['email'], 'access_token': 'fixture-at'})
        attempt = self.attempt(row['email'], checkpoint='failed')
        self.persisted_event(attempt, row['email'])
        self.assertTrue(email_business_actions.delete_account(acc_id=account_id))
        self.assertIsNone(other_records.snapshot_account( account_id))
        with patch('core.email.email_butler.client.return_account') as release:
            self.assertTrue(local_imports.delete_butler_email(row['email']))
            self.assertFalse(sync.dispatch_once())
        release.assert_not_called()
        self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'tombstone')
        status = sync.sync_status('email_butler', row['email'])
        self.assertEqual((status['state'], status['error_code']),
            ('local_only', 'registration_confirmed'))
        self.assertTrue(status['lease_retained'])


    def test_other_source_direct_delete_cannot_bypass_confirmed_success(self):
        row_id = other_records.create_generic_api_mailbox( {'email': 'success@example.test', 'status': 'failed'})
        other_records.create_account( {'email': 'success@example.test', 'access_token': 'fixture'})
        self.assertFalse(email_business_actions.delete_generic_api_email('success@example.test'))
        self.assertIsNotNone(other_records.snapshot_generic_api_mailbox( row_id))
