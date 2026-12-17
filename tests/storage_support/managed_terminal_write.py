"""受管终态样板的隔离建数和独立持久事实。"""
from contextlib import contextmanager
from uuid import uuid4

from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def facts(ticket):
    require_isolated()
    with store._connect() as conn:
        run = conn.execute(f"SELECT status,result_summary,data FROM {store._table('operation_runs')} WHERE id=%s",
                           (ticket['run_id'],)).fetchone()
        task = conn.execute(f"SELECT status,target_status,data FROM {store._table('operation_tasks')} WHERE id=%s",
                            (ticket['task_id'],)).fetchone()
        events = conn.execute(f"SELECT id,event_uuid,message FROM {store._table('operation_events')} "
                              "WHERE run_id=%s AND event_type='run.success'", (ticket['run_id'],)).fetchall()
        leases = conn.execute(f"SELECT resource_family FROM {store._table('account_operation_leases')} "
                              "WHERE run_id=%s ORDER BY resource_family", (ticket['run_id'],)).fetchall()
        receipts = conn.execute(f"SELECT count(*) AS n FROM {store._table('operation_settlement_receipts')} "
                                "WHERE run_id=%s", (ticket['run_id'],)).fetchone()['n']
        resources = conn.execute(f"SELECT resource_uuid,state,detail FROM {store._table('operation_resources')} "
                                 "WHERE run_id=%s ORDER BY id", (ticket['run_id'],)).fetchall()
        cleanup = conn.execute(f"SELECT action_kind,state,blocks_permit FROM "
                               f"{store._table('operation_settlement_cleanup')} "
                               "WHERE run_id=%s ORDER BY id", (ticket['run_id'],)).fetchall()
    return {'run': dict(run), 'task': dict(task), 'events': [dict(row) for row in events],
            'leases': len(leases), 'lease_families': [row['resource_family'] for row in leases],
            'receipts': receipts, 'resources': [dict(row) for row in resources],
            'cleanup': [dict(row) for row in cleanup]}


def patch_data(ticket, *, run=None, task=None):
    require_isolated()
    from psycopg.types.json import Jsonb

    with store._connect() as conn:
        if run is not None:
            conn.execute(f"UPDATE {store._table('operation_runs')} SET data=data || %s WHERE id=%s",
                         (Jsonb(run), ticket['run_id']))
        if task is not None:
            conn.execute(f"UPDATE {store._table('operation_tasks')} SET data=data || %s WHERE id=%s",
                         (Jsonb(task), ticket['task_id']))


def add_legacy_stage_failure(ticket):
    require_isolated()
    event_uuid = uuid4().hex
    with store._connect() as conn:
        conn.execute(f"UPDATE {store._table('operation_runs')} "
                     "SET progress_stage='plan_check',progress_steps='{}'::jsonb WHERE id=%s", (ticket['run_id'],))
        return conn.execute(f"INSERT INTO {store._table('operation_events')} "
            "(event_uuid,source_id,task_id,run_id,source_system,level,stage,event_type,message,detail) "
            "VALUES (%s,%s,%s,%s,'native_operations','WARNING','plan_check','stage.failed',"
            "'隔离用例阶段失败','{\"step_state\":\"failed\",\"evidence\":\"explicit\"}'::jsonb) RETURNING id",
            (event_uuid, event_uuid, ticket['task_id'], ticket['run_id'])).fetchone()['id']


def add_different_token_lease(ticket):
    require_isolated()
    with store._connect() as conn:
        conn.execute(f"INSERT INTO {store._table('account_operation_leases')} "
            "(account_id,resource_family,run_id,lease_token,expires_at) "
            f"SELECT account_id,'isolated-extra-family',run_id,%s,expires_at "
            f"FROM {store._table('account_operation_leases')} WHERE run_id=%s",
            (uuid4().hex, ticket['run_id']))


@contextmanager
def suppress_terminal_write(table):
    """真实事务中抑制指定 sink，确保既有写入完整回滚。"""
    require_isolated()
    actions = {'operation_runs': 'UPDATE', 'operation_tasks': 'UPDATE', 'operation_events': 'INSERT',
               'account_operation_leases': 'DELETE', 'operation_resources': 'UPDATE'}
    if table not in actions:
        raise ValueError(table)
    with store._connect() as conn:
        conn.execute(f"CREATE FUNCTION {store._table('test_skip_terminal_write')}() RETURNS trigger "
                     "LANGUAGE plpgsql AS 'BEGIN RETURN NULL; END'")
        conn.execute(f"CREATE TRIGGER test_skip_terminal_write BEFORE {actions[table]} ON {store._table(table)} "
                     f"FOR EACH ROW EXECUTE FUNCTION {store._table('test_skip_terminal_write')}()")
    try:
        yield
    finally:
        with store._connect() as conn:
            conn.execute(f"DROP TRIGGER test_skip_terminal_write ON {store._table(table)}")
            conn.execute(f"DROP FUNCTION {store._table('test_skip_terminal_write')}()")
