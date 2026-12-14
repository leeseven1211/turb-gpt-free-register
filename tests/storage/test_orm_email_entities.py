"""邮箱集合、聚合与付费订单的实体执行及单语句幂等条件。"""
from tests.storage_support import account_record_access as account_facts
from tests.storage_support import record_fixtures as records
from tests.storage_support.orm_email_work import collection_transaction
from tests.storage_support import orm_email_work as facts
from core.storage.email import provider_orders, remail_orders, local_inventory
from core.storage.email import listing
from core.storage.query_support import PageRequest
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class ORMEmailEntitiesTests(PostgresTestCase):
    def setUp(self):
        account_facts.initialize_record_schema()
        records.snapshot_account(-1)  # 一次性方言探测不属于热路径次数。

    def test_bulk_insert_preserves_conflicts_in_one_mapped_command(self):
        with collection_transaction() as work, mapped_operations() as mapped, query_count() as count:
            rows = work.insert_generic_pool([
                {'email': 'one@example.test', 'code_url': 'synthetic', 'extra': '中文'},
                {'email': 'two@example.test', 'code_url': 'synthetic', 'extra': '中文'},
            ], conflict_key='email')
            repeated = work.insert_generic_pool([
                {'email': 'one@example.test', 'code_url': 'overwrite'},
            ], conflict_key='email')
        self.assertEqual(count.count, 2)
        self.assertEqual(mapped['write'], ['email_pool_generic_api'] * 2)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]['extra'], '中文')
        self.assertEqual(repeated, [])

    def test_provider_order_uses_conflict_readback_and_atomic_private_merge(self):
        provider_orders.init()
        with mapped_operations() as mapped, query_count() as count:
            first = provider_orders.prepare(provider='mailcode', owner_kind='synthetic', owner_id='one',
                acquisition_id='synthetic-acquisition', identity='synthetic-supplier', request={'中文': True})
            repeated = provider_orders.prepare(provider='mailcode', owner_kind='synthetic', owner_id='one',
                acquisition_id='synthetic-acquisition', identity='synthetic-supplier', request={'changed': True})
            updated = provider_orders.update(first['id'], private={'one': 1})
            updated = provider_orders.update(first['id'], private={'two': 2})
            found = provider_orders.get_by_owner('mailcode', 'synthetic', 'one')
        self.assertEqual(count.count, 6)
        self.assertEqual(first['id'], repeated['id'])
        self.assertEqual(found['request_json'], {'中文': True})
        self.assertEqual(updated['private_json'], {'one': 1, 'two': 2})
        self.assertEqual(mapped['write'], ['mail_provider_orders'] * 4)

    def test_remail_claim_and_status_fences_are_single_mapped_commands(self):
        facts.initialize_remail_orders()
        intent = facts.create_remail_intent(acquisition_id='synthetic', owner_kind='synthetic', owner_id='one',
            supplier_identity_ref='synthetic', project_id=1, email_suffix='example.test', service_mode='synthetic',
            supply_policy='synthetic', idempotency_key='synthetic', request_json={'中文': True})
        with mapped_operations() as mapped, query_count() as count:
            claimed = facts.claim_remail_submitting('synthetic', 'owner')
            rejected = facts.claim_remail_submitting('synthetic', 'other')
            rejected_mark = facts.mark_remail_status('synthetic', 'delivered', execution_token='other')
            delivered = facts.mark_remail_status('synthetic', 'delivered', execution_token='owner',
                expected_statuses=('submitting',), private_json={'email': 'synthetic@example.test'})
        self.assertEqual(count.count, 4)
        self.assertEqual(mapped['write'], ['remail_order_intents'] * 4)
        self.assertEqual(claimed['id'], intent['id'])
        self.assertIsNone(rejected)
        self.assertIsNone(rejected_mark)
        self.assertEqual(delivered['status'], 'delivered')
        self.assertNotIn('private_json', remail_orders.get_intent('synthetic'))

    def test_empty_inventory_and_allocation_counts_remain_mapped(self):
        with mapped_operations() as mapped, query_count() as count:
            self.assertFalse(local_inventory.availability('generic_api'))
            self.assertEqual(local_inventory.summary('generic_api')['total'], 0)
            self.assertEqual(facts.parent_allocation_counts(), [])
        self.assertEqual(count.count, 3)
        self.assertIn('email_address_allocations', mapped['select'])

    def test_pool_page_preserves_source_filters_and_excludes_private_materials(self):
        records.create_generic_api_mailbox({'email': 'page@example.test', 'code_url': 'synthetic-private', 'note': '中文'})
        with query_count() as count:
            page = listing.list_email_pool(PageRequest(filters={'source': 'generic_api'}))
        self.assertEqual(page['total'], 1)
        self.assertEqual(page['items'][0]['source'], 'generic_api')
        self.assertNotIn('synthetic-private', str(page))
        self.assertTrue(page['items'][0]['has_code_url'])
        self.assertLessEqual(count.count, 8)
