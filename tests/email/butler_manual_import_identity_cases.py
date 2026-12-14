"""邮箱 Identity 用例；由原测试类组合以保持公开节点身份。"""
from datetime import datetime, timedelta, timezone
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_import_fixtures


class ButlerManualImportIdentityCases:
    def test_expired_idempotency_window_only_recovers_by_original_external_ref(self):
        self.timeout_address = self.addresses[0]
        batch, _ = self.create(count=1)
        self.run_batch(batch)
        item = self.items(batch)[0]
        email_import_fixtures.update_import_item( item['id'],
            {'first_submitted_at': (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()})
        self.timeout_address = None
        with patch.object(self.api, 'list_leases', return_value=[self.intents[item['idempotency_key']]]) as lookup:
            self.assertEqual(self.run_batch(batch)['imported'], 1)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(lookup.call_args.kwargs['external_ref'], item['external_ref'])


    def test_expired_idempotency_without_unique_original_never_reallocates(self):
        self.timeout_address = self.addresses[0]
        batch, _ = self.create(count=1)
        self.run_batch(batch)
        item = self.items(batch)[0]
        email_import_fixtures.update_import_item( item['id'],
            {'first_submitted_at': (datetime.now(timezone.utc) - timedelta(days=8)).isoformat()})
        with patch.object(self.api, 'list_leases', return_value=[]):
            result = self.run_batch(batch)
        self.assertEqual(result['error_counts'], {'idempotency_result_expired': 1})
        self.assertTrue(result['can_retry'])
        self.assertEqual(len(self.calls), 1)


    def test_legacy_unknown_batch_only_resolves_original_address(self):
        from core.email.email_butler import lease_bindings
        batch, _ = self.create(count=1)
        row = email_import_fixtures.import_batch(batch['batch_id'])
        item = self.items(batch)[0]
        email_import_fixtures.update_import_batch( row['id'], {'api_version': 1})
        email_import_fixtures.update_import_item( item['id'],
            {'address_norm': self.addresses[0], 'status': 'unknown'})
        original = self.lease(self.addresses[0], item['acquisition_id'])
        with patch.object(lease_bindings, 'resolve', return_value={**original, 'lease_id': original['id']}) as resolve:
            self.assertEqual(self.run_batch(batch)['imported'], 1)
        self.assertEqual(resolve.call_args.args, (self.addresses[0],))
        self.assertEqual(resolve.call_args.kwargs['acquisition_id'], item['acquisition_id'])
        self.assertEqual(self.calls, [])


    def test_pasted_complete_address_only_restores_existing_long_term_lease(self):
        from core.email.email_butler import lease_bindings
        from core.storage.email import local_imports
        original = self.lease('existing@example.test', 'old-acquisition')
        with patch.object(lease_bindings, 'resolve', return_value={**original, 'lease_id': original['id']}):
            inserted, skipped = local_imports.import_resources([{'email': original['email']}], source='email_butler')
        self.assertEqual((inserted, skipped), (1, 0))
        self.assertEqual(self.calls, [])
        row = email_queries.butler_mailbox_by_email(original['email'])
        self.assertEqual(row['lease_id'], original['id'])


    def test_saved_conflicting_lease_is_revalidated_before_publishing(self):
        other_records.create_outlook_mailbox( {'email': self.addresses[0], 'status': 'available'})
        batch, _ = self.create(count=1)
        self.run_batch(batch)
        item = self.items(batch)[0]
        self.intents[item['idempotency_key']]['status'] = 'revoked'
        self.api.get_lease.reset_mock()
        result = self.run_batch(batch)
        self.assertEqual(result['unknown'], 1)
        self.assertEqual(result['imported'], 0)
        self.api.get_lease.assert_called_once_with(item['lease']['id'],
            api_base='https://original.example/v2', api_key='fixture-secret')
        self.assertEqual(len(self.calls), 1)


    def test_legacy_merged_read_binding_cannot_gain_release_permission_during_import(self):
        from core.email.email_butler import lease_bindings
        batch, _ = self.create(count=1)
        row = email_import_fixtures.import_batch(batch['batch_id'])
        item = self.items(batch)[0]
        address = self.addresses[0]
        email_import_fixtures.update_import_batch( row['id'], {'api_version': 1})
        email_import_fixtures.update_import_item( item['id'],
            {'address_norm': address, 'status': 'unknown'})
        merged = self.lease(address, 'merged-read-binding')
        with patch.object(self.api, 'list_leases', return_value=[merged]), \
                patch.object(self.api, 'get_lease', return_value=merged):
            self.assertEqual(self.run_batch(batch)['imported'], 1)
            binding = email_queries.all_butler_lease_bindings()[0]
            self.assertFalse(binding['original_ref_verified'])
            self.assertNotIn(item['acquisition_id'], binding['verified_acquisition_refs'])
            pool = email_queries.butler_mailbox_by_email(address)
            self.assertFalse(pool['butler_handoff']['original_ref_verified'])
            with self.assertRaises(self.api.ButlerV2Error) as error:
                lease_bindings.resolve(address, api_base='https://original.example/v2', api_key='fixture-secret',
                    acquisition_id=item['acquisition_id'], lease_id=merged['id'], for_release=True)
            self.assertEqual(error.exception.error_code, 'lease_original_mapping_required')
        self.assertEqual(self.calls, [])


    def test_pasted_read_only_binding_does_not_fabricate_a_verified_acquisition(self):
        from core.email.email_butler import lease_bindings
        from core.storage.email import local_imports
        original = {**self.lease('existing-read@example.test', 'merged-read-binding'),
            'lease_id': 'lse_existing_read', 'acquisition_id': '', 'original_ref_verified': False,
            'verified_acquisition_refs': []}
        with patch.object(lease_bindings, 'resolve', return_value=original):
            inserted, _ = local_imports.import_resources([{'email': original['email']}], source='email_butler')
        self.assertEqual(inserted, 1)
        pool = email_queries.butler_mailbox_by_email(original['email'])
        self.assertFalse(pool['butler_handoff']['original_ref_verified'])
        self.assertEqual(pool['butler_handoff']['verified_acquisition_refs'], [])


    def test_worker_can_finish_with_one_business_database_connection(self):
        from core.storage import postgres
        postgres.close_pools()
        try:
            with patch.dict(os.environ, {'TURB_DB_POOL_MAX': '1'}):
                batch, _ = self.create()
                self.assertEqual(self.run_batch(batch)['imported'], 2)
        finally:
            postgres.close_pools()


    def test_parallel_remote_wait_does_not_exhaust_a_small_business_pool(self):
        from core.storage import postgres
        postgres.close_pools()
        self.addresses = [f'parent+small{index}@icloud.com' for index in range(6)]
        two_started, release = threading.Event(), threading.Event()
        monitor = threading.Lock()
        active = peak = 0
        original = self.remote
        def held_remote(**kwargs):
            nonlocal active, peak
            with monitor:
                active += 1
                peak = max(peak, active)
                if active >= 2:
                    two_started.set()
            try:
                release.wait(5)
                return original(**kwargs)
            finally:
                with monitor:
                    active -= 1
        try:
            with patch.dict(os.environ, {'TURB_DB_POOL_MAX': '2'}):
                batch, _ = self.create(count=6)
                with patch.object(self.api, 'create_lease', side_effect=held_remote), ThreadPoolExecutor(max_workers=1) as pool:
                    worker = pool.submit(self.service._run_batch, batch['batch_id'])
                    try:
                        self.assertTrue(two_started.wait(3))
                    finally:
                        release.set()
                        worker.result(15)
                self.assertEqual(self.service.get(batch['batch_id'])['imported'], 6)
                self.assertGreaterEqual(peak, 2)
                self.assertLessEqual(peak, 4)
        finally:
            postgres.close_pools()
