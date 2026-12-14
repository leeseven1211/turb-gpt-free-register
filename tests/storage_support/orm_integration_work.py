"""集成修复 ORM 用例固定事务和借用现有连接的故障夹具。"""
from contextlib import contextmanager, nullcontext
from unittest.mock import patch
from core.storage import c2a, records, sub2api_monitor_admission
from tests.storage_support.isolation import require_isolated


@contextmanager
def borrowed_repair_transaction():
    require_isolated()
    with records.transaction() as connection:
        with patch.object(c2a.postgres, "connect", side_effect=lambda **kwargs: nullcontext(connection)):
            yield


class _MonitorWork:
    def __init__(self, connection):
        self._connection = connection

    def save_repairs(self, monitor_id, changes):
        return sub2api_monitor_admission.save_repairs(self._connection, monitor_id, changes)


@contextmanager
def monitor_transaction():
    require_isolated()
    with records.transaction() as connection:
        yield _MonitorWork(connection)
