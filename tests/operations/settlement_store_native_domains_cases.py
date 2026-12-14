"""原生数据库域、批量投影、账号锁及启动保护用例。"""
from __future__ import annotations

import os
import time
from unittest.mock import patch
from core.storage.operations import common, settlements
from core.storage.operations import settlement_receipts
from core.storage.operations import store
from core.storage import postgres
from psycopg.rows import dict_row
import uuid
from tests.storage_support import record_fixtures
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class NativeDomainCases:
    def test_split_operation_and_business_schema_keep_original_domain_after_env_change(self):
        from tests.support_pg import drop_schema
        from core.storage import records
        operation_schema = self.schema + '_op'
        self.addCleanup(drop_schema, operation_schema)
        with patch.dict(os.environ, {'OPERATION_TASK_DB_SCHEMA':operation_schema}):
            lifecycle.reset_operation_readiness()
            lifecycle.initialize_operation_store()
            self.domain = self._domain(operation_schema, self.schema)
            account_id = record_fixtures.create_account({'email':'split@example.test'})
            task = store.create_runtime_task(task_type='plan_check', account_id=account_id,
                email='split@example.test', trigger='test', resource_family='unit')
            task,run,origin = self._claim(task)
            intent = self._intent(origin)
            with patch.dict(os.environ, {'OPERATION_TASK_DB_SCHEMA':'test_unrelated', 'TURB_DB_SCHEMA':'test_unrelated'}):
                receipt = settlements.submit_intent(intent,domain=self.domain)
                self.assertEqual('success',receipt['status'])
                with common.settlement_scope(self.domain):
                    self.assertEqual(operation_schema, common._schema_name())
                    self.assertEqual(self.schema, postgres.schema_name())
                    self.assertIsNotNone(record_fixtures.snapshot_account(account_id))
                with postgres.connect() as conn:
                    # Supplied tuple-row connection must be supported.
                    self.assertTrue(settlements.cleanup_blocks_permit(
                        origin['permit_id'],origin['execution_id'],domain=self.domain,conn=conn))
                self.assertEqual(receipt['receipt_id'],settlements.read_receipt(intent,domain=self.domain)['receipt_id'])

    def test_original_managed_target_lock_and_single_fact_after_bulk_domain_change(self):
        from core.storage import records
        from core.storage.operations import bulk, bulk_schema
        from tests.bulk.test_bulk_storage import BulkStorageTests
        from psycopg.errors import LockNotAvailable, QueryCanceled
        lifecycle.reset_bulk_readiness()
        lifecycle.initialize_bulk_store()
        account_id = record_fixtures.create_account({'email':'managed-origin@example.test'})
        with patch('core.bulk_operations.catalog.capture_settings',
                   return_value={'config_revision':'test-v1','effective_settings':{}}):
            selection = bulk.create_selection(request_key=uuid.uuid4().hex,
                source={'kind':'ids','ids':[account_id]},operation_key='plan_check',
                parameters={},config_revision='test-v1')
            selection = bulk.freeze_selection(selection['id'])
            batch = bulk.create_batch(request_key=uuid.uuid4().hex,selection_id=selection['id'],
                selection_revision=1,operation_key='plan_check',parameters={},config_revision='test-v1',
                max_concurrency=1)
            bulk.process_batch(batch['id'],lambda conn,targets,context:
                BulkStorageTests.submitter(self,conn,targets,context))
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f'''UPDATE {common._table('operation_runs')} run
                    SET data=run.data || jsonb_build_object('bulk_target_round_id',link.target_round_id)
                    FROM {common._table('operation_batch_run_links')} link
                    WHERE link.run_id=run.id AND run.batch_id=%s''',(batch['id'],))
            cur.execute(f'''SELECT task.*,link.target_round_id FROM {common._table('operation_tasks')} task
                    JOIN {common._table('operation_batch_run_links')} link ON link.task_id=task.id
                    WHERE task.batch_id=%s''',(batch['id'],))
            task = dict(cur.fetchone())
        task,run,origin = self._claim(task)
        target_id = int(task['target_round_id'])
        intent = self._intent(origin)
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f"SELECT source_revision FROM {common._table('operation_batch_target_rounds')} WHERE id=%s",(target_id,))
            before = int(cur.fetchone()['source_revision'])
        with patch.object(bulk_schema,'_READY_KEY','another-domain-is-now-initialized'):
            with postgres.connect(row_factory=dict_row) as locker,locker.cursor() as cur:
                cur.execute(f"SELECT id FROM {common._table('operation_batch_target_rounds')} WHERE id=%s FOR UPDATE",(target_id,))
                with self.assertRaises((LockNotAvailable,QueryCanceled,TimeoutError)):
                    settlements.submit_intent(intent,domain=self.domain,deadline=time.monotonic()+0.15)
            first = settlements.submit_intent(intent,domain=self.domain)
            again = settlements.submit_intent(intent,domain=self.domain)
        self.assertEqual(first['receipt_id'],again['receipt_id'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f"SELECT source_revision,chain_state FROM {common._table('operation_batch_target_rounds')} WHERE id=%s",(target_id,))
            target = cur.fetchone()
            self.assertEqual(before+1,int(target['source_revision']))
            self.assertEqual('closed',target['chain_state'])
            cur.execute(f'''SELECT count(*) n FROM {common._table('operation_projection_outbox')}
                    WHERE target_round_id=%s AND source_revision=%s AND event_kind='fact_changed' ''',(target_id,before+1))
            self.assertEqual(1,cur.fetchone()['n'])

    def test_settlement_stale_record_ready_never_initializes_under_business_locks(self):
        from core.storage import records
        account_id=record_fixtures.create_account({'email':'no-init-under-lock@example.test'})
        task=store.create_runtime_task(task_type='plan_check',account_id=account_id,
            email='no-init-under-lock@example.test',trigger='test',resource_family='unit')
        task,run,origin=self._claim(task)
        intent=self._intent(origin)
        with patch.object(records,'_READY_KEY','another-domain'), \
             patch.object(records,'init',side_effect=AssertionError('settlement replayed records migration')):
            result=settlements.submit_intent(intent,domain=self.domain,deadline=time.monotonic()+3)
        self.assertEqual('success',result['status'])

    def test_unmanaged_cancel_run_lock_does_not_invert_settlement_task_lock(self):
        import threading
        task,run,origin=self._claim()
        intent=self._intent(origin)
        worker_pid=[]
        ready=threading.Event()
        output=[]
        errors=[]
        real_fence=settlements._permit_fence
        def fence(cur,*args,**kwargs):
            result=real_fence(cur,*args,**kwargs)
            worker_pid.append(cur.connection.info.backend_pid)
            ready.set()
            return result
        def worker():
            try:
                output.append(settlements.submit_intent(intent,domain=self.domain,deadline=time.monotonic()+5))
            except BaseException as error:
                errors.append(error)
        with postgres.connect(row_factory=dict_row) as cancellation,cancellation.cursor() as cur:
            cur.execute(f"SELECT id FROM {common._table('operation_runs')} WHERE id=%s FOR UPDATE",(run['id'],))
            with patch.object(settlement_receipts,'_permit_fence',side_effect=fence):
                thread=threading.Thread(target=worker)
                thread.start()
                self.assertTrue(ready.wait(2),'settlement did not enter original permit fence')
                waiting=False
                until=time.monotonic()+2
                with postgres.connect(row_factory=dict_row) as observer,observer.cursor() as inspect:
                    while time.monotonic()<until:
                        inspect.execute("SELECT wait_event_type FROM pg_stat_activity WHERE pid=%s",(worker_pid[0],))
                        activity=inspect.fetchone()
                        if activity and activity['wait_event_type']=='Lock':
                            waiting=True
                            break
                        time.sleep(.01)
                self.assertTrue(waiting,'settlement did not wait on held native Run lock')
                # Native cancellation already owns Run and now needs Task.
                # Task-first settlement would hold this and form a cycle.
                cur.execute(f"SELECT id FROM {common._table('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT",(task['id'],))
            # Commit cancellation's lock scope before joining settlement.
        thread.join(6)
        self.assertFalse(thread.is_alive(),'settlement retained a native lock wait')
        if errors:
            raise errors[0]
        self.assertEqual('success',output[0]['status'])

    def test_startup_capability_and_actual_versions_fail_closed(self):
        from core.operations.settlement_contracts import OperationSettlementFenced
        self.assertEqual(1,settlements.verify_domain(self.domain)['schema_version'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f"UPDATE {common._table('operation_settlement_domains')} SET schema_version=999 WHERE domain_id=%s",(self.domain.domain_id,))
        with self.assertRaises(OperationSettlementFenced):
            settlements.verify_domain(self.domain)

    def test_scoped_native_create_split_business_schema_uses_initialized_account(self):
        from core.storage import records
        from tests.support_pg import drop_schema
        operation_schema=self.schema+'_create'
        self.addCleanup(drop_schema,operation_schema)
        account_id=record_fixtures.create_account({'email':'scoped-create@example.test',
            'access_token':'private-reference'})
        with patch.dict(os.environ,{'OPERATION_TASK_DB_SCHEMA':operation_schema}):
            lifecycle.reset_operation_readiness()
            lifecycle.initialize_operation_store()
            domain=self._domain(operation_schema,self.schema)
        with common.settlement_scope(domain,deadline=time.monotonic()+3), \
             patch.object(records,'init',side_effect=AssertionError('scoped native create triggered DDL')), \
             patch.dict(os.environ,{'TURB_DB_SCHEMA':'test_wrong_current','OPERATION_TASK_DB_SCHEMA':'test_wrong_current'}):
            created=store.create_runtime_task(task_type='plan_check',account_id=account_id,
                email='scoped-create@example.test',idempotency_key='scoped-native-create')
        self.assertEqual(account_id,created['run']['account_id'])
        with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
            cur.execute(f'SELECT account_id FROM "{operation_schema}"."operation_tasks" WHERE id=%s',
                        (created['id'],))
            self.assertEqual(account_id,cur.fetchone()['account_id'])
