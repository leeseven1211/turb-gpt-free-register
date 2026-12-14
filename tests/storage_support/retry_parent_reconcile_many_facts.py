"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("retry_parent_reconcile_many_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def twenty_parent_reopens_are_collection_and_preserve_old_terminal_audit_facts_1(pairs):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""SELECT t.id,t.status,t.target_status,t.current_stage,t.error_code,t.completed_at,
                    t.next_actions,r.id AS run_id,r.run_no,r.status AS run_status,r.result_summary,
                    old.id AS old_run_id,old.status AS old_status,old.result_summary AS old_summary
                FROM {store._table('operation_tasks')} t
                JOIN {store._table('operation_runs')} r ON r.id=t.last_run_id
                JOIN {store._table('operation_runs')} old ON old.task_id=t.id AND old.run_no=1
                WHERE t.id=ANY(%s) ORDER BY t.id""", ([parent["id"] for parent, _ in pairs],))
    return cur.fetchall()


def twenty_parent_reopens_are_collection_and_preserve_old_terminal_audit_facts_2(pairs):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""SELECT event_type,count(*) AS n FROM {store._table('operation_events')}
                WHERE task_id=ANY(%s) AND event_type IN ('run.waiting','task.waiting_for_child')
                GROUP BY event_type ORDER BY event_type""", ([parent["id"] for parent, _ in pairs],))
    return cur.fetchall()




def concurrent_parent_generation_change_is_not_overwritten_facts_4(parent):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT last_run_id,status FROM {store._table('operation_tasks')} WHERE id=%s", (parent["id"],))
    return cur.fetchone()


def concurrent_parent_generation_change_is_not_overwritten_facts_5(parent):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')} WHERE task_id=%s", (parent["id"],))
    return cur.fetchone()




def parent_write_failure_rolls_back_new_run_and_task_projection_facts_7(parent):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT last_run_id,status FROM {store._table('operation_tasks')} WHERE id=%s", (parent["id"],))
    return cur.fetchone()


def parent_write_failure_rolls_back_new_run_and_task_projection_facts_8(parent):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {store._table('operation_runs')} WHERE task_id=%s", (parent["id"],))
    return cur.fetchone()
