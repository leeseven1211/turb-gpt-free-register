"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("bulk_adapters_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def transaction_rollback_removes_run_and_account_queue_facts_1():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT COUNT(*) AS n FROM {store._table('operation_runs')}")
    return cur.fetchone()




def projected_management_target_keeps_selected_run_canonical_diagnostic_facts_3():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT id,task_id FROM {store._table('operation_runs')}")
    return cur.fetchone()




def actual_process_claim_finish_and_retry_keeps_task_identity_facts_5():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT id,task_id FROM {store._table('operation_runs')}")
    return cur.fetchone()




def missing_dependency_recovers_from_parent_handoff_without_duplicate_child_facts_7():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT id,task_id FROM {store._table('operation_runs')} ORDER BY id LIMIT 1")
    return cur.fetchone()




def missing_dependency_recovers_from_parent_handoff_without_duplicate_child_facts_9():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')}")
    return cur.fetchone()




def retention_skips_managed_history_and_still_cleans_old_ordinary_task_facts_11():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT id,task_id FROM {store._table('operation_runs')} ORDER BY id LIMIT 1")
    return cur.fetchone()




def actual_completion_child_and_continuation_stay_in_same_round_facts_13():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT id,task_id FROM {store._table('operation_runs')} ORDER BY id LIMIT 1")
    return cur.fetchone()




def actual_completion_child_and_continuation_stay_in_same_round_facts_15():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT l.*,r.data FROM {store._table('operation_batch_run_links')} l JOIN {store._table('operation_runs')} r ON r.id=l.run_id ORDER BY l.execution_generation")
    return cur.fetchall()




def batch_concurrency_is_enforced_by_real_permits_facts_17(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"UPDATE {store._table('operation_batch_controls')} SET desired_workers=1 WHERE batch_id=%s", (batch["id"],))
