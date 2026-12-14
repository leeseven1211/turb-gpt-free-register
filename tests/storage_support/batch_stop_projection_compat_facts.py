"""固定领域的数据库准备与独立观测，仅供隔离测试。"""
from core.storage.operations import store, common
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

def stale_registration_task(identity):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {store._table('operation_tasks')}
                (task_uuid,source_system,source_id,task_type,target_type,requested_action,
                 status,target_status,email_snapshot,data)
            VALUES (%s,'registration_chains',%s,'registration','registration_attempt',
                    'registration','running','request_unknown','stale@example.test',
                    '{{"retained_fact":"keep"}}'::jsonb)
            RETURNING id""",
            (common._uuid("task", f"registration_chains:{identity}"), identity))
        task_id = cur.fetchone()["id"]
    return task_id


def child_task_without_run(identity):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {store._table('operation_tasks')}
                (task_uuid,source_system,source_id,task_type,target_type,requested_action,status)
            VALUES (%s,'registration_chains',%s,'codex_retry','registration_attempt',
                    'codex_retry','running') RETURNING id""",
            (common._uuid("task", f"registration_chains:{identity}"), identity))
        task_id = cur.fetchone()["id"]
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET root_task_id=id WHERE id=%s", (task_id,))
    return task_id


def run_source_id(run_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT source_id FROM {store._table('operation_runs')} WHERE id=%s", (run_id,))
        return cur.fetchone()['source_id']
