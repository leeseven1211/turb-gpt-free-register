"""固定领域调用在原真实事务内执行；不向用例传递数据库句柄。"""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from core.bulk_operations import adapters
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_handles = ContextVar("bulk_adapters_work_facts", default=None)


@contextmanager
def transaction_1():
    require_isolated()
    with store._connect() as conn, nullcontext() as cur:
        token = _handles.set((conn, cur))
        try:
            yield
        finally:
            _handles.reset(token)


def busy_account_is_blocker_not_owned_work_1(value_2, value_3):
    require_isolated()
    conn, cur = _handles.get()
    return adapters.submit_chunk(conn, value_2, value_3)




def hundred_plan_targets_have_bounded_domain_sql_work_3(value_2, value_3):
    require_isolated()
    conn, cur = _handles.get()
    return adapters.submit_chunk(conn, value_2, value_3)
