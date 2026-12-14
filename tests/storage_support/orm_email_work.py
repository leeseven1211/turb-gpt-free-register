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



def initialize_remail_orders():
    require_isolated()
    from core.storage.email import remail_orders
    return remail_orders.init()


def create_remail_intent(**values):
    require_isolated()
    from core.storage.email import remail_orders
    return remail_orders.create_intent(**values)


def claim_remail_submitting(acquisition_id, execution_token):
    require_isolated()
    from core.storage.email import remail_orders
    return remail_orders.claim_submitting(acquisition_id, execution_token)


def mark_remail_status(acquisition_id, status, **fences):
    require_isolated()
    from core.storage.email import remail_orders
    return remail_orders.mark_status(acquisition_id, status, **fences)


def parent_allocation_counts():
    require_isolated()
    from core.storage.email import allocation_records
    return allocation_records.parent_allocation_counts()
