"""许可初始化缓存的离线连接替身；不访问业务数据库。"""
from contextlib import ExitStack, contextmanager
from threading import RLock
from unittest.mock import MagicMock, patch
from core.storage.operations import permits, schema
from core.storage.orm import runtime_access as entities


class Probe:
    def __init__(self, stack):
        self.schema, self.database, self.pid = "test_ready", "isolated-ready-database", 100
        self.connection = MagicMock()
        self.connection.autocommit = False
        self.connection.__enter__.return_value = self.connection
        self.cursor = self.connection.cursor.return_value.__enter__.return_value
        self.cursor.fetchone.return_value = (None,)
        self.ensure = stack.enter_context(patch.object(permits.postgres, "ensure_schema"))
        self.connect = stack.enter_context(patch.object(permits.postgres, "connect", return_value=self.connection))
        stack.enter_context(patch.object(permits.postgres, "database_url", lambda: self.database))
        stack.enter_context(patch.object(permits.postgres, "schema_name", lambda: self.schema))
        stack.enter_context(patch.object(permits.postgres, "qualified", lambda name: f"{self.schema}.{name}"))
        stack.enter_context(patch.object(entities, "change", return_value=1))
        stack.enter_context(patch.object(permits, "_READY", set()))
        stack.enter_context(patch.object(permits, "_READY_LOCK", RLock()))
        stack.enter_context(patch.object(permits.os, "getpid", lambda: self.pid))

    def ready(self):
        permits.ensure_tables()
        self.connect.reset_mock()
        self.ensure.reset_mock()

    def calls(self):
        return self.ensure.call_count, self.connect.call_count

    def reset(self):
        with patch("core.storage.operations.store.clear_facet_cache"):
            schema.reset_operation_ready()

    def warm_without_lock_or_io(self):
        class RejectedLock:
            def __enter__(self):
                raise AssertionError("热路径不应获取初始化锁")

            def __exit__(self, *args):
                pass
        with patch.object(permits, "_READY_LOCK", RejectedLock()):
            permits.ensure_tables()

    def failed_once(self):
        self.connection.__exit__.side_effect = RuntimeError("合成初始化提交失败")
        try:
            permits.ensure_tables()
        except RuntimeError:
            pass
        self.connection.__exit__.side_effect = None
        permits.ensure_tables()


@contextmanager
def probe():
    with ExitStack() as stack:
        yield Probe(stack)


def ensure():
    permits.ensure_tables()
