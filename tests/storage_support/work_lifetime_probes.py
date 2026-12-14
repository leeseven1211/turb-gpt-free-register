"""仅合成工作单元的生存期探针；不向调用者提供实际连接。"""
from unittest.mock import MagicMock
from core.storage.operations.admission_work import _callback
from core.storage.operations.bulk_work import _connection


def expired_admission_work():
    captured = []
    _callback(lambda work: captured.append(work), MagicMock())
    return captured


def expire(work):
    work._invalidate()


def reject_expired_bulk_connection(work):
    return _connection(work)
