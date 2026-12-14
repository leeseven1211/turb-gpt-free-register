"""历史批次统计的合成状态与独立 SQL 读数。"""
from contextlib import contextmanager
from contextvars import ContextVar
from unittest.mock import patch

from psycopg import Cursor
from core.storage.operations import projection, store
from core.storage.operations.bulk_retry_projection import refresh_batches_many
from tests.storage_support.isolation import require_isolated


_STATISTICS = """id,status,queued_count,running_count,success_count,partial_count,
failed_count,attention_count,stopped_count,cancelled_count,
completed_at IS NOT NULL AS completed"""


_connection = ContextVar("bulk_projection_fixture_connection", default=None)


@contextmanager
def batch_projection_scope():
    """保留原用例建数、被测投影和独立断言的单事务边界。"""
    require_isolated()
    with store._connect() as connection:
        token = _connection.set(connection)
        try:
            yield
        finally:
            _connection.reset(token)


@contextmanager
def _connect():
    if _connection.get() is not None:
        yield _connection.get()
    else:
        with store._connect() as connection:
            yield connection


def set_task_statuses(statuses):
    require_isolated()
    with _connect() as conn, conn.cursor() as cur:
        for task_id, status in statuses:
            cur.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s WHERE id=%s", (status, task_id))


def batch_statistics():
    require_isolated()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT {_STATISTICS} FROM {store._table('operation_batches')} ORDER BY id")
        return [dict(row) for row in cur.fetchall()]


def batch_state(batch_id):
    require_isolated()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT status,completed_at,queued_count,failed_count,
            completed_at IS NOT NULL AS completed FROM {store._table('operation_batches')} WHERE id=%s""", (batch_id,))
        return dict(cur.fetchone())


def refresh_statistics(batch_ids, *, original=False):
    """在同一真实事务调用被测函数，只返回执行次数与参数批大小。"""
    require_isolated()
    count, sizes = 0, []
    execute = Cursor.execute

    def measured(cursor, query, params=None, **kwargs):
        nonlocal count
        count += 1
        sizes.extend(len(parameter) for parameter in params or () if isinstance(parameter, list))
        return execute(cursor, query, params, **kwargs)

    with _connect() as conn, conn.cursor() as cur, patch.object(Cursor, "execute", measured):
        (projection._refresh_batches if original else refresh_batches_many)(cur, batch_ids)
    return {"statement_count": count, "parameter_sizes": sizes}


def reset_batch_completions(*, status="queued", completed=False):
    require_isolated()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_batches')} SET status=%s,completed_at="
                    + ("now()" if completed else "NULL"), (status,))


def add_child_status(batch_id, parent_id, *, child_status, email):
    require_isolated()
    with _connect() as conn, conn.cursor() as cur:
        child = store.create_runtime_task(task_type="twofa_setup", account_id=None,
            email=email, batch_id=batch_id, parent_task_id=parent_id, conn=conn)
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status=%s,root_task_id=%s WHERE id=%s",
                    (child_status, parent_id, child["id"]))
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET status='success' WHERE id=%s", (parent_id,))


def set_skipped_count(batch_id, skipped_count):
    require_isolated()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {store._table('operation_batches')} SET skipped_count=%s WHERE id=%s",
                    (skipped_count, batch_id))


def add_managed_control(batch_id):
    """制造真实控制表所要求的完整记录，区分托管投影所有权。"""
    require_isolated()
    with _connect() as conn, conn.cursor() as cur:
        cur.execute(f"""INSERT INTO {store._table('operation_selections')}
            (selection_kind,request_key,request_hash,query_version,query_spec,action_key,
             action_version,parameters_hash,config_revision,status,total_count,selected_at,expires_at)
            VALUES ('explicit_ids','test-managed-selection','hash',1,'{{}}'::jsonb,'plan_check',
                1,'hash','12','ready',0,now(),now()+interval '1 hour') RETURNING id""")
        selection_id = cur.fetchone()["id"]
        cur.execute(f"""INSERT INTO {store._table('operation_batch_controls')}
            (batch_id,manager_version,selection_id,action_key,action_version,result_version,
             parameters,config_snapshot,config_revision,request_key,request_hash,state,desired_workers,counts)
            VALUES (%s,1,%s,'plan_check',1,1,'{{}}'::jsonb,'{{}}'::jsonb,'12',
                'test-managed-control','hash','active',1,'{{}}'::jsonb)""", (batch_id, selection_id))
