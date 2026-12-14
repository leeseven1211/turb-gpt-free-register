"""固定领域调用在原真实事务内执行；不向用例传递数据库句柄。"""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from core.bulk_operations import adapters
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_handles = ContextVar("token_refresh_work_facts", default=None)


@contextmanager
def transaction_1():
    require_isolated()
    with store._connect() as conn, nullcontext() as cur:
        token = _handles.set((conn, cur))
        try:
            yield
        finally:
            _handles.reset(token)


def hundred_refresh_targets_use_bounded_domain_sql_work_1(targets, value_3):
    require_isolated()
    conn, cur = _handles.get()
    return adapters.submit_chunk(conn, targets, value_3)
