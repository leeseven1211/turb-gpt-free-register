"""离线数据库域与初始化、账号锁边界用例。"""
from __future__ import annotations

import os
from unittest.mock import MagicMock, patch
from core.storage.operations import common
from tests.storage_support import settlement_orm_boundary as offline_orm


class OfflineContextCases:
    def test_context_domain_is_local_and_restored_without_environment_mutation(self):
        from core.storage import postgres
        before = dict(os.environ)
        with patch.object(postgres, 'connect') as connect:
            with common.settlement_scope(self.domain, deadline=123):
                self.assertEqual(common._schema_name(), 'test_origin')
                common._connect()
                self.assertEqual(connect.call_args.args[0], self.domain.database_url)
                self.assertEqual(connect.call_args.kwargs['deadline'], 123)
                self.assertEqual(postgres.schema_name(), 'test_origin')
            self.assertIsNone(common.current_settlement_domain())
        self.assertEqual(before, dict(os.environ))

    def test_initialized_account_lock_never_calls_records_migration(self):
        from core.storage import records
        cur=MagicMock()
        offline_orm.bind_cursor(cur)
        cur.fetchone.return_value={'id':4,'email':'unit@example.test','data':{}}
        with common.settlement_scope(self.domain), \
             patch.object(records,'init',side_effect=AssertionError('unexpected records DDL')):
            account=offline_orm.initialized_account_lock(cur,4,for_update=True)
        self.assertEqual(4,account['id'])
        self.assertIn('FOR UPDATE',cur.execute.call_args.args[0])

    def test_native_create_under_captured_scope_never_initializes_records(self):
        from core.storage.operations import runtime
        from core.storage import records
        conn=MagicMock()
        cur=conn.cursor.return_value.__enter__.return_value
        offline_orm.bind_connection(conn)
        latest_sql=[]
        def execute(sql,params=None):
            latest_sql.append(str(sql))
        def fetchone():
            if 'registered_accounts' in latest_sql[-1]:
                return {'id':4,'email':'original@example.test','deactivated':False,
                        'data':{'access_token':'private-account-reference'}}
            return {'id':9,'task_uuid':'created','parent_task_id':None}
        cur.execute.side_effect=execute
        cur.fetchone.side_effect=fetchone
        with common.settlement_scope(self.domain), \
             patch.object(records,'init',side_effect=AssertionError('scoped create triggered records migration')), \
             patch.object(runtime,'_insert_runtime_run',return_value={'id':11,'task_id':9}), \
             patch('core.bulk_operations.execution.source_run_for_creation',return_value=None):
            created=runtime.create_runtime_task(task_type='plan_check',account_id=4,
                email='original@example.test',conn=conn)
        self.assertEqual(11,created['run']['id'])
        account_queries=[sql for sql in latest_sql if 'registered_accounts' in sql]
        self.assertEqual(1,len(account_queries))
        self.assertIn('test_origin.registered_accounts',account_queries[0].replace('"',''))
        self.assertIn('FOR UPDATE',account_queries[0])
