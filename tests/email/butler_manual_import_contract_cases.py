"""邮箱 Contract 用例；由原测试类组合以保持公开节点身份。"""
import uuid
from unittest.mock import patch
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_collection_transactions as transactions, email_import_fixtures


class ButlerManualImportContractCases:
    def test_preview_is_read_only_and_does_not_claim_or_disclose_addresses(self):
        other_records.create_outlook_mailbox( {'email': self.addresses[0], 'status': 'available'})
        result = self.preview()
        self.assertEqual((result['available'], result['selected']), (2, 2))
        self.assertEqual(result['items'], [])
        self.assertEqual(self.calls, [])
        self.assertEqual(email_queries.count_email_inbox_profiles(), 0)
        self.assertEqual(email_queries.count_butler_mailboxs(), 0)
        self.assertNotIn('availability_buckets', result)
        self.assertNotIn('resource_total', result)


    def test_preview_explains_history_limits_without_claiming_inventory(self):
        remote = {'service': 'openai', 'available': 0, 'resource_total': 57,
            'availability_buckets': {'history_blocked': 57, 'available': 0},
            'email': 'private@example.test', 'api_key': 'private-key'}
        with patch.object(self.api, 'availability', return_value=remote):
            result = self.preview()
        self.assertEqual((result['available'], result['selected']), (0, 0))
        self.assertEqual(result['resource_total'], 57)
        self.assertEqual(result['availability_buckets'], {'history_blocked': 57, 'available': 0})
        self.assertNotIn('email', result)
        self.assertNotIn('api_key', result)
        self.assertEqual(self.calls, [])
        self.assertEqual(email_queries.count_butler_mailboxs(), 0)


    def test_preview_only_discloses_valid_whitelisted_diagnostic_counts(self):
        for invalid_total in (-1, True, 2.5, 'private@example.test', None):
            with self.subTest(total=invalid_total):
                remote = {'service': 'openai', 'available': 2, 'resource_total': invalid_total,
                    'availability_buckets': {'source_unavailable': -1, 'active_same_service': True,
                        'other_service_exclusive': 1.5, 'history_blocked': 'private-key',
                        'cooldown': 0, 'available': 2, 'private@example.test': 99}}
                with patch.object(self.api, 'availability', return_value=remote):
                    result = self.preview()
                self.assertNotIn('resource_total', result)
                self.assertEqual(result['availability_buckets'], {'cooldown': 0, 'available': 2})
                self.assertEqual((result['available'], result['selected']), (2, 2))


    def test_preview_accepts_unlimited_requested_count_without_snapshotting_addresses(self):
        self.addresses = [f'parent+large{index}@icloud.com' for index in range(5001)]
        result = self.preview(count=10000)
        self.assertEqual((result['count'], result['selected'], result['available']), (10000, 5001, 5001))
        snapshot = email_import_fixtures.import_preview(result['preview_token'])
        self.assertEqual(snapshot['candidates'], [])
        self.assertEqual(snapshot['api_version'], 2)
        self.assertIsNone(self.service.options()['max_count'])


    def test_create_freezes_slots_and_request_replay_does_not_allocate_again(self):
        batch, request = self.create()
        frozen = self.items(batch)
        self.assertEqual([row['address_norm'] for row in frozen], ['', ''])
        self.assertTrue(all(row['idempotency_key'] == row['external_ref'] == row['acquisition_id'] for row in frozen))
        self.assertEqual(self.service.create(request)['batch_id'], batch['batch_id'])
        with self.assertRaisesRegex(ValueError, 'import_request_conflict'):
            self.service.create({**request, 'preview_token': self.preview()['preview_token']})
        self.assertEqual(self.calls, [])


    def test_success_imports_fixed_long_term_inventory_and_binding(self):
        batch, _ = self.create()
        result = self.run_batch(batch)
        self.assertEqual((result['imported'], result['status']), (2, 'completed'))
        self.assertEqual(email_queries.count_butler_lease_bindings(), 2)
        self.assertEqual(email_queries.count_butler_claim_intents(), 0)
        for item in self.items(batch):
            row = other_records.snapshot_butler_mailbox( item['pool_id'])
            self.assertEqual(row['butler_handoff']['version'], 2)
            self.assertEqual(row['butler_handoff']['lease_id'], item['lease']['id'])
            self.assertFalse(row['service_fact_permanent'])
            self.assertIn('openai', row['service_tags'])


    def test_import_over_api_batch_size_uses_bounded_stable_individual_intents(self):
        self.addresses = [f'parent+large{index}@icloud.com' for index in range(201)]
        batch, _ = self.create(count=201)
        result = self.run_batch(batch)
        self.assertEqual(result['imported'], 201)
        self.assertEqual(len({call['idempotency_key'] for call in self.calls}), 201)
        self.assertTrue(all(call['ttl_seconds'] is None and call['service'] == 'openai' for call in self.calls))


    def test_timeout_preserves_original_slots_and_retry_does_not_replace(self):
        self.timeout_address = self.addresses[0]
        batch, _ = self.create()
        before = [(r['id'], r['idempotency_key']) for r in self.items(batch)]
        result = self.run_batch(batch)
        self.assertEqual((result['imported'], result['unknown']), (1, 1))
        self.timeout_address = None
        self.assertEqual(self.run_batch(batch)['imported'], 2)
        self.assertEqual(before, [(r['id'], r['idempotency_key']) for r in self.items(batch)])
        self.assertEqual(len(self.intents), 2)


    def test_remote_wait_does_not_hold_a_business_database_connection(self):
        original = self.remote
        def check(**kwargs):
            self.assertIsNotNone(transactions.probe_connection())
            return original(**kwargs)
        batch, _ = self.create()
        with patch.object(self.api, 'create_lease', side_effect=check):
            self.assertEqual(self.run_batch(batch)['imported'], 2)


    def test_retry_uses_original_route_and_key_after_global_config_changes(self):
        from config import email as config
        self.timeout_address = self.addresses[0]
        batch, _ = self.create()
        self.run_batch(batch)
        self.timeout_address = None
        with patch.multiple(config, EMAIL_BUTLER_API_BASE='https://replacement.example/v2', EMAIL_BUTLER_API_KEY='replacement'):
            self.assertEqual(self.run_batch(batch)['imported'], 2)
        self.assertTrue(all(call['api_base'] == 'https://original.example/v2' and call['api_key'] == 'fixture-secret' for call in self.calls))


    def test_receipt_identity_change_stays_unknown_and_never_publishes_stock(self):
        self.wrong_identity = True
        batch, _ = self.create()
        result = self.run_batch(batch)
        self.assertEqual(result['unknown'], 2)
        self.assertIn('handoff_identity_mismatch', result['error_counts'])
        self.assertEqual(email_queries.count_butler_mailboxs(), 0)


    def test_get_does_not_restart_interrupted_submissions_and_retry_recovers(self):
        self.timeout_address = self.addresses[0]
        batch, _ = self.create()
        self.run_batch(batch)
        count = len(self.calls)
        self.service.get(batch['batch_id'])
        self.assertEqual(len(self.calls), count)
        self.timeout_address = None
        self.service.retry(batch['batch_id'])
        self.service._launch.assert_called_with(batch['batch_id'])
        self.assertEqual(self.run_batch(batch)['imported'], 2)


    def test_remote_local_conflict_keeps_original_lease_and_never_releases(self):
        other_records.create_outlook_mailbox( {'email': self.addresses[0], 'status': 'available'})
        batch, _ = self.create()
        with patch.object(self.api, 'release') as release:
            result = self.run_batch(batch)
        self.assertEqual((result['imported'], result['unknown']), (1, 1))
        self.assertEqual(result['error_counts']['local_email_conflict'], 1)
        self.assertEqual(email_queries.count_butler_lease_bindings(), 2)
        release.assert_not_called()


    def test_create_rejects_changed_connection_since_preview(self):
        from config import email as config
        snapshot = self.preview()
        with patch.object(config, 'EMAIL_BUTLER_API_KEY', 'changed'):
            with self.assertRaisesRegex(ValueError, 'import_snapshot_conflict'):
                self.service.create({'request_id': str(uuid.uuid4()), 'preview_token': snapshot['preview_token']})
        self.assertEqual(email_queries.count_butler_import_batches(), 0)


    def test_invalid_count_provider_and_unsupported_filters_never_call_remote(self):
        for count in (0, -1, True, '2', 1.5):
            with self.subTest(count=count), self.assertRaisesRegex(ValueError, 'invalid_import_count'):
                self.preview(count)
        for changes in ({'provider': 'unknown'}, {'identity_type': 'primary'}, {'domain': 'icloud.com'}, {'group': 'private'}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                self.preview(**changes)
        self.api.me.assert_not_called()
