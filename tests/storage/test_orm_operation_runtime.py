"""原生任务运行时的映射、原子写入及热点查询次数。"""
from core import operation_task_store as store
from core.storage.operations import permits
from tests.operations.support_operation_store import OperationStoreFixture
from tests.storage_support.orm_rows import mapped_operations, query_count
from tests.storage_support import record_fixtures


class OperationRuntimeOrmTests(OperationStoreFixture):
    def test_create_run_event_and_progress_keep_fixed_query_count(self):
        with mapped_operations() as observed, query_count() as queries:
            task = store.create_runtime_task(task_type='synthetic', account_id=None,
                                            email='synthetic@invalid.example', trigger='test')
        self.assertEqual(queries.count, 5)
        self.assertIn('operation_tasks', observed['write'])
        self.assertIn('operation_runs', observed['write'])
        self.assertIn('operation_events', observed['write'])
        with mapped_operations() as observed:
            store.append_runtime_event(task['run']['id'], stage='preflight', state='success',
                                       message='合成进度', detail={'access_token': 'never-persist'})
        self.assertIn('operation_events', observed['write'])
        self.assertIn('operation_runs', observed['write'])
        self.assertIn('operation_tasks', observed['write'])
        self.assertNotIn('never-persist', str(store.get_run(task['run']['id'])))

    def test_resource_upsert_release_and_dependency_claim_are_mapped(self):
        permits.ensure_tables()
        task = store.create_runtime_task(task_type='synthetic', account_id=None,
                                         email='synthetic@invalid.example')
        run_id = task['run']['id']
        with mapped_operations() as observed:
            first = store.register_resource(run_id, resource_type='synthetic', external_id='original')
            again = store.register_resource(run_id, resource_type='synthetic', external_id='original',
                                             detail={'reason': 'same resource'})
            self.assertEqual(first['id'], again['id'])
            self.assertTrue(store.release_resource(first['id']))
            dependency = store.register_task_dependency(
                parent_source_system='synthetic-parent', parent_source_id='parent',
                child_source_system='synthetic-child', child_source_id='child', dependency_type='synthetic')
            ready = store.mark_task_dependency_ready(child_source_system='synthetic-child',
                child_source_id='child', child_status='success', child_result={'ok': True})
            self.assertEqual([row['id'] for row in ready], [dependency['id']])
            claimed = store.claim_task_dependency(dependency['id'])
            self.assertEqual(claimed['attempts'], 1)
            self.assertIsNone(store.claim_task_dependency(dependency['id']))
            self.assertTrue(store.complete_task_dependency(dependency['id'], success=True))
        self.assertIn('operation_resources', observed['write'])
        self.assertIn('operation_task_dependencies', observed['write'])

    def test_cancellation_is_mapped_and_preserves_generation_token_fence(self):
        task = store.create_runtime_task(task_type='synthetic', account_id=None,
                                         email='synthetic@invalid.example')
        run = task['run']
        with mapped_operations() as observed:
            result = store.request_run_cancel(run['id'], reason='合成取消')
            self.assertEqual(result['status'], 'cancelled')
            self.assertTrue(store.is_run_cancel_requested(run['id'], run['cancellation_token']))
            self.assertTrue(store.is_run_cancel_requested(run['id'], 'stale-token'))
        self.assertIn('operation_runs', observed['write'])
        self.assertIn('operation_tasks', observed['write'])
        self.assertIn('account_operation_leases', observed['write'])

    def test_claim_lease_heartbeat_and_terminal_share_mapped_entities(self):
        account_id = record_fixtures.create_account({'email': 'lease@invalid.example'})
        task = store.create_runtime_task(task_type='synthetic', account_id=account_id, email='lease@invalid.example')
        permits.ensure_tables()
        with mapped_operations() as observed:
            run = store.claim_run(task['run']['id'], execution_id='synthetic-generation', worker_pid=123)
            self.assertIsNotNone(run)
            token = store.acquire_account_lease(account_id=account_id, run_id=run['id'])
            self.assertTrue(token)
            self.assertFalse(store.heartbeat_run(run['id'], 'stale-token'))
            self.assertTrue(store.heartbeat_run(run['id'], token))
            self.assertFalse(store.release_account_lease(run['id'], 'stale-token'))
            result = store.finish_run(run['id'], status='success', execution_id='synthetic-generation', lease_token=token)
            self.assertEqual(result['status'], 'success')
            self.assertFalse(store.release_account_lease(run['id'], token))
        for table in ('operation_runs', 'operation_tasks', 'operation_events', 'account_operation_leases'):
            self.assertIn(table, observed['write'])

    def test_batch_collection_submission_keeps_fixed_sql_and_idempotency(self):
        from core.storage import postgres
        specifications = [dict(task_type='synthetic', account_id=index + 100, email='bulk@invalid.example',
            source_id=f'synthetic-source-{index}', data={'bulk_target_round_id': index + 1}) for index in range(4)]
        with mapped_operations() as observed, query_count() as queries, postgres.connect() as connection:
            first = store.create_runtime_tasks_many(specifications, conn=connection)
            self.assertEqual(queries.count, 5)
            again = store.create_runtime_tasks_many(specifications, conn=connection)
            self.assertEqual(queries.count, 6)
        self.assertEqual([row['task_id'] for row in first], [row['task_id'] for row in again])
        self.assertTrue(all(row['reused'] for row in again))
        self.assertEqual(observed['write'].count('operation_tasks'), 2)
        self.assertEqual(observed['write'].count('operation_runs'), 1)
        self.assertEqual(observed['write'].count('operation_events'), 1)
