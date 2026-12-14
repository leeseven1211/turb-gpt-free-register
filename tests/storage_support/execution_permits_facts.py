"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage import postgres
from core.storage.operations import common as operation_common
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("execution_permits_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def claim_failure_rolls_back_its_business_write_facts_1():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"CREATE TABLE {postgres.qualified('permit_claim_probe')} (id INTEGER)")




def claim_failure_rolls_back_its_business_write_facts_3():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) FROM {postgres.qualified('permit_claim_probe')}")
    return cur.fetchone()




def native_running_callback_rejects_future_rollback_after_cancel_facts_5(execution):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*),min(transition_kind) FROM {operation_common._table('operation_settlement_receipts')} "
                        "WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
    return cur.fetchone()


def reject_after_probe_write(work, execution_id):
    """固定认领回调只向合成探针表写一行，随后拒绝以独立核验原事务回滚。"""
    require_isolated()
    from core.storage.operations.admission_work import AdmissionWork
    connection = work._AdmissionWork__connection if isinstance(work, AdmissionWork) else work
    with connection.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres.qualified('permit_claim_probe')} VALUES (1)")
    return None


@contextmanager
def worker_policy_write():
    """保留策略写入与放行前阻塞之间的同一个真实事务。"""
    require_isolated()
    from core.storage import runtime_config
    with runtime_config.transaction() as connection:
        runtime_config.write_values({"GLOBAL_TASK_WORKERS": "1"}, conn=connection, source="test")
        yield
