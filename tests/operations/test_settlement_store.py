"""Offline integrity tests and explicitly gated original-native PG regressions.

Only the root exclusive DB slot may set SETTLEMENT_DB_TESTS=1. Merely importing
this file never probes a database or imports tests.support_pg.
"""
from __future__ import annotations
import os
import unittest
from unittest.mock import patch

from core.operations.settlement_contracts import SettlementDomain, seal_intent
from core.storage.operations import settlements
from tests.operations.settlement_store_offline_support import _UNIT_DOMAIN_ID
from tests.operations.settlement_store_offline_receipts_cases import OfflineReceiptCases
from tests.operations.settlement_store_offline_cleanup_cases import OfflineCleanupCases
from tests.operations.settlement_store_offline_context_cases import OfflineContextCases
from tests.storage_support import record_fixtures
from tests.storage_support import settlement_store_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import settlement_orm_boundary as offline_orm
from tests.storage_support import settlement_store_isolated_facts as isolated_facts
from tests.storage_support import proxy_expiry_snapshots as snapshots


class SettlementStoreOfflineTests(OfflineReceiptCases, OfflineCleanupCases, OfflineContextCases, unittest.TestCase):
    def setUp(self):
        self.enterContext(offline_orm.compiled_boundary())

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
            lifecycle.reset_operation_readiness()
            lifecycle.initialize_operation_store()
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
            with isolated_facts.transaction_1():
                isolated_facts.read_or_mutate_1(execution, self.domain, permit_id, run, ticket)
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
            return snapshots.execution_snapshot(task_id, run_id, self.domain.permit_schema)

        def _transition_counts(self, run_id):
            with facts.scope_1():
                observed_1 = facts._transition_counts_facts_1(run_id)
                return dict(observed_1)
