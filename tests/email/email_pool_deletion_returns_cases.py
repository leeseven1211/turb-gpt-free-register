"""邮箱 Returns 用例；由原测试类组合以保持公开节点身份。"""
from datetime import datetime, timedelta, timezone
import json
import os
from unittest.mock import patch

from core.email import inventory
from core.email.email_butler import service_facts as sync
from core.storage import registration
from core.storage.email import local_imports
from tests.storage_support import other_records
from tests.storage_support import email_queries


from tests.storage_support import email_business_actions

from tests.storage_support import email_admin_reads

class EmailPoolDeletionReturnsCases:
    def test_bulk_delete_keeps_allowed_protected_missing_and_duplicate_targets_stable(self):
        allowed_id = other_records.create_outlook_mailbox( {
            'email': 'bulk-allowed@example.test', 'status': 'available', 'used_at': None,
        })
        protected_id = other_records.create_outlook_mailbox( {
            'email': 'bulk-protected@example.test', 'status': 'available', 'used_at': None,
        })
        allowed = other_records.snapshot_outlook_mailbox( allowed_id)
        protected = other_records.snapshot_outlook_mailbox( protected_id)
        other_records.create_account( {'email': protected['email'], 'access_token': 'fixture-at'})

        result = email_business_actions.delete_pool_emails('outlook', [
            allowed['email'], allowed['email'].upper(), protected['email'], 'bulk-missing@example.test',
        ])

        self.assertEqual(result['deleted'], [allowed['email']])
        self.assertEqual(
            {(item['email'], item['reason_code']) for item in result['skipped']},
            {
                (protected['email'], 'registration_confirmed'),
                ('bulk-missing@example.test', 'email_not_found'),
            },
        )
        self.assertEqual(other_records.snapshot_outlook_mailbox( allowed['id'])['status'], 'tombstone')
        self.assertEqual(other_records.snapshot_outlook_mailbox( protected['id'])['status'], 'available')


    def test_successful_rebound_original_is_protected_without_blocking_sibling(self):
        original = self.row('original+one@icloud.test')
        sibling = self.row('original+two@icloud.test')
        other_records.create_account( {'email': 'new@example.test', 'access_token': '',
            'original_email_line': original['email'] + '====fixture',
            'extra_json': json.dumps({'imported_registered': True})})
        self.assertFalse(local_imports.delete_butler_email(original['email']))
        self.assertTrue(local_imports.delete_butler_email(sibling['email']))


    def test_successful_rebound_and_historical_checkpoint_survive_cleared_tokens(self):
        for evidence in ('email_change_status', 'registration_checkpoint'):
            row = self.row(evidence + '@example.test')
            data = {'email': evidence + '-new@example.test', 'access_token': '',
                'original_email_line': row['email'] + '====fixture'}
            if evidence == 'email_change_status':
                data['email_change_status'] = 'success'
            else:
                data['extra_json'] = json.dumps({'registration_checkpoint': 'registered'})
            other_records.create_account( data)
            self.assertFalse(local_imports.delete_butler_email(row['email']))


    def test_deleted_ordinary_source_retains_marker_for_old_attempt(self):
        address = 'ordinary@example.test'
        row_id = other_records.create_generic_api_mailbox( {'email': address, 'status': 'used'})
        attempt = self.attempt(address)
        self.assertTrue(email_business_actions.delete_generic_api_email(address))
        self.assertEqual(other_records.snapshot_generic_api_mailbox( row_id)['status'], 'tombstone')
        self.assertEqual(email_business_actions.generic_api_email_pool_summary()['total'], 0)
        with self.assertRaisesRegex(ValueError, 'local_email_deleted'):
            registration.start_run(attempt)


    def test_deleted_stock_disappears_from_rows_facets_and_counts(self):
        row = self.row()
        self.assertTrue(local_imports.delete_butler_email(row['email']))
        self.assertTrue(local_imports.delete_butler_email(row['email']))
        for filters in ({}, {'source': 'all'}, {'source': 'email_butler'}, {'status': 'tombstone'}):
            result = email_admin_reads.list_pool(filters=filters)
            self.assertEqual(result['total'], 0)
            self.assertEqual(result['items'], [])
            self.assertFalse(result['facets'].get('status'))
        self.assertEqual(inventory.summary('email_butler')['total'], 0)
        with self.assertRaisesRegex(ValueError, 'local_email_deleted'):
            local_imports.set_butler_status(row['email'], status='available')


    def test_deleted_claim_cannot_resume_and_late_outcome_does_not_revive_row(self):
        row = self.row(status='available', used_at=None)
        inventory.claim('email_butler', acquisition_id='original-task', owner_kind='test', owner_id='original-task')
        self.assertTrue(local_imports.delete_butler_email(row['email']))
        with self.assertRaisesRegex(inventory.LocalEmailInventoryError, 'local_email_identity_unavailable'):
            inventory.claim('email_butler', acquisition_id='original-task', owner_kind='test', owner_id='original-task')
        inventory.record_outcome(row['email'], source='email_butler', status='used')
        self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'tombstone')
        with patch('core.email.email_butler.client.return_account') as release:
            self.assertFalse(sync.dispatch_once())
        release.assert_not_called()
        self.assertEqual(sync.sync_status('email_butler', row['email'])['error_code'],
            'registration_result_unverified')


    def test_active_cli_run_defers_then_retains_lease_after_failure(self):
        row = self.row()
        attempt = self.attempt(row['email'], checkpoint='created', remote_account_state='not_started')
        run = registration.start_run(attempt, initial_status='running')
        self.assertTrue(local_imports.delete_butler_email(row['email']))
        with patch('core.email.email_butler.client.return_account') as release:
            self.assertTrue(sync.dispatch_once())
        release.assert_not_called()
        self.assertEqual(sync.sync_status('email_butler', row['email'])['error_code'], 'registration_active')
        with self.assertRaisesRegex(ValueError, 'local_email_deleted'):
            registration.start_run(attempt)
        registration.finish_run(run['id'], status='failed')
        event = email_queries.email_service_sync_by_event_key(f"return:email_butler:{row['id']}")
        other_records.update_email_service_sync( event['id'], {'next_attempt_at': datetime.now(timezone.utc)-timedelta(seconds=1)})
        with patch('core.email.email_butler.client.return_account') as release:
            self.assertTrue(sync.dispatch_once())
        release.assert_not_called()
        status = sync.sync_status('email_butler', row['email'])
        self.assertEqual((status['state'], status['error_code']),
            ('local_only', 'registration_result_unverified'))
        self.assertTrue(status['lease_retained'])


    def test_never_claimed_available_stock_returns_only_its_original_lease(self):
        row = self.row(status='available', used_at=None)
        self.assertTrue(local_imports.delete_butler_email(row['email']))
        self.assertEqual(sync.sync_status('email_butler', row['email'])['state'], 'pending')
        with patch.dict(os.environ, {'DELETE_TEST_KEY': 'fixture'}), patch('config.runtime.read_persisted_values', return_value={}), patch(
                'core.email.email_butler.client.return_account', return_value={
                    'email': row['email'], 'service': 'openai', 'released': True}) as release:
            self.assertTrue(sync.dispatch_once())
        self.assertEqual(release.call_args.kwargs['lease_id'], 'lse_original')
        self.assertEqual(release.call_args.kwargs['acquisition_id'], 'original-import')
        self.assertEqual(release.call_args.kwargs['client_id'], 'original-client')
        self.assertEqual(sync.sync_status('email_butler', row['email'])['state'], 'delivered')


    def test_old_pending_return_without_unused_inventory_evidence_retains_lease(self):
        row = self.row(status='available', used_at=None)
        self.assertTrue(local_imports.delete_butler_email(row['email']))
        event = email_queries.email_service_sync_by_event_key(f"return:email_butler:{row['id']}")
        self.assertEqual(event['state'], 'pending')
        other_records.update_email_service_sync( event['id'], {'return_evidence': None})
        with patch('core.email.email_butler.client.return_account') as release:
            self.assertTrue(sync.dispatch_once())
        release.assert_not_called()
        retained = other_records.snapshot_email_service_sync( event['id'])
        self.assertEqual(retained['payload'], event['payload'])
        self.assertEqual((retained['state'], retained['error_code']),
            ('local_only', 'registration_result_unverified'))
        self.assertTrue(sync.sync_status('email_butler', row['email'])['lease_retained'])
