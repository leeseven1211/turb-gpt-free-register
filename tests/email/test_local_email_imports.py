from __future__ import annotations

import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from threading import Event, current_thread
import tempfile
import unittest
from unittest.mock import patch

from core.storage import admin_repository
from core import db
from core.storage import records as record_store
from tests.support_pg import PostgresTestCase
from tests.storage_support import email_inventory_fixtures
from webui.app import create_app
from webui.routes.email_pool import _parse_email_pool_import
from tests.email.local_email_imports_concurrency_cases import LocalEmailImportsConcurrencyCases
from tests.storage_support import other_records
from tests.storage_support import email_queries


class LocalEmailImportParsingTests(unittest.TestCase):
    def test_butler_text_import_keeps_complete_addresses_from_all_providers(self):
        parsed = _parse_email_pool_import(
            'Parent@icloud.com\nparent+tag@icloud.com\nuser@outlook.com\na@@icloud.com\n',
            'email_butler',
        )
        self.assertEqual(parsed['records'], [{'email': 'parent@icloud.com'}, {'email': 'parent+tag@icloud.com'},
                                              {'email': 'user@outlook.com'}])
        self.assertEqual(len(parsed['errors']), 1)


class LocalEmailImportsTests(LocalEmailImportsConcurrencyCases, PostgresTestCase):
    def setUp(self):
        record_store.reset_ready()
        record_store.init()
        self.client = create_app(auth_code='test-auth').test_client()
        self.headers = {'X-Auth-Code': 'test-auth'}
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.env_patch = patch('config.env_loader._ENV_PATH', Path(self.directory.name) / '.env')
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.config_patch = patch.multiple('config.email', EMAIL_BUTLER_API_BASE='https://butler.example.test/v2',
            EMAIL_BUTLER_API_KEY='test-fixed-key', ICLOUD_HME_FORWARD_IMAP_EMAIL='forward@example.test')
        self.config_patch.start()
        self.env_values_patch = patch.dict(os.environ)
        self.env_values_patch.start()
        self.addCleanup(self.env_values_patch.stop)
        self.secret_patch = patch('core.email.derivation._save_profile_secret', side_effect=lambda k, v: os.environ.__setitem__(k, v))
        self.secret_patch.start()
        self.addCleanup(self.secret_patch.stop)
        self.consumer_patch = patch('core.email.email_butler.inventory_handoff._consumer_instance', return_value='test-instance')
        self.consumer_patch.start()
        self.addCleanup(self.consumer_patch.stop)
        self.addCleanup(self.config_patch.stop)
        self.handoff_patch = patch('core.email.email_butler.inventory_handoff.handoff_for_import',
            side_effect=lambda email, profile, **kwargs: {
                'version': 2, 'state': 'issued', 'owner_kind': 'local_inventory', 'service': 'openai',
                'owner_id': 'test-instance', 'client_id': 'test-client', 'provider': 'icloud_hme',
                'acquisition_id': 'test-handoff:' + email, 'lease_id': 'lse_' + email.replace('@', '_'),
                'email': email, 'expires_at': None,
            })
        self.handoff_patch.start()
        self.addCleanup(self.handoff_patch.stop)

    def post(self, endpoint, body):
        return self.client.post(endpoint, json=body, headers=self.headers)

    def post_bulk(self, endpoint, body):
        """验收请求受理和真实块写入；通用 Worker 的持久回执由专属测试覆盖。"""
        from core.storage.email import bulk_mutations
        commands = []
        def accept(operation, targets, parameters, **kwargs):
            commands.append((operation, targets, parameters))
            return {'accepted': True, 'task_id': 1, 'run_id': 1}
        with patch('core.operations.bulk_mutation_worker.submit_bulk_mutation', side_effect=accept):
            response = self.post(endpoint, body)
        results = ()
        for operation, targets, parameters in commands:
            results = email_inventory_fixtures.apply_pool_mutation(operation, targets, parameters)
        return response, results

    def test_unconfirmed_butler_handoff_cannot_become_available_local_stock(self):
        with patch('core.email.email_butler.inventory_handoff.handoff_for_import',
                   side_effect=ValueError('handoff_unconfirmed: 请重试同一地址')):
            response = self.post('/api/outlook/import', {'source': 'email_butler', 'text': 'new@icloud.com'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(email_queries.count_butler_mailboxs(), 0)
        self.assertEqual(email_queries.count_local_email_claims(), 0)

    def test_import_pins_connection_lists_safely_and_duplicate_does_not_change_route(self):
        response = self.post('/api/outlook/import', {'source': 'email_butler', 'text': 'new+tag@icloud.com'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()['inserted'], 1)
        row = email_queries.butler_mailbox_by_email('new+tag@icloud.com')
        from core.storage.email.address_allocations import get_inbox_profile
        original_profile = get_inbox_profile(row['inbox_profile_id'])
        self.assertEqual(row['status'], 'available')
        self.assertEqual(row['provider'], 'icloud_hme')
        self.assertEqual(original_profile['connector'], 'forward_butler')
        self.assertEqual(original_profile['inbox_locator'], {'api_base': 'https://butler.example.test/v2', 'api_version': 2})
        self.assertNotIn('test-fixed-key', str(row))
        from core.email import inventory as local_email_inventory
        local_email_inventory.claim('email_butler', owner_kind='test', owner_id='list-redaction',
                                    acquisition_id='list-redaction')
        other_records.update_butler_mailbox( row['id'], {'status': 'request_unknown'})
        with patch('config.email.EMAIL_BUTLER_API_KEY', 'different-key'):
            repeated = self.post('/api/outlook/import', {'source': 'email_butler', 'text': row['email']})
        self.assertEqual(repeated.get_json()['inserted'], 0)
        self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['status'], 'request_unknown')
        self.assertEqual(other_records.snapshot_butler_mailbox( row['id'])['inbox_profile_id'], row['inbox_profile_id'])
        listing = self.client.get('/api/outlook?source=email_butler&paged=1', headers=self.headers)
        self.assertEqual(listing.status_code, 200)
        item = listing.get_json()['items'][0]
        self.assertEqual(item['source'], 'email_butler')
        for name in ('credential_ref', 'inbox_profile_id', 'inbox_locator', 'api_base', 'api_key',
                     'local_inbox_profile_id', 'local_acquisition_id', 'local_owner_kind', 'local_owner_id', 'butler_handoff'):
            self.assertNotIn(name, item)

    def test_cross_source_used_registered_and_unknown_are_skipped_by_all_importers(self):
        other_records.create_outlook_mailbox( {'email': 'used@icloud.com', 'status': 'used'})
        other_records.create_generic_api_mailbox( {'email': 'unknown@icloud.com', 'status': 'request_unknown'})
        other_records.create_account( {'email': 'registered@icloud.com', 'email_source': 'generic_api'})
        text = 'used@icloud.com\nunknown@icloud.com\nregistered@icloud.com\nfresh@icloud.com'
        preview = self.post('/api/outlook/import-preview', {'source': 'email_butler', 'text': text}).get_json()
        self.assertEqual(preview['existing'], 3)
        self.assertEqual(preview['new'], 1)
        imported = self.post('/api/outlook/import', {'source': 'email_butler', 'text': text}).get_json()
        self.assertEqual((imported['inserted'], imported['skipped']), (1, 3))
        self.assertEqual(db.import_outlook_accounts([{'email': 'unknown@icloud.com', 'password': 'p', 'client_id': 'c', 'refresh_token': 'r'}]), (0, 1))
        self.assertEqual(db.import_generic_api_emails([{'email': 'used@icloud.com', 'code_url': 'https://code.example.test'}]), (0, 1))
        self.assertEqual(db.import_generic_api_emails([{'email': 'registered@icloud.com', 'code_url': 'https://code.example.test'}]), (0, 1))

    def test_missing_fixed_api_key_fails_without_importing(self):
        with patch('config.email.EMAIL_BUTLER_API_KEY', ''):
            response = self.post('/api/outlook/import', {'source': 'email_butler', 'text': 'new@icloud.com'})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(email_queries.count_butler_mailboxs(), 0)

    def test_butler_unknown_can_be_deleted_without_losing_original_claim(self):
        from core.email import inventory as local_email_inventory

        self.assertEqual(self.post('/api/outlook/import', {'source': 'email_butler', 'text': 'kept@icloud.com'}).status_code, 200)
        row = email_queries.butler_mailbox_by_email('kept@icloud.com')
        local_email_inventory.claim('email_butler', owner_kind='test', owner_id='manual-reset',
                                    acquisition_id='manual-reset')
        claim = email_queries.local_email_claim_by_address_norm(row['email'])
        other_records.update_butler_mailbox( row['id'], {
            'status': 'request_unknown', 'used_at': '2026-11-01T00:00:00',
        })
        deleted = self.post('/api/outlook/delete', {'source': 'email_butler', 'email': row['email']})
        self.assertTrue(deleted.get_json()['deleted'])
        changed = self.post('/api/outlook/status', {'source': 'email_butler', 'email': row['email'], 'status': 'available'})
        self.assertNotEqual(changed.status_code, 200)
        restored = other_records.snapshot_butler_mailbox( row['id'])
        self.assertEqual(restored['status'], 'tombstone')
        self.assertEqual(other_records.snapshot_local_email_claim( claim['id']), claim)
        deleted = self.post('/api/outlook/delete', {'source': 'email_butler', 'email': row['email']})
        self.assertTrue(deleted.get_json()['deleted'])
        self.assertIsNone(local_email_inventory.claim('email_butler', owner_kind='test', owner_id='another',
                                                    acquisition_id='another'))

    def test_legacy_used_resource_without_success_can_be_bulk_deleted(self):
        other_records.create_generic_api_mailbox( {'email': 'legacy@example.test', 'status': 'used'})
        response, results = self.post_bulk('/api/outlook/delete-bulk',
            {'items': [{'source': 'generic_api', 'email': 'legacy@example.test'}]})
        self.assertEqual(response.status_code, 202)
        self.assertEqual([item.status for item in results], ['updated'])
        self.assertEqual(email_queries.generic_api_mailbox_by_email('legacy@example.test')['status'], 'tombstone')

    def test_manual_status_routes_reset_historical_states_for_every_source(self):
        cases = (
            ('outlook', record_store.OUTLOOK_POOL, 'used', '2026-11-01T00:00:00'),
            ('generic_api', record_store.GENERIC_API_POOL, 'failed', '2026-11-01T00:00:00'),
            ('cloudflare_domain', record_store.DOMAIN_POOL, 'reserved', None),
            ('icloud_hide', record_store.ICLOUD_HIDE_POOL, 'request_unknown', None),
            ('email_butler', record_store.EMAIL_BUTLER_POOL, 'request_unknown', '2026-11-01T00:00:00'),
        )
        for bulk in (False, True):
            for source, table, status, used_at in cases:
                with self.subTest(bulk=bulk, source=source, status=status):
                    address = f'manual-{int(bulk)}-{source}@example.test'
                    row_id = email_inventory_fixtures.create_mailbox(source, {'email': address, 'status': status, 'used_at': used_at})
                    item = {'source': source, 'email': address}
                    if bulk:
                        response, results = self.post_bulk('/api/outlook/status-bulk', {'items': [item], 'status': 'available'})
                        self.assertEqual(response.status_code, 202)
                        self.assertEqual([(result.status, result.reason_code) for result in results],
                            [('updated', None)])
                    else:
                        response = self.post('/api/outlook/status', {**item, 'status': 'available'})
                        self.assertEqual(response.status_code, 200)
                    restored = email_inventory_fixtures.snapshot_mailbox(source, row_id)
                    self.assertEqual(restored['status'], 'available')
                    self.assertIsNone(restored['used_at'])

    def test_manual_status_routes_reset_icloud_parent_with_registered_child(self):
        from core.storage.email import address_allocations as allocations

        profile = allocations.create_inbox_profile(
            inbox_key='manual-reset-parent', connector='forward_imap', credential_ref='env:TEST_PROFILE_PASSWORD',
            inbox_locator={'host': 'imap.example.test', 'username': 'inbox@example.test'},
        )
        parent_id = other_records.create_icloud_mailbox( {
            'email': 'parent@icloud.test', 'status': 'used', 'used_at': '2026-11-01T00:00:00',
            'account_id': 'apple-test', 'remote_active': True,
        })
        child = allocations.allocate_address(source='icloud_hide', acquisition_id='registered-child',
            owner_kind='test', owner_id='registered-child', inbox_profile_id=profile['id'])
        account_id = other_records.create_account( {
            'email': child['address'], 'email_source': 'icloud_hide', 'email_allocation_id': child['id'],
        })
        allocations.mark_allocation_state(child['id'], 'used', account_id=account_id)
        for bulk in (False, True):
            with self.subTest(bulk=bulk):
                other_records.update_icloud_mailbox( parent_id, {
                    'status': 'used', 'used_at': '2026-11-01T00:00:00',
                })
                item = {'source': 'icloud_hide', 'email': 'parent@icloud.test'}
                endpoint = '/api/outlook/status-bulk' if bulk else '/api/outlook/status'
                body = {'items': [item], 'status': 'available'} if bulk else {**item, 'status': 'available'}
                if bulk:
                    response, results = self.post_bulk(endpoint, body)
                    self.assertEqual(response.status_code, 202)
                    self.assertEqual(results[0].status, 'updated')
                else:
                    response = self.post(endpoint, body)
                    self.assertEqual(response.status_code, 200)
                parent = other_records.snapshot_icloud_mailbox( parent_id)
                self.assertEqual(parent['status'], 'available')
                self.assertIsNone(parent['used_at'])
                self.assertEqual(allocations.get_allocation(child['id'])['state'], 'used')
                self.assertEqual(allocations.get_allocation(child['id'])['account_id'], account_id)
                self.assertEqual(other_records.snapshot_account( account_id)['email'], child['address'])

    def test_manual_status_routes_still_reject_replaced_for_every_source(self):
        cases = (
            ('outlook', record_store.OUTLOOK_POOL), ('generic_api', record_store.GENERIC_API_POOL),
            ('cloudflare_domain', record_store.DOMAIN_POOL), ('icloud_hide', record_store.ICLOUD_HIDE_POOL),
            ('email_butler', record_store.EMAIL_BUTLER_POOL),
        )
        for source, table in cases:
            with self.subTest(source=source):
                address = f'replaced-{source}@example.test'
                row_id = email_inventory_fixtures.create_mailbox(source, {'email': address, 'status': 'replaced'})
                item = {'source': source, 'email': address}
                response = self.post('/api/outlook/status', {**item, 'status': 'available'})
                self.assertEqual(response.status_code, 409)
                response, results = self.post_bulk('/api/outlook/status-bulk', {'items': [item], 'status': 'available'})
                self.assertEqual(response.status_code, 202)
                self.assertEqual([(result.status, result.reason_code) for result in results],
                    [('skipped', 'email_replaced')])
                self.assertEqual(email_inventory_fixtures.snapshot_mailbox(source, row_id)['status'], 'replaced')
