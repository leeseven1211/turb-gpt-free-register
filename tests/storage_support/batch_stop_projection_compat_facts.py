"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated



def _snapshot_facts(task_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT batch_id,parent_task_id,root_task_id,attempt_id,account_id,
                email_snapshot,status,target_status,current_stage,last_run_id,next_actions,
                error_category,error_code,error_message,completed_at,data
            FROM {store._table('operation_tasks')} WHERE id=%s""", (task_id,))
        return dict(cur.fetchone())


def _same_root_last_run_fixture(old_state, task):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status=%s WHERE id=%s",
                    (old_state, task["last_run_id"]))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s WHERE id=%s",
                    (old_state, task["id"]))
