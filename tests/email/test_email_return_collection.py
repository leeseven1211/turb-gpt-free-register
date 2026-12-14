"""删除前的安全事实和退租意图按集合读取、写入，并保留原事务边界。"""
from unittest.mock import patch

from core.email.email_butler import service_facts

from core.storage.email import bulk_mutations, collections
from tests.storage_support.email_secret_reads import _CursorCounter as CursorCounter
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_collection_transactions as transactions


from tests.storage_support import email_lifecycle

class EmailReturnCollectionTests(PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        email_lifecycle.reset_registration()
        email_lifecycle.initialize_registration()
        self.profile = other_records.create_email_inbox_profile( {
            'inbox_key': 'collection-return', 'revision': 1, 'connector': 'forward_butler',
            'state': 'active', 'credential_ref': 'TEST_ONLY',
            'inbox_locator': {'api_base': 'https://fixture.test/v2'}})

    def rows(self, count, prefix='unused', **changes):
        return transactions.create_butler_return_rows(self.profile, count, prefix, changes)

    def delete(self, rows):
        return transactions.delete_butler_with_queries(rows)

    def test_twenty_deletions_use_the_same_collection_queries_as_one(self):
        one, queries_one = self.delete(self.rows(1, 'one'))
        many, queries_many = self.delete(self.rows(20, 'many'))
        self.assertEqual(len(queries_many), len(queries_one),
            f'one={len(queries_one)}, twenty={len(queries_many)}')
        self.assertLessEqual(len(queries_many), 35)
        self.assertEqual([row.status for row in one + many], ['updated'] * 21)
        events = email_queries.all_email_service_syncs()
        self.assertEqual(len(events), 21)
        self.assertTrue(all(event['state'] == 'pending' and not event['error_code'] for event in events))
        self.assertEqual({event['payload']['client_id'] for event in events}, {'original-client'})

    def test_collection_delete_does_not_call_single_safety_or_return_queries(self):
        rows = self.rows(8)
        with patch.object(service_facts, 'enqueue_return', side_effect=AssertionError('single return')), \
             patch('core.storage.email.local_imports.pool_mutation_protected',
                   side_effect=AssertionError('single safety')):
            results, _ = self.delete(rows)
        self.assertTrue(all(result.status == 'updated' for result in results))

    def test_return_intents_roll_back_with_pool_changes_and_replay_keeps_original_identity(self):
        rows = self.rows(3)
        with self.assertRaisesRegex(RuntimeError, 'before receipt'):
            transactions.delete_butler_then_abort(rows)
        self.assertEqual(email_queries.all_email_service_syncs(), [])
        self.assertTrue(all(other_records.snapshot_butler_mailbox( row['id'])['status'] == 'available'
                            for row in rows))
        first, _ = self.delete(rows)
        events = email_queries.all_email_service_syncs()
        other_records.update_butler_mailbox( rows[0]['id'], {
            'butler_handoff': {'lease_id': 'changed-lease', 'acquisition_id': 'changed-acquisition'}})
        replay, _ = self.delete(rows)
        self.assertEqual(email_queries.all_email_service_syncs(), events)
        self.assertEqual([result.data['sync'] for result in replay], [result.data['sync'] for result in first])

    def test_each_target_keeps_its_existing_success_active_and_unknown_result(self):
        rows = self.rows(4)
        other_records.create_account( {'email': rows[0]['email'], 'access_token': 'test-at'})
        other_records.create_registration_job( {'email': rows[1]['email'], 'status': 'running'})
        other_records.create_registration_job( {'email': rows[2]['email'], 'status': 'failed'})
        results, _ = self.delete(rows)
        self.assertEqual(results[0].reason_code, 'registration_confirmed')
        self.assertEqual([result.data['sync']['error_code'] for result in results[1:]],
            ['registration_active', 'registration_result_unverified', None])
        self.assertEqual([result.data['sync']['state'] for result in results[1:]],
            ['pending', 'local_only', 'pending'])
