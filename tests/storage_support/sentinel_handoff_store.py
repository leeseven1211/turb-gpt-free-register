"""Sentinel 受理的离线事务替身，编译真实 ORM 语句并禁止建立连接。"""
import unittest
from unittest.mock import Mock, patch

from core.storage import postgres
from core.storage.operations import runtime, sentinel_checks
from tests.storage_support.orm_runtime import statement_session


class FakeCursor:
    def __init__(self, connection):
        self.connection = connection

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def execute(self, sql, args):
        self.connection.queries.append((sql, args))

    def fetchone(self):
        return self.connection.active


class FakeConnection:
    def __init__(self):
        self.active = None
        self.queries = []
        self.events = []
        self.in_transaction = False

    def cursor(self):
        return FakeCursor(self)

    def __enter__(self):
        self.in_transaction = True
        self.events.append("begin")
        return self

    def __exit__(self, kind, *args):
        self.events.append("rollback" if kind else "commit")
        self.in_transaction = False


class SentinelStoreFixture(unittest.TestCase):
    def setUp(self):
        self.conn = FakeConnection()
        self.store = sentinel_checks
        self.key = "a" * 64
        self.schema = type("Schema", (), {"init_operation_schema": Mock()})()

        def lock(connection, name):
            self.assertIs(self.conn, connection)
            self.assertTrue(connection.in_transaction)
            connection.events.append(("lock", name))

        for guard in (
            patch.object(postgres, "connect", side_effect=AssertionError("禁止真实数据库连接")),
            patch.object(sentinel_checks.common, "_connect", return_value=self.conn),
            patch.object(sentinel_checks.records, "advisory_xact_lock", side_effect=lock),
            patch.object(sentinel_checks.schema, "init_operation_schema", self.schema.init_operation_schema),
            patch("core.storage.orm.operation_commands.operation_session", statement_session),
        ):
            guard.start()
            self.addCleanup(guard.stop)

    def assert_retry_uses_original_transaction(self, work):
        self.assertTrue(self.conn.in_transaction)
        self.assertEqual(("lock", "sentinel-maintenance:" + self.key), self.conn.events[-1])
        with patch.object(runtime, "retry_runtime_task", return_value={"id": 9}) as retry:
            self.assertEqual({"id": 9}, work.retry_runtime_task(5, trigger="manual_retry"))
            retry.assert_called_once_with(5, trigger="manual_retry", conn=self.conn)

    def read_after_schema_initialization(self):
        def connect():
            self.schema.init_operation_schema.assert_called_once_with()
            return self.conn
        with patch.object(sentinel_checks.common, "_connect", side_effect=connect):
            return sentinel_checks.active_check(self.key)
