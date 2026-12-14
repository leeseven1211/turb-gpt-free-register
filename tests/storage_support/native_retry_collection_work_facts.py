"""固定领域调用在原真实事务内执行；不向用例传递数据库句柄。"""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from core.bulk_operations import adapters
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_handles = ContextVar("native_retry_collection_work_facts", default=None)


@contextmanager
def transaction_1():
    require_isolated()
    with store._connect() as conn, nullcontext() as cur:
        token = _handles.set((conn, cur))
        try:
            yield
        finally:
            _handles.reset(token)


def five_hundred_and_one_retries_split_all_recordset_writes_work_1(targets, value_3):
    require_isolated()
    conn, cur = _handles.get()
    return adapters.submit_chunk(conn, targets, value_3)




def twenty_parent_retries_reconcile_without_per_target_sql_or_savepoints_work_3(targets, value_3):
    require_isolated()
    conn, cur = _handles.get()
    return adapters.submit_chunk(conn, targets, value_3)




def twenty_password_handoffs_reconcile_without_per_target_sql_or_savepoints_work_5(targets, value_3):
    require_isolated()
    conn, cur = _handles.get()
    return adapters.submit_chunk(conn, targets, value_3)
