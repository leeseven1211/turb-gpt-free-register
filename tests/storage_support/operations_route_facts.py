"""批量操作HTTP回归的独立任务事实和语句级触发器计数。"""
import uuid
from core.storage.operations import store as operation
from tests.storage_support.isolation import require_isolated

def create_route_task( *, status="failed", data=None):
    require_isolated()
    token = uuid.uuid4().hex
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(
            f"""INSERT INTO {operation._table('operation_tasks')}
                (task_uuid,source_system,source_id,task_type,target_type,requested_action,status,data)
                VALUES (%s,'native_operations',%s,'plan_check','account','plan_check',%s,%s::jsonb)
                RETURNING id""",
            (token, token, status, operation._json(data or {})),
        )
        task_id = cur.fetchone()["id"]
        cur.execute(
            f"""INSERT INTO {operation._table('operation_runs')}
                (run_uuid,task_id,run_no,source_system,source_id,status,data)
                VALUES (%s,%s,1,'native_operations',%s,%s,%s::jsonb) RETURNING id""",
            (token, task_id, token, status, operation._json(data or {})),
        )
        cur.execute(
            f"UPDATE {operation._table('operation_tasks')} SET last_run_id=%s WHERE id=%s",
            (cur.fetchone()["id"], task_id),
        )
    return task_id


def _install_counter(kind):
    require_isolated()
    mapping = {'delete': ('delete_statement_count', 'count_delete_write', 'operation_tasks'),
               'cancel': ('cancel_statement_count', 'count_cancel_write', 'operation_runs')}
    counter, function, table = mapping[kind]
    counts, count_write = operation._table(counter), operation._table(function)
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f'CREATE TABLE {counts} (updated boolean)')
        cur.execute(f'CREATE FUNCTION {count_write}() RETURNS trigger LANGUAGE plpgsql AS '
                    f'$$ BEGIN INSERT INTO {counts} VALUES (true); RETURN NULL; END $$')
        cur.execute(f'CREATE TRIGGER {function} AFTER UPDATE ON {operation._table(table)} '
                    f'FOR EACH STATEMENT EXECUTE FUNCTION {count_write}()')


def install_delete_counter():
    _install_counter('delete')


def install_cancel_counter():
    _install_counter('cancel')


def delete_counter_and_runs():
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS total FROM {operation._table('delete_statement_count')}")
        count = cur.fetchone()['total']
        cur.execute(f"SELECT count(*) AS total FROM {operation._table('operation_runs')}")
        return count, cur.fetchone()['total']


def cancel_counter_and_states():
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) AS total FROM {operation._table('cancel_statement_count')}")
        count = cur.fetchone()['total']
        cur.execute(f"SELECT task_id,status FROM {operation._table('operation_runs')} ORDER BY task_id")
        states = {row['task_id']: row['status'] for row in cur.fetchall()}
        cur.execute(f"SELECT task_id FROM {operation._table('operation_events')} WHERE event_type='run.cancel_requested'")
        return count, states, {row['task_id'] for row in cur.fetchall()}


def batch_round_targets(batch_id):
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id,canonical_target_id FROM {operation._table('operation_batch_target_rounds')} WHERE batch_id=%s ORDER BY ordinal",
                    (batch_id,))
        return list(cur.fetchall())


def manual_retry_round_selections():
    require_isolated()
    with operation._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT r.batch_id,s.query_spec FROM {operation._table('operation_batch_rounds')} r "
                    f"JOIN {operation._table('operation_selections')} s ON s.id=r.member_selection_id "
                    "WHERE r.request_kind='manual_retry' ORDER BY r.batch_id")
        return list(cur.fetchall())
