"""停用邮件集合受理的调用者事务哨兵。"""
from contextlib import contextmanager

from core.storage import records
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


@contextmanager
def sentinel_transaction():
    require_isolated()
    with common._connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"UPDATE {records._qualified(records.ACCOUNTS)} SET data=data || %s::jsonb WHERE id=3",
            ('{"caller_write": true}',),
        )
        token = common._SETTLEMENT_CONNECTION.set(connection)
        try:
            yield
        finally:
            common._SETTLEMENT_CONNECTION.reset(token)
