"""准入公平性的固定离线游标事实，不建立真实数据库连接。"""
from contextlib import ExitStack, nullcontext
import re
from unittest.mock import patch
from tests.storage_support.offline_orm_statements import compiled_boundary
from core.storage.operations import permits


def admit(*, occupied=0, policy_blocks=(), last_type='', active=False):
    scopes = [{'kind': 'global', 'key': 'deployment', 'limit': 4}]
    statements = []
    schema = 'test_admission_cursor_offline'
    tables = (
        'operation_execution_dispatch_cursor', 'operation_execution_requests',
        'operation_execution_permits', 'operation_execution_permit_scopes',
    )

    class Cursor:
        result = []

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def execute(self, query, params=None):
            sql = ' '.join(str(query).replace('\"', '').split())
            sql = sql.replace(' = ', '=').replace('::JSONB', '::jsonb')
            # The repository captures schema before its transaction. Keep
            # this SQL-only fixture independent of ambient schema scopes.
            for table in tables:
                sql = sql.replace(f"{schema}.{table}", table)
                sql = sql.replace(f"{table}.", "")
            sql = re.sub(r"::(?:VARCHAR|TEXT|INTEGER|BIGINT|SMALLINT)", "", sql)
            sql = sql.replace("execution_key, task_type, batch_key", "execution_key,task_type,batch_key")
            statements.append((sql, params))
            if sql.startswith(('SELECT s.scope_kind', 'SELECT scope_kind')):
                self.result = [{'scope_kind': 'global', 'scope_key': 'deployment', 'occupied': occupied}]
            elif sql.startswith(('SELECT 1 FROM operation_execution_permits', 'SELECT permit_id FROM operation_execution_permits')):
                self.result = [{'one': 1}] if active else []
            elif sql.startswith('SELECT task_type, batches'):
                self.result = [{'task_type': last_type, 'batches': {}}]
            elif sql.startswith('SELECT execution_key,task_type,batch_key'):
                self.result = [{'execution_key': f'request:{name}', 'task_type': name, 'batch_key': '',
                                'scopes': scopes, 'blocked_by': []}
                               for name in ('live_check', 'token_refresh')]
            else:
                self.result = []

        def fetchone(self):
            return self.result[0] if self.result else None

        def fetchall(self):
            return self.result

    class Connection(Cursor):
        def cursor(self, **_):
            cursor = Cursor()
            cursor.connection = self
            return cursor

        def transaction(self):
            return nullcontext()

    with ExitStack() as stack:
        stack.enter_context(compiled_boundary())
        stack.enter_context(patch.object(permits, 'ensure_tables'))
        stack.enter_context(patch.object(permits, 'admission_lock'))
        stack.enter_context(patch.object(permits.postgres, 'connect', return_value=Connection()))
        stack.enter_context(patch.object(permits.postgres, 'schema_name', return_value=schema))
        stack.enter_context(patch.object(permits.postgres, 'qualified', side_effect=lambda name: name))
        result = permits.try_admit(execution_key='request:live_check', task_type='live_check',
            execution_id='execution', run_id=12, batch_key='', owner={}, metadata={},
            policy=lambda conn: (scopes, 7, list(policy_blocks)),
            claim=lambda conn, execution_id: {'id': 12})
    return result, statements
