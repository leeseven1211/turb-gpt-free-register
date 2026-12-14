"""基准拆分保持纯真值口径，并在连接前拒绝非隔离建数。"""
import os
from unittest import TestCase
from unittest.mock import patch
from core.storage.benchmarks import isolation, performance_seed, promotion_reads
from tools.benchmarks import benchmark_account_promotions as promotion
from tools.benchmarks import test_performance as performance


class BenchmarkStorageBoundaryTests(TestCase):
    def test_unsafe_seed_targets_are_rejected_before_connection(self):
        cases = (
            ('host=127.0.0.1 dbname=turb_console', 'test_fixture', {}),
            ('host=127.0.0.1 dbname=turb_test', 'public', {}),
            ('host=127.0.0.1 dbname=turb_test', 'test_fixture', {'PGSERVICE': 'untrusted'}),
            ('host=127.0.0.1 dbname=turb_test', 'test_fixture', {'PGHOSTADDR': '203.0.113.1'}),
            ('host=remote.example dbname=turb_test', 'test_fixture', {}),
            ('host=127.0.0.1 dbname=turb_test', 'test_fixture', {'TURB_ALLOW_PRODUCTION_DB': '1'}),
        )
        for database, schema, environment in cases:
            with self.subTest(database=database, schema=schema), \
                    patch.object(isolation.postgres, 'database_url', return_value=database), \
                    patch.object(isolation.postgres, 'schema_name', return_value=schema), \
                    patch.object(isolation.postgres, 'connect') as connection, \
                    patch.dict(os.environ, environment, clear=True):
                with self.assertRaises(RuntimeError):
                    performance_seed._seed_accounts(rows=1, record_store=None, postgres_store=None)
                connection.assert_not_called()

    def test_direct_benchmark_reads_also_reject_business_targets(self):
        calls = (
            lambda: promotion_reads._old_ids(()), lambda: promotion_reads._new_ids(()),
            lambda: promotion_reads._old_count(()), lambda: promotion_reads._new_count(()),
            lambda: promotion_reads._old_facets(()), lambda: promotion_reads._new_facets(()),
            promotion_reads._actual_offer_truth, promotion_reads._account_ordinal_ids,
            lambda: promotion_reads._explain('synthetic', ()),
        )
        with patch.object(isolation.postgres, 'database_url', return_value='host=127.0.0.1 dbname=turb_test'), \
                patch.object(isolation.postgres, 'schema_name', return_value='public'), \
                patch.object(isolation.postgres, 'connect') as connection:
            for method in calls:
                with self.assertRaises(RuntimeError):
                    method()
            connection.assert_not_called()

    def test_team_sql_audit_and_business_fences_restore_all_hooks(self):
        import psycopg
        from tools.benchmarks.team_join_preview import _read_audit
        from core.teams.remote import TeamRemoteAdapter
        from core.storage.teams import schema
        from tests.storage_support import benchmark_audit
        with patch.object(psycopg.Cursor, 'execute') as original:
            with _read_audit() as state:
                benchmark_audit.reads()
                self.assertEqual(state['queries'], 2)
                self.assertEqual(state['read_only_transactions'], 1)
                with self.assertRaises(AssertionError):
                    benchmark_audit.write()
                with self.assertRaises(AssertionError):
                    TeamRemoteAdapter._request(None)
                with self.assertRaises(AssertionError):
                    schema.init()
                self.assertEqual(state['external_boundary_calls'], 1)
            self.assertIs(psycopg.Cursor.execute, original)
            self.assertEqual(original.call_count, 2)

    def test_safe_conninfo_and_schema_are_accepted(self):
        with patch.object(isolation.postgres, 'database_url', return_value='host=127.0.0.1 dbname=turb_test'), \
                patch.object(isolation.postgres, 'schema_name', return_value='test_fixture'), \
                patch.dict(os.environ, {'TURB_ALLOW_PRODUCTION_DB': '0'}, clear=True):
            isolation.require_isolated()

    def test_promotion_fixture_truth_and_scenarios_keep_stable_offer_identity(self):
        definitions = promotion.synthetic_offer_definitions()
        self.assertEqual(len(definitions), 9)
        truth = promotion.synthetic_offer_truth(100, definitions)
        self.assertEqual(set(truth), set(promotion._expected_codes(definitions)))
        self.assertTrue(all(ids <= set(range(1, 101)) for ids in truth.values()))
        scenarios = promotion._make_scenarios(promotion._expected_codes(definitions))
        self.assertEqual(scenarios[0].values, ())
        self.assertEqual(len({scenario.values for scenario in scenarios}), len(scenarios))
        self.assertEqual(definitions[0].as_record('US')['campaign_id'], 'synthetic-team_free_1m')

    def test_percentiles_keep_each_existing_benchmark_definition(self):
        self.assertEqual(performance.percentile([1, 2, 3, 4], 95), 4)
        self.assertEqual(promotion.percentile([1, 2, 3, 4], 50), 2.5)
        self.assertNotIn('p95_ms', promotion.summarize_samples([{'milliseconds': 1}]))

    def test_account_id_truth_never_assumes_ids_start_at_one(self):
        self.assertEqual(promotion.map_account_ids_to_ordinals([1001, 1003], {1001: 1, 1003: 3}), {1, 3})
        self.assertEqual(promotion.map_account_ids_to_ordinals([1002], {1001: 1}), set())
