"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("retry_registration_reconcile_many_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def projection_writer_and_reconcile_share_queue_then_batch_lock_order_facts_1(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"INSERT INTO {store._table('operation_projection_queue')} (batch_id) VALUES (%s)",
                        (batch["id"],))




def projection_writer_and_reconcile_share_queue_then_batch_lock_order_facts_3(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT status,dirty,worker_id FROM {store._table('operation_projection_queue')} WHERE batch_id=%s",
                        (batch["id"],))
    return cur.fetchone()




def batch_foreign_key_readers_do_not_block_queue_then_batch_reconciliation_facts_5(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"INSERT INTO {store._table('operation_projection_queue')} (batch_id) VALUES (%s)",
                        (batch["id"],))
