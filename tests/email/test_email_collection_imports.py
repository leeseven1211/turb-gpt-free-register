"""本地导入的 SQL 数量按分块增长，跨来源和原服务事实不可绕过。"""
from unittest.mock import patch


from core.storage.email import local_imports
from core.email.email_butler import service_facts
from tests.support_pg import PostgresTestCase
from tests.storage_support.email_secret_reads import _CursorCounter as CursorCounter
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_collection_transactions as transactions


from tests.storage_support import email_lifecycle

class EmailCollectionImportsTests(PostgresTestCase):
    def setUp(self):
        email_lifecycle.initialize_records()
        self.consumer = patch('core.email.email_butler.inventory_handoff._consumer_instance', return_value='fixture-instance')
        self.consumer.start()
        self.addCleanup(self.consumer.stop)

    def test_generic_import_uses_bounded_sql_and_keeps_cross_source_history(self):
        other_records.create_outlook_mailbox( {'email': 'duplicate@example.test', 'status': 'tombstone'})
        other_records.create_email_service_sync( {'event_key': 'old-import', 'kind': 'import',
            'source': 'generic_api', 'address_norm': 'historical@example.test', 'pool_id': 99,
            'state': 'local_only', 'attempts': 0})
        records = [{'email': f'fresh{number}@example.test', 'code_url': 'fixture-url'} for number in range(20)]
        records += [{'email': 'FRESH0@example.test', 'code_url': 'fixture-url'},
            {'email': 'duplicate@example.test', 'code_url': 'fixture-url'},
            {'email': 'historical@example.test', 'code_url': 'fixture-url'}]
        result, queries = transactions.import_generic_with_queries(records)
        self.assertEqual(result, (20, 3))
        self.assertLessEqual(len(queries), 14, '\n'.join(queries))
        self.assertEqual(email_queries.count_generic_api_mailboxes(), 20)
        self.assertEqual(email_queries.count_email_service_syncs(), 21)
        row = email_queries.generic_api_mailbox_by_email('fresh0@example.test')
        self.assertEqual((row['status'], row['service_sync_state'], row['service_fact_permanent']), ('available', 'local_only', True))

    def test_registered_import_is_collective_and_inherits_invalid_fact(self):
        other_records.create_generic_api_mailbox( {'email': 'existing@example.test', 'status': 'used',
            'email_invalid': True, 'email_invalid_reason': '测试失效', 'email_invalid_source': 'manual'})
        records = [{'email': 'existing@example.test', 'code_url': 'fixed', 'access_token': 'fixture-at'}]
        records += [{'email': f'reg{number}@example.test', 'code_url': 'fixed'} for number in range(12)]
        result, queries = transactions.import_generic_with_queries(records, registered=True)
        self.assertEqual(result, (13, 0))
        self.assertLessEqual(len(queries), 22, '\n'.join(queries))
        account = email_queries.account_by_email('existing@example.test')
        self.assertTrue(account['email_invalid'])
        self.assertEqual(account['access_token'], 'fixture-at')
        self.assertEqual(email_queries.count_accounts(), 13)
        self.assertTrue(all(row['status'] == 'used' and row['registered_account_id'] for row in email_queries.all_generic_api_mailboxes()))

    def test_enqueue_import_many_is_idempotent_and_transactional(self):
        rows = []
        for number in range(4):
            row_id = other_records.create_outlook_mailbox( {'email': f'event{number}@example.test', 'status': 'available'})
            rows.append(other_records.snapshot_outlook_mailbox( row_id))
        with self.assertRaisesRegex(RuntimeError, '回滚'):
            transactions.enqueue_outlook_imports_then_abort(rows)
        self.assertEqual(email_queries.count_email_service_syncs(), 0)
        first, second = transactions.enqueue_outlook_imports_twice(rows)
        self.assertEqual([row['id'] for row in first], [row['id'] for row in second])
        self.assertEqual(email_queries.count_email_service_syncs(), 4)
