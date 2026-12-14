"""固定领域调用在原真实事务内执行；不向用例传递数据库句柄。"""
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from core.storage.operations import bulk, bulk_common as common
from tests.storage_support.isolation import require_isolated

_handles = ContextVar("bulk_storage_work_facts", default=None)


@contextmanager
def transaction_1():
    require_isolated()
    with common.connect() as conn, nullcontext() as cur:
        token = _handles.set((conn, cur))
        try:
            yield
        finally:
            _handles.reset(token)


def paused_queued_run_waits_while_started_chain_can_finish_work_1(first_run):
    require_isolated()
    conn, cur = _handles.get()
    return bulk.ensure_managed_claim(conn, first_run)
