"""Offline integrity tests and explicitly gated original-native PG regressions.

Only the root exclusive DB slot may set SETTLEMENT_DB_TESTS=1. Merely importing
this file never probes a database or imports tests.support_pg.
"""
from __future__ import annotations
import os
import time
import unittest
import hashlib
import json
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

from core.operations.settlement_contracts import SettlementDomain, seal_intent, OperationSettlementConflict
from core.storage.operations import common, settlements, settlement_cleanup_queue, settlement_cleanup_worker
from core.storage.operations import settlement_receipts, settlement_reconciliation
from tests.operations.settlement_store_offline_support import _UNIT_DOMAIN_ID, make_intent
from tests.operations.settlement_store_offline_receipts_cases import OfflineReceiptCases
from tests.operations.settlement_store_offline_cleanup_cases import OfflineCleanupCases
from tests.operations.settlement_store_offline_context_cases import OfflineContextCases
from tests.storage_support import record_fixtures


class SettlementStoreOfflineTests(OfflineReceiptCases, OfflineCleanupCases, OfflineContextCases, unittest.TestCase):
    domain = SettlementDomain('postgresql://unit.invalid/not-contacted', 'test_origin', 'test_origin', _UNIT_DOMAIN_ID)


if os.getenv('SETTLEMENT_DB_TESTS') == '1':
    # Deliberate opt-in is required in addition to the repository test DB guard.
    from tests.support_pg import PostgresTestCase
    from core.storage.operations import store, schema, permits, legacy_task_store
    from core.storage import postgres
    from psycopg.rows import dict_row
    import uuid

    from tests.operations.settlement_store_native_sms_cases import NativeSmsCases
    from tests.operations.settlement_store_native_transactions_cases import NativeTransactionCases
    from tests.operations.settlement_store_native_generations_cases import NativeGenerationCases
    from tests.operations.settlement_store_native_domains_cases import NativeDomainCases
    from tests.operations.settlement_store_native_dispositions_cases import NativeDispositionCases

    class SettlementStorePostgresTests(
        NativeSmsCases,
        NativeTransactionCases,
        NativeGenerationCases,
        NativeDomainCases,
        NativeDispositionCases,
        PostgresTestCase,
    ):
        def setUp(self):
            # Legacy schemas are captured at import, before joint collection
            # selects this class's temporary PostgreSQL schema.
            self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
            self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
            legacy_task_store.init()
            store.reset_ready()
            store.init()
            self.domain = self._domain(self.schema, self.schema)

        def _domain(self, operation_schema, permit_schema):
            target = postgres.database_url()
            return SettlementDomain(target, operation_schema, permit_schema,
                settlements._digest([target,operation_schema,permit_schema]))

        def _claim(self, task=None, execution=None):
            task = task or store.create_runtime_task(task_type='plan_check', account_id=None,
                    email='settlement@example.test', trigger='test', resource_family='unit')
            run = task.get('run') or store.get_run(int(task['last_run_id']))
            execution = execution or uuid.uuid4().hex
            store.claim_run(int(run['id']),execution_id=execution,worker_pid=os.getpid())
            permit_id = uuid.uuid4().hex
            ticket = {'version':1,'domain_id':self.domain.domain_id,'operation_schema':self.domain.operation_schema,
                'permit_schema':self.domain.permit_schema,'run_id':int(run['id']),'run_uuid':run['run_uuid'],
                'task_id':int(run['task_id']),'execution_id':execution,'permit_id':permit_id,
                'ticket_id':uuid.uuid4().hex,'owner':permits.current_owner()}
            with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
                cur.execute(f'''INSERT INTO {permits._permit_table(self.domain.permit_schema)}
                    (permit_id,execution_key,execution_id,run_id,task_type,owner,metadata)
                    VALUES (%s,%s,%s,%s,'plan_check',%s::jsonb,%s::jsonb)''',
                    (permit_id,permit_id,execution,int(run['id']),settlements._json(ticket['owner']),
                     settlements._json({'settlement_ticket':ticket})))
            return task,run,{**ticket,'lease_requirement':'accountless' if run.get('account_id') is None else 'not_acquired'}

        def _intent(self, origin, *, kind='terminal', **payload):
            return seal_intent(kind=kind,origin=origin,payload=payload or {'status':'success'})

        def _leased_claim(self, *, task_type='plan_check', data=None):
            from core.storage import records
            account_id=record_fixtures.create_account({'email':f'fault-{uuid.uuid4().hex}@example.test'})
            task=store.create_runtime_task(task_type=task_type,account_id=account_id,
                email=f'fault-{account_id}@example.test',trigger='test',resource_family='unit',data=data)
            task,run,origin=self._claim(task)
            token=store.acquire_account_lease(account_id=account_id,run_id=run['id'],resource_family='unit')
            self.assertTrue(token)
            return task,run,{**origin,'lease_token':token,'lease_requirement':'final'}

        def _execution_snapshot(self, task_id, run_id):
            """Exact current generation facts; excludes mutable DB statistics."""
            with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
                result={}
                for key,sql,args in (
                    ('task',f"SELECT * FROM {common._table('operation_tasks')} WHERE id=%s",(task_id,)),
                    ('run',f"SELECT * FROM {common._table('operation_runs')} WHERE id=%s",(run_id,)),
                    ('events',f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id",(run_id,)),
                    ('leases',f"SELECT * FROM {common._table('account_operation_leases')} WHERE run_id=%s ORDER BY lease_token",(run_id,)),
                    ('resources',f"SELECT * FROM {common._table('operation_resources')} WHERE run_id=%s ORDER BY id",(run_id,)),
                    ('permits',f"SELECT * FROM {permits._permit_table(self.domain.permit_schema)} WHERE run_id=%s ORDER BY permit_id",(run_id,)),
                ):
                    cur.execute(sql,args)
                    result[key]=list(cur.fetchall())
                return result

        def _transition_counts(self, run_id):
            with postgres.connect(row_factory=dict_row) as conn,conn.cursor() as cur:
                cur.execute(f'''SELECT
                    (SELECT count(*) FROM {common._table('operation_settlement_receipts')} WHERE run_id=%s) receipts,
                    (SELECT count(*) FROM {common._table('operation_events')} WHERE run_id=%s
                       AND (event_type='run.requeued' OR event_type IN
                         ('run.success','run.failed','run.cancelled','run.stopped','run.attention_required'))) transitions,
                    (SELECT count(*) FROM {common._table('operation_settlement_cleanup')} WHERE run_id=%s) cleanups''',
                    (run_id,run_id,run_id))
                return dict(cur.fetchone())
