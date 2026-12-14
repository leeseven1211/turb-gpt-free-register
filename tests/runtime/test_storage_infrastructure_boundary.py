"""基础设施存储边界：探针不建表、会话不重取、事务不泄露连接。"""
from contextlib import contextmanager
import importlib
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from tests.runtime.test_instance_owner import FakeConnection


class InfrastructureBoundaryTests(unittest.TestCase):
    def test_readiness_uses_only_a_constant_read_and_sanitizes_failure(self):
        store = importlib.import_module('core.storage.readiness')
        statements = []
        class Cursor:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def execute(self, sql): statements.append(sql)
            def fetchone(self): return (1,)
        class Connection(Cursor):
            def cursor(self): return Cursor()
        with patch.object(store.postgres_store, 'database_url', return_value='configured'), \
                patch.object(store.postgres_store, 'connect', return_value=Connection()), \
                patch.object(store.postgres_store, 'ensure_schema', side_effect=AssertionError('DDL forbidden')):
            self.assertEqual(store.probe(), {'ok': True, 'status': 'ok'})
        self.assertEqual(statements, ['SELECT 1'])
        with patch.object(store.postgres_store, 'database_url', return_value='configured'), \
                patch.object(store.postgres_store, 'connect', side_effect=OSError('private-password')):
            self.assertEqual(store.probe(), {'ok': False, 'status': 'failed', 'error': 'OSError'})

    def test_lock_reuses_one_session_and_reports_loss_without_reacquiring(self):
        store = importlib.import_module('core.storage.instance_lock')
        conn = FakeConnection()
        calls = []
        def connect():
            calls.append(True)
            return conn
        lock = store.InstanceLock((1, -2), connector=connect)
        self.assertEqual(lock.acquire().backend_pid, 123)
        self.assertEqual(lock.verify(), '')
        conn.backend_pid = 456
        self.assertEqual(lock.verify(), 'owner_connection_lost')
        conn.closed = True
        self.assertEqual(lock.verify(), 'owner_connection_lost')
        self.assertEqual(calls, [True])
        self.assertEqual(sum('pg_try_advisory_lock' in sql for sql, _ in conn.calls), 1)
        self.assertFalse(hasattr(lock, 'execute'))
        self.assertFalse(hasattr(lock, 'cursor'))
        lock.release()

    def test_configuration_scope_is_a_restricted_receipt_reader(self):
        store = importlib.import_module('core.storage.runtime_config')
        connection = object()
        @contextmanager
        def transaction(): yield connection
        with patch.object(store, 'transaction', transaction), \
                patch.object(store, 'current_revision', return_value=19) as revision:
            with store.submission_scope() as batch:
                self.assertFalse(hasattr(batch, 'cursor'))
                self.assertFalse(hasattr(batch, 'execute'))
                self.assertEqual(batch.current_revision(), 19)
        revision.assert_called_once_with(conn=connection)

    def test_native_delivery_returns_empty_on_missing_corrupt_and_wrong_schema(self):
        from core.storage.native_delivery import read_accounts
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'delivery.db'
            self.assertEqual(read_accounts(path), [])
            path.write_text('invalid SQLite delivery', encoding='utf-8')
            self.assertEqual(read_accounts(path), [])
            path.write_bytes(b'')
            self.assertEqual(read_accounts(path), [])



if __name__ == '__main__': unittest.main()
