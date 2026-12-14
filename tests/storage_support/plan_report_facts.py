"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import bulk_common as common
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("plan_report_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with common.connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def attach_facts_1(state, target, uid):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_tasks')}
              (task_uuid,source_system,source_id,batch_id,task_type,target_type,requested_action,status)
              VALUES (%s,'bulk_report_test',%s,%s,'plan_check','account','plan_check',%s) RETURNING id""",
                        (uid, uid, target["batch_id"], state))
    return cur.fetchone()


def attach_facts_2(ended, started, state, summary, target, task_id, uid):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_runs')}
              (run_uuid,task_id,run_no,source_system,source_id,batch_id,status,started_at,completed_at,result_summary)
              VALUES (%s,%s,1,'bulk_report_test',%s,%s,%s,%s,%s,%s::jsonb) RETURNING id""",
                        (uid, task_id, uid, target["batch_id"], state, started, ended, common.dumps(summary or {})))
    return cur.fetchone()


def attach_facts_3(generation, relation, run_id, target, task_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_batch_run_links')}
              (target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (target["id"], task_id, run_id, task_id, run_id, "plan_check", generation, relation))


def attach_facts_4(ended, started, state, target):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""UPDATE {common.table('operation_batch_target_rounds')}
                  SET outcome=%s,chain_started_at=%s,chain_closed_at=%s WHERE id=%s""",
                            (state, started, ended, target["id"]))




def report_endpoint_readonly_authenticated_and_conditional_facts_6():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT count(*) AS n FROM {common.table('operation_runs')}")
    return cur.fetchone()
