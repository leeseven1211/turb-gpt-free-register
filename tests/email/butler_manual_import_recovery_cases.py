"""邮箱 Recovery 用例；由原测试类组合以保持公开节点身份。"""
from datetime import datetime, timedelta, timezone
import time
import uuid
from unittest.mock import patch
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_import_fixtures


class ButlerManualImportRecoveryCases:
    def test_profile_no_longer_requires_final_mailbox(self):
        batch, _ = self.create()
        saved = email_import_fixtures.import_batch(batch['batch_id'])
        profile = other_records.snapshot_email_inbox_profile( saved['profile_id'])
        self.assertEqual(profile['api_version'], 2)
        self.assertEqual(profile['inbox_locator']['api_base'], 'https://original.example/v2')
        self.assertNotIn('mailbox_email', profile['inbox_locator'])


    def test_owner_claim_store_outage_retries_same_batch(self):
        from psycopg import OperationalError
        batch, _ = self.create()
        original = self.service._claim_batch_owner
        def claim(value):
            if not getattr(claim, 'called', False):
                claim.called = True
                raise OperationalError('fixture')
            return original(value)
        with patch.object(self.service, '_claim_batch_owner', side_effect=claim):
            self.assertEqual(self.run_batch(batch)['imported'], 2)
        self.assertEqual(len(self.intents), 2)


    def test_errors_are_classified_without_exposing_addresses(self):
        self.timeout_address, self.reject_address = self.addresses
        batch, _ = self.create()
        result = self.run_batch(batch)
        self.assertEqual((result['unknown'], result['failed']), (1, 1))
        self.assertEqual(result['error_counts'], {'request_timeout': 1, 'permission_denied': 1})
        self.assertNotIn('@', str(result['error_counts']))


    def test_startup_marks_interrupted_batch_and_keeps_original_intents(self):
        batch, _ = self.create()
        before = [r['idempotency_key'] for r in self.items(batch)]
        # A durable request waiting for a Worker is not an interrupted execution.
        self.assertEqual(self.service.reconcile_interrupted(), 0)
        claimed = self.service._claim_batch_owner(batch['batch_id'])
        self.assertIsNotNone(claimed)
        self.assertFalse(self.service.store.batch(batch['batch_id'])['dispatch_requested'])
        # Simulate that coordinator exiting before any remote allocation.
        with patch.object(self.service.concurrency, 'owner_liveness', return_value='exited'):
            self.assertEqual(self.service.reconcile_interrupted(), 1)
        self.assertEqual(self.service.get(batch['batch_id'])['status'], 'partial')
        self.assertEqual(self.calls, [])
        self.assertEqual(self.run_batch(batch)['imported'], 2)
        self.assertEqual(before, [r['idempotency_key'] for r in self.items(batch)])


    def test_startup_completes_imports_committed_before_summary(self):
        from core.operations import concurrency

        batch, _ = self.create()
        self.run_batch(batch)
        # This five-second fixture closure budget joins the original worker's
        # heartbeat and deferred legacy releases before simulating a restart.
        self.assertTrue(concurrency.stop_release_runtime(time.monotonic() + 5),
                        concurrency.release_runtime_status())
        self.assertEqual(concurrency.active_execution_keys(
            prefix=f"butler-import:{batch['batch_id']}:",
        ), set())
        row = email_import_fixtures.import_batch(batch['batch_id'])
        email_import_fixtures.update_import_batch( row['id'], {'status': 'running'})
        self.assertEqual(self.service.reconcile_interrupted(), 1)
        self.assertEqual(self.service.get(batch['batch_id'])['status'], 'completed')
        self.assertEqual(len(self.calls), 2)


    def test_batch_classifies_storage_and_policy_failures(self):
        from psycopg import OperationalError
        self.assertEqual(self.service._batch_error_code(OperationalError('fixture')), 'import_storage_unavailable')
        self.assertEqual(self.service._batch_error_code(ValueError('fixed_route_unavailable')), 'fixed_route_unavailable')
        self.assertEqual(self.service._batch_error_code(RuntimeError('fixture')), 'import_internal_error')


    def test_client_change_blocks_original_batch_without_allocating(self):
        batch, _ = self.create()
        self.me['client_id'] = 'replacement-client'
        result = self.run_batch(batch)
        self.assertEqual(result['error_code'], 'handoff_contract_unsupported')
        self.assertTrue(result['can_retry'])
        self.assertEqual(self.calls, [])


    def test_startup_does_not_pause_active_worker(self):
        batch, _ = self.create()
        owner = self.service._claim_batch_owner(batch['batch_id'])
        try:
            self.assertEqual(self.service.reconcile_interrupted(), 0)
            self.assertEqual(self.service.get(batch['batch_id'])['status'], 'running')
        finally:
            self.service._release_batch_owner(owner)


    def test_expired_or_empty_preview_does_not_save_profile_or_batch(self):
        snapshot = self.preview()
        row = email_import_fixtures.import_preview(snapshot['preview_token'])
        email_import_fixtures.update_import_preview( row['id'], {'expires_at': datetime.now(timezone.utc) - timedelta(seconds=1)})
        with self.assertRaisesRegex(ValueError, 'import_preview_expired'):
            self.service.create({'request_id': str(uuid.uuid4()), 'preview_token': snapshot['preview_token']})
        self.addresses = []
        with self.assertRaisesRegex(ValueError, 'import_preview_empty'):
            self.create()
        self.assertEqual(email_queries.count_email_inbox_profiles(), 0)


    def test_preview_requires_openai_and_long_term_permissions(self):
        for field, value in [('allowed_services', ['grok']), ('permissions', ['leases.create']),
                             ('permissions', ['leases.create', 'leases.long_term', 'codes.read']),
                             ('permissions', ['leases.create', 'leases.long_term', 'leases.read'])]:
            original = self.me[field]
            self.me[field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'handoff_contract_unsupported'):
                self.preview()
            self.me[field] = original
        self.assertEqual(self.calls, [])


    def test_repeated_local_conflict_reuses_saved_lease_without_another_post(self):
        other_records.create_outlook_mailbox( {'email': self.addresses[0], 'status': 'available'})
        batch, _ = self.create()
        self.run_batch(batch)
        self.assertEqual(len(self.calls), 2)
        result = self.run_batch(batch)
        self.assertEqual((result['unknown'], result['imported']), (1, 1))
        self.assertEqual(len(self.calls), 2)


    def test_late_rejection_cannot_erase_prior_unknown_result(self):
        self.timeout_address = self.addresses[0]
        batch, _ = self.create()
        self.run_batch(batch)
        self.timeout_address, self.reject_address = None, self.addresses[0]
        result = self.run_batch(batch)
        self.assertEqual((result['unknown'], result['failed']), (1, 0))


    def test_definitive_rejection_is_terminal_without_replacement(self):
        self.reject_address = self.addresses[0]
        batch, _ = self.create()
        result = self.run_batch(batch)
        self.assertEqual((result['imported'], result['failed']), (1, 1))
        self.assertFalse(result['can_retry'])
        self.assertEqual(len(self.intents), 2)


    def test_all_providers_publish_eligible_v2_inventory(self):
        from core.email import inventory
        for index, provider in enumerate(('icloud_hme', 'outlook_graph', 'cloudflare', 'mailcom')):
            self.addresses = [f'provider{index}@example.test']
            self.intents = {}
            snapshot = self.preview(count=1, provider=provider)
            batch = self.service.create({'request_id': str(uuid.uuid4()), 'preview_token': snapshot['preview_token']})
            self.assertEqual(self.run_batch(batch)['imported'], 1)
        self.assertEqual(inventory.summary('email_butler')['available'], 4)
