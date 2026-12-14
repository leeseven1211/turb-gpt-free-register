"""原生数据库域、批量投影、账号锁及启动保护用例。"""
from __future__ import annotations
from core.storage.operations.bulk_selection_freeze import freeze_account_selection

import os
import time
from unittest.mock import patch
from core.storage.operations import common, settlements
from core.storage.operations import store
from core.storage import postgres
import uuid
from tests.storage_support import record_fixtures
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import settlement_store_native_domains_cases_isolated_facts as isolated_facts
from tests.storage_support import settlement_domain_probes as probes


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
                self.assertTrue(probes.borrowed_cleanup_blocks(origin, self.domain))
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
            selection = freeze_account_selection(selection['id'])
            batch = bulk.create_batch(request_key=uuid.uuid4().hex,selection_id=selection['id'],
                selection_revision=1,operation_key='plan_check',parameters={},config_revision='test-v1',
                max_concurrency=1)
            probes.process_batch(batch["id"])
        with isolated_facts.transaction_1():
            isolated_facts.read_or_mutate_1(batch)
            observed_database_2 = isolated_facts.read_or_mutate_2(batch)
            task = dict(observed_database_2)
        task,run,origin = self._claim(task)
        target_id = int(task['target_round_id'])
        intent = self._intent(origin)
        with isolated_facts.transaction_2():
            observed_database_4 = isolated_facts.read_or_mutate_4(target_id)
            before = int(observed_database_4['source_revision'])
        with patch.object(bulk_schema,'_READY_KEY','another-domain-is-now-initialized'):
            with probes.target_lock(target_id):
                with self.assertRaises((LockNotAvailable,QueryCanceled,TimeoutError)):
                    settlements.submit_intent(intent,domain=self.domain,deadline=time.monotonic()+0.15)
            first = settlements.submit_intent(intent,domain=self.domain)
            again = settlements.submit_intent(intent,domain=self.domain)
        self.assertEqual(first['receipt_id'],again['receipt_id'])
        with isolated_facts.transaction_3():
            observed_database_6 = isolated_facts.read_or_mutate_6(target_id)
            target = observed_database_6
            self.assertEqual(before+1,int(target['source_revision']))
            self.assertEqual('closed',target['chain_state'])
            observed_database_7 = isolated_facts.read_or_mutate_7(before, target_id)
            self.assertEqual(1,observed_database_7['n'])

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
        def worker():
            try:
                output.append(settlements.submit_intent(intent,domain=self.domain,deadline=time.monotonic()+5))
            except BaseException as error:
                errors.append(error)
        with probes.cancellation_lock(run["id"]) as cancellation:
            with probes.observe_permit_fence(worker_pid, ready):
                thread=threading.Thread(target=worker)
                thread.start()
                self.assertTrue(ready.wait(2),'settlement did not enter original permit fence')
                waiting=False
                until=time.monotonic()+2
                with isolated_facts.transaction_5():
                    while time.monotonic()<until:
                        observed_database_11 = isolated_facts.read_or_mutate_11(worker_pid)
                        activity=observed_database_11
                        if activity and activity['wait_event_type']=='Lock':
                            waiting=True
                            break
                        time.sleep(.01)
                self.assertTrue(waiting,'settlement did not wait on held native Run lock')
                # Native cancellation already owns Run and now needs Task.
                # Task-first settlement would hold this and form a cycle.
                cancellation.task_lock(task["id"])
            # Commit cancellation's lock scope before joining settlement.
        thread.join(6)
        self.assertFalse(thread.is_alive(),'settlement retained a native lock wait')
        if errors:
            raise errors[0]
        self.assertEqual('success',output[0]['status'])

    def test_startup_capability_and_actual_versions_fail_closed(self):
        from core.operations.settlement_contracts import OperationSettlementFenced
        self.assertEqual(1,settlements.verify_domain(self.domain)['schema_version'])
        with isolated_facts.transaction_4():
            isolated_facts.read_or_mutate_9(self.domain)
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
        self.assertEqual(account_id, probes.split_task_account(operation_schema, created["id"]))
