"""代理仓储的实体投影、原子补写和 SQL 次数约束。"""
from core.storage import records as rs
from core.storage.proxy import account_route_settlement, lease_correlation, lease_facets, lease_listing, pool, settlement_reads
from tests.storage_support.orm_rows import mapped_operations, query_count, required_payload
from tests.support_pg import PostgresTestCase


class ORMProxyEntitiesTests(PostgresTestCase):
    def setUp(self):
        rs.init()
        self.row_id = rs.insert_row(rs.PROXY_LEASES, {
            **required_payload(rs.PROXY_LEASES), 'lease_id': 'synthetic-lease', 'state': 'leased',
            'purpose': 'synthetic', 'browser_relay': {'open': True, 'profile_id': 'synthetic', 'listen_port': 12345},
        })

    def test_settlement_reads_and_release_are_one_mapped_statement_each(self):
        with mapped_operations() as mapped, query_count() as count:
            original = account_route_settlement.read_original('synthetic-lease')
            projection = settlement_reads.original_lease('synthetic-lease')
            account_route_settlement.retry_original_release('synthetic-lease', recent_until=None, reason='synthetic')
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped['select'], ['proxy_leases'] * 2)
        self.assertEqual(mapped['write'], ['proxy_leases'])
        self.assertEqual(original['id'], self.row_id)
        self.assertEqual(projection, {'lease_id': 'synthetic-lease', 'state': 'leased'})
        self.assertEqual(rs.get_row(rs.PROXY_LEASES, self.row_id)['state'], 'released')

    def test_correlation_and_nested_relay_update_do_not_overwrite_existing_facts(self):
        with mapped_operations() as mapped, query_count() as count:
            self.assertTrue(lease_correlation.correlate(lease_id='synthetic-lease', account_id=10))
            self.assertTrue(lease_correlation.correlate(lease_id='synthetic-lease', account_id=11))
            lease_correlation.close_browser_relay(lease_id='synthetic-lease', profile_id='synthetic', listen_port=12345)
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped['write'], ['proxy_leases'] * 3)
        row = rs.get_row(rs.PROXY_LEASES, self.row_id)
        self.assertEqual(row['account_id'], 10)
        self.assertEqual(row['browser_relay'], {'open': False, 'profile_id': 'synthetic', 'listen_port': 12345})

    def test_counts_facets_and_page_remain_mapped_and_secret_free(self):
        rs.insert_row(rs.PROXY_POOL_RESOURCES, {**required_payload(rs.PROXY_POOL_RESOURCES), 'state': 'fetching'})
        lease_facets.clear_filter_values_cache()
        with mapped_operations() as mapped, query_count() as count:
            self.assertEqual(pool.counts(), {'fetching': 1})
            values = lease_facets.distinct_filter_values()
            total = lease_listing.count_leases(view='current')
        self.assertEqual(count.count, 5)
        self.assertIn('proxy_pool_resources', mapped['select'])
        self.assertGreaterEqual(mapped['select'].count('proxy_leases'), 3)
        self.assertEqual(total, 1)
        self.assertIn('synthetic', values['purpose'])
        rows, total = lease_listing.list_page_with_total()
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]['lease_id'], 'synthetic-lease')
        self.assertNotIn('data', rows[0])
        self.assertNotIn('proxy_url', rows[0])
