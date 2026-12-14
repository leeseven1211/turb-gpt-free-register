"""真实许可准入、容量和精确代际更新均使用映射实体。"""
from core.storage.operations import permits
from tests.storage_support.orm_rows import mapped_operations
from tests.support_pg import PostgresTestCase


class ExecutionPermitOrmTests(PostgresTestCase):
    def setUp(self):
        permits.ensure_tables()

    def test_atomic_capacity_and_generation_fenced_writes_are_mapped(self):
        policy = lambda conn: ([{'kind': 'global', 'key': 'all', 'limit': 1, 'units': 1}], 3, [])
        claim = lambda conn, execution_id: {'id': 1}
        with mapped_operations() as observed:
            first = permits.try_admit(execution_key='synthetic-first', task_type='synthetic',
                execution_id='generation-one', run_id=None, batch_key='', owner=permits.current_owner(),
                metadata={}, policy=policy, claim=claim)
            self.assertEqual(first['blocked_by'], [])
            second = permits.try_admit(execution_key='synthetic-second', task_type='synthetic',
                execution_id='generation-two', run_id=None, batch_key='', owner=permits.current_owner(),
                metadata={}, policy=policy, claim=claim)
            self.assertEqual(second['blocked_by'], ['global_capacity'])
            self.assertFalse(permits.heartbeat(first['permit_id'], 'stale-generation'))
            self.assertTrue(permits.heartbeat(first['permit_id'], 'generation-one', state='running', thread_id=123))
            self.assertFalse(permits.release(first['permit_id'], 'stale-generation'))
            self.assertTrue(permits.release(first['permit_id'], 'generation-one'))
            self.assertFalse(permits.validate(first['permit_id'], 'generation-one'))
        for table in ('operation_execution_permits', 'operation_execution_permit_scopes',
                      'operation_execution_requests', 'operation_execution_dispatch_cursor'):
            self.assertIn(table, observed['write'])

    def test_waiting_collection_uses_one_current_capacity_and_keeps_identities(self):
        requests = [{'execution_key': f'synthetic-{index}', 'task_type': 'synthetic', 'batch_key': ''}
                    for index in range(5)]
        policy = lambda conn: [([{'kind': 'global', 'key': 'all', 'limit': 1}], 1, []) for _ in requests]
        with mapped_operations() as observed:
            first = permits.observe_waiting_many(requests, policy=policy)
            second = permits.observe_waiting_many(requests, policy=policy)
        self.assertEqual(first, second)
        self.assertEqual(first, [{'blocked_by': ['executor_capacity']}] * len(requests))
        self.assertEqual(observed['write'].count('operation_execution_requests'), 1)
