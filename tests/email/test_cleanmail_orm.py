"""ORM 收尾保留维护证据和 JSON 路由缺失、null 与对象回滚。"""
from tests.support_pg import PostgresTestCase
from tests.storage_support.cleanmail_orm_scenarios import maintenance_snapshot, cutover_roundtrip, inventory_expiries, safe_pool_listing


class CleanmailORMTests(PostgresTestCase):
    def test_readonly_maintenance_keeps_account_original_and_fixed_route(self):
        snapshot = maintenance_snapshot()
        facts = {(row['email'], row['fact_type']) for row in snapshot['facts']}
        self.assertIn(('current@fixture.test', 'registered'), facts)
        self.assertIn(('prior@fixture.test', 'imported'), facts)
        self.assertIn(('pool@fixture.test', 'imported'), facts)
        self.assertEqual(snapshot['profiles'][snapshot['profile']]['connector'], 'forward_imap')
        self.assertEqual(snapshot['references'][0]['profile_id'], snapshot['profile'])
        self.assertEqual(snapshot['tombstones'], set())
        self.assertEqual(snapshot['credentials'], ('https://fixture.test/v1', 'fixture-api-key'))

    def test_cutover_restores_policy_presence_and_null_idempotently(self):
        before, after, changed, receipt, restored, repeated = cutover_roundtrip()
        self.assertEqual(before, after)
        self.assertEqual(receipt['parent_count'], 4)
        self.assertTrue(all(row['derivation_policy']['inbox_profile_id'] == receipt['new_profile_id'] for row in changed))
        self.assertEqual(restored, {'restored_allocations': 0, 'restored_parents': 4})
        self.assertEqual(repeated, {'restored_allocations': 0, 'restored_parents': 0})

    def test_inventory_expiry_rejects_invalid_and_out_of_range_values(self):
        invalid, valid, future = inventory_expiries()
        self.assertIsNone(invalid)
        self.assertEqual(valid, future)

    def test_mapped_listing_keeps_resource_flags_and_removes_credentials(self):
        result = safe_pool_listing()
        self.assertEqual(result['total'], 1)
        row = result['items'][0]
        self.assertEqual(row['resource_meta'], {'password': True, 'client_id': False,
            'refresh_token': True, 'code_url': True})
        self.assertEqual(row['note'], 'keep-visible')
        for name in ('password', 'client_id', 'refresh_token', 'code_url', 'inbox_locator', 'butler_handoff'):
            self.assertNotIn(name, row)
