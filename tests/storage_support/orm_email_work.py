"""邮箱 ORM 集合事务，仅公开固定通用邮箱池命令。"""
from contextlib import contextmanager
from core.storage import records
from core.storage.email import collections
from tests.storage_support.isolation import require_isolated


class _CollectionWork:
    def __init__(self, connection):
        self._connection = connection

    def insert_generic_pool(self, payloads, *, conflict_key):
        require_isolated()
        if conflict_key != "email":
            raise ValueError("邮箱集合夹具只允许 email 冲突键")
        return collections.insert_many(self._connection, records.GENERIC_API_POOL, payloads, conflict_key=conflict_key)


@contextmanager
def collection_transaction():
    require_isolated()
    with records.transaction() as connection:
        yield _CollectionWork(connection)
