"""集成修复账本保持集合写入、JSON 合并和查询次数。"""
from core.storage import records, c2a, sub2api_repairs
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.support_pg import PostgresTestCase


class OrmIntegrationTests(PostgresTestCase):
    def setUp(self):
        records.init()
        c2a.init()
        sub2api_repairs.init()
        c2a.list_repairs('warm')

    def test_integration_batch_and_repair_merge_use_fixed_query_counts(self):
        with mapped_operations() as mapped, query_count() as count:
            c2a.save_repairs('synthetic', [
                {'account_id': 1, 'stage': 'refresh_pending'}, {'account_id': 2, 'stage': 'done'},
            ])
            self.assertTrue(c2a.has_pending('synthetic'))
            self.assertEqual(len(c2a.list_repairs('synthetic')), 2)
            first = sub2api_repairs.save_repair('synthetic', 1, stage='refresh_pending')
            updated = sub2api_repairs.save_repair('synthetic', 1, last_code='synthetic')
            loaded = sub2api_repairs.get_repair('synthetic', 1)
            self.assertEqual(len(sub2api_repairs.list_repairs('synthetic')), 1)
        self.assertEqual(count.count, 9)  # 整批写1、列表1、exists1、两轮读写4、详情1、列表1。
        self.assertEqual(updated['stage'], first['stage'])
        self.assertEqual(loaded['last_code'], 'synthetic')
        self.assertEqual(mapped['write'].count('c2a_monitor_repairs'), 1)
        self.assertEqual(mapped['write'].count('sub2api_monitor_repairs'), 2)

    def test_integration_writes_never_commit_the_existing_connection(self):
        from contextlib import nullcontext
        from unittest.mock import patch
        with self.assertRaisesRegex(RuntimeError, '回滚'):
            with records.transaction() as connection:
                with patch.object(c2a.postgres, 'connect', side_effect=lambda **kwargs: nullcontext(connection)):
                    c2a.save_repairs('rolledback', [{'account_id': 1, 'stage': 'sync_wait'}])
                    sub2api_repairs.save_repair('rolledback', 1, stage='sync_wait')
                raise RuntimeError('回滚')
        self.assertEqual(c2a.list_repairs('rolledback'), [])
        self.assertIsNone(sub2api_repairs.get_repair('rolledback', 1))

    def test_monitor_collection_orm_writes_preserve_batch_sql_count_and_rollback(self):
        from core.storage import sub2api_monitor_admission as monitor
        with records.transaction() as connection, mapped_operations() as mapped, query_count() as count:
            monitor.save_repairs(connection, 'synthetic', {1: {'stage': 'sync_wait'}, 2: {'stage': 'idle'}})
        self.assertEqual(count.count, 2)  # 一次锁定集合读，一次整批 upsert。
        self.assertEqual(mapped['write'], ['sub2api_monitor_repairs'])
        with self.assertRaisesRegex(RuntimeError, '回滚'):
            with records.transaction() as connection:
                monitor.save_repairs(connection, 'synthetic', {1: {'stage': 'done'}})
                raise RuntimeError('回滚')
        self.assertEqual(sub2api_repairs.get_repair('synthetic', 1)['stage'], 'sync_wait')
