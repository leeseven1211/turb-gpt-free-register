"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from contextlib import contextmanager
from psycopg.types.json import Jsonb
from core.storage.operations import bulk_common as common, store
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("partial_counts_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def add_source_facts_1(target, unique):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_tasks')}
              (task_uuid,source_system,source_id,batch_id,task_type,target_type,requested_action)
              VALUES (%s,'partial_counts_test',%s,%s,'plan_check','account','plan_check') RETURNING id""",
                        (unique, unique, target["batch_id"]))
    return cur.fetchone()


def add_source_facts_2(summary, target, task_id, unique):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_runs')}
              (run_uuid,task_id,run_no,source_system,source_id,batch_id,status,result_summary)
              VALUES (%s,%s,1,'partial_counts_test',%s,%s,'attention_required',%s) RETURNING id""",
                        (unique, task_id, unique, target["batch_id"], Jsonb(summary)))
    return cur.fetchone()


def add_source_facts_3(detached, generation, relation, run_id, target, task_id, unique):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""INSERT INTO {common.table('operation_batch_run_links')}
              (target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,execution_generation,relation)
              VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                        (target["id"], None if detached else task_id, None if detached else run_id,
                         task_id, run_id, unique, generation, relation))
