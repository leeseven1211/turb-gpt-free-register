"""代理仓储的实体投影、原子补写和 SQL 次数约束。"""
from datetime import datetime, timedelta

from tests.storage_support import account_record_access as account_facts
from tests.storage_support import orm_proxy_entities as facts
from core.storage.proxy import account_route_settlement, lease_correlation, lease_facets, lease_listing, pool, settlement_reads
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class ORMProxyEntitiesTests(PostgresTestCase):
    def setUp(self):
        account_facts.initialize_record_schema()
        self.row_id = facts.create_lease({
            'lease_id': 'synthetic-lease', 'state': 'leased',
            'purpose': 'synthetic', 'acquired_at': '',
            'browser_relay': {'open': True, 'profile_id': 'synthetic', 'listen_port': 12345},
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
        self.assertEqual(facts.lease_snapshot(self.row_id)['state'], 'released')

    def test_correlation_and_nested_relay_update_do_not_overwrite_existing_facts(self):
        with mapped_operations() as mapped, query_count() as count:
            self.assertTrue(lease_correlation.correlate(lease_id='synthetic-lease', account_id=10))
            self.assertTrue(lease_correlation.correlate(lease_id='synthetic-lease', account_id=11))
            lease_correlation.close_browser_relay(lease_id='synthetic-lease', profile_id='synthetic', listen_port=12345)
        self.assertEqual(count.count, 3)
        self.assertEqual(mapped['write'], ['proxy_leases'] * 3)
        row = facts.lease_snapshot(self.row_id)
        self.assertEqual(row['account_id'], 10)
        self.assertEqual(row['browser_relay'], {'open': False, 'profile_id': 'synthetic', 'listen_port': 12345})

    def test_counts_facets_and_page_remain_mapped_and_secret_free(self):
        facts.create_fetching_resource()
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

    def test_pages_totals_and_acquired_counts_keep_null_purpose_and_exclude_pool_reservations(self):
        start = datetime(2026, 1, 2)
        end = start + timedelta(days=1)
        for lease_id, state, purpose, acquired in (
            ('current-null', 'leased', None, start),
            ('history-null', 'released', None, start + timedelta(hours=1)),
            ('history-at-end', 'released', 'registration', end),
            ('current-reserve', 'leased', 'pool-reserve', start),
            ('history-reserve', 'released', 'pool-reserve', start),
        ):
            facts.create_lease({'lease_id': lease_id, 'endpoint': lease_id, 'state': state, 'purpose': purpose,
                                'acquired_at': acquired.isoformat()})
        for view, expected in (
            ('current', {'synthetic-lease', 'current-null'}),
            ('history', {'history-null', 'history-at-end'}),
        ):
            with self.subTest(view=view):
                rows, total = lease_listing.list_page_with_total(view=view, limit=1)
                remaining, remaining_total = lease_listing.list_page_with_total(view=view, limit=1, offset=1)
                self.assertEqual({row['lease_id'] for row in rows + remaining}, expected)
                self.assertEqual((total, remaining_total, lease_listing.count_leases(view=view)), (2, 2, 2))
        self.assertEqual(lease_listing.count_leases(acquired_since=start, acquired_before=end), 2)
        self.assertEqual(lease_listing.count_leases(acquired_since=start), 3)
        self.assertEqual(lease_listing.count_leases(acquired_before=end), 2)
