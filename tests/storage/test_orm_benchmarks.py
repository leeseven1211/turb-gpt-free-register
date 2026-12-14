"""隔离基准的实体映射保持小集合内容、查询次数与数据库生成时间。"""
from core.storage.benchmarks import bulk, performance, promotion_reads, promotion_seed, task_center_api, team_preview
from core.storage.benchmarks.promotion_payload import synthetic_offer_definitions
from core.storage.operations import store
from tests.storage_support import benchmark_orm
from tests.storage_support.ancillary_task_facts import isolated_legacy_schema
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class OrmBenchmarkTests(PostgresTestCase):
    def test_small_task_history_preserves_links_counts_and_terminal_state(self):
        bulk.initialize()
        account_ids = bulk.seed_accounts(2)
        batch = store.create_runtime_batch(batch_type='performance_history', title='小集合', requested_count=6,
                                           trigger='performance_history', data={})
        with mapped_operations() as mapped, query_count() as count:
            counts = benchmark_orm.seed_small_history(batch['id'], account_ids)
        self.assertEqual(counts, (6, 6, 6))
        self.assertEqual(count.count, 5)
        self.assertIn('operation_tasks', mapped['write'])
        self.assertIn('operation_runs', mapped['write'])
        batch_facts, facts = benchmark_orm.history_facts(batch['id'])
        self.assertEqual(batch_facts, ('success', 6))
        self.assertEqual(facts[0], 6)
        self.assertAlmostEqual(float(facts[2] - facts[1]), 5, places=3)
        bulk.finish_batch(batch['id'])
        self.assertGreater(task_center_api.seed_events(2), 0)

    def test_legacy_seed_keeps_attention_task_and_event_payload(self):
        with isolated_legacy_schema(self.schema):
            performance.initialize_legacy()
            account_ids = bulk.seed_accounts(2)
            with mapped_operations() as mapped:
                task_id = task_center_api.seed_legacy_history(rows=6, events=2, account_ids=account_ids)
            task, event_count = benchmark_orm.legacy_event_facts(task_id)
            self.assertEqual(task[0], 'attention_required')
            self.assertEqual(task[1]['outcome'], 'request_unknown')
            self.assertEqual(event_count, 2)
            self.assertIn('account_action_tasks', mapped['write'])
            self.assertIn('account_action_events', mapped['write'])

    def test_promotion_seed_keeps_non_one_ids_and_projection_truth(self):
        result = promotion_seed.seed_accounts(12, 300, synthetic_offer_definitions())
        self.assertEqual(result['id_range'], {'min': 1001, 'max': 1012})
        self.assertEqual(result['table_counts']['accounts'], 12)
        ids = promotion_reads.account_ordinal_ids()
        self.assertEqual(ids[1], 1001)
        truth = promotion_reads.actual_offer_truth()
        summary = promotion_reads.projection_summary()
        self.assertTrue(truth)
        self.assertEqual({item['offer_key']: item['accounts'] for item in summary},
                         {key: len(values) for key, values in truth.items()})

    def test_team_seed_preserves_single_set_and_sync_timestamps(self):
        ids = team_preview.seed_accounts(3)
        self.assertEqual(ids, ['2', '3', '4'])
        with mapped_operations() as mapped:
            counts = team_preview.business_counts()
        self.assertEqual(counts['registered_accounts'], 4)
        self.assertEqual(counts['team_workspaces'], 1)
        self.assertEqual(counts['team_members'], 1)
        facts = benchmark_orm.workspace_facts()
        self.assertEqual(facts[0], 4)
        self.assertTrue(all(value is not None for value in facts[1:]))
        self.assertIn('registered_accounts', mapped['select'])
