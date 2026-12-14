"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("token_refresh_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def submission_rollback_leaves_no_run_or_live_stage_facts_1():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')}")
    return cur.fetchone()




def historical_receipt_failure_matches_counts_filters_and_retry_members_facts_3(target):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT outcome FROM {store._table('operation_batch_target_rounds')} WHERE id=%s", (target["target_round_id"],))
    return cur.fetchone()
