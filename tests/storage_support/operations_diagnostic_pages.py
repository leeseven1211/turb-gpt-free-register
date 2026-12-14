"""诊断分页与索引迁移测试的隔离数据准备。"""
from psycopg.types.json import Jsonb
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def reset_diagnostic_indexes():
    require_isolated()
    from core.storage.migrations.operation_diagnostic_indexes import INDEX_PATHS
    with common._connect() as conn:
        for name in INDEX_PATHS:
            conn.execute(f"DROP INDEX IF EXISTS {common._table(name)}")


def change_run_source_message(run_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} SET error_message='源已更改' WHERE id=%s", (run_id,))


def diagnostic_reason_query_plan():
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute('SET LOCAL enable_seqscan=off')
        cur.execute(f"EXPLAIN (FORMAT JSON) SELECT task_id FROM {common._table('operation_runs')} "
                    "WHERE diagnostic IS NOT NULL AND diagnostic #>> '{primary,reason_code}'=%s",
                    ('twofa_prior_activation_unconfirmed',))
        return str(cur.fetchone())


def create_mismatched_diagnostic_index():
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"CREATE INDEX idx_operation_runs_diagnostic_reason ON {common._table('operation_runs')} "
                     "((result_summary #>> '{primary,reason_code}'),task_id,run_no DESC,id DESC) WHERE diagnostic IS NOT NULL")


def create_historical_page_runs(task_id, run_id, summary):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"INSERT INTO {common._table('operation_tasks')} "
            "(id,task_uuid,source_system,source_id,task_type,target_type,requested_action,status,last_run_id) "
            "VALUES (%s,%s,'native_operations',%s,'account_completion','account','test','failed',%s)",
            (task_id, f'page-task-{task_id}', str(task_id), run_id + 1))
        for offset, result in enumerate((summary, {'child_tasks': [{'ordinal': '新Run'}],
                                                  'item_pages': {'0': [{'ordinal': '新Run'}]}})):
            conn.execute(f"INSERT INTO {common._table('operation_runs')} "
                "(id,run_uuid,task_id,run_no,source_system,source_id,status,result_summary) "
                "VALUES (%s,%s,%s,%s,'native_operations',%s,'failed',%s)",
                (run_id + offset, f'page-run-{run_id + offset}', task_id, offset + 1,
                 str(run_id + offset), Jsonb(result)))


def replace_run_summary(run_id, summary):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} SET result_summary=%s WHERE id=%s", (Jsonb(summary), run_id))


def save_bound_team_child_results(parent_run, child_run, *, summary, parent_data, child_summary):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} SET result_summary=%s,data=%s,status='failed' WHERE id=%s",
                     (Jsonb(summary), Jsonb(parent_data), parent_run))
        conn.execute(f"UPDATE {common._table('operation_runs')} SET status='failed',result_summary=%s WHERE id=%s",
                     (Jsonb(child_summary), child_run))
        conn.execute(f"INSERT INTO {common._table('operation_runs')} "
            "(run_uuid,task_id,run_no,source_system,source_id,status,data,result_summary) "
            f"SELECT run_uuid||'-new',task_id,run_no+1,source_system,source_id||'-new','success',data,'{{}}' "
            f"FROM {common._table('operation_runs')} WHERE id=%s", (child_run,))


def replace_child_identity_data(child_run, child_data):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} SET data=%s WHERE id=%s", (Jsonb(child_data), child_run))


def diagnostic_index_rows():
    """提供诊断索引的离线元数据，用于逐键校验。"""
    from core.storage.migrations.operation_diagnostic_indexes import INDEX_PATHS

    return [
        dict(
            name=name, valid=True, index_ready=True, target_matches=True,
            definition=f"CREATE INDEX {name} ON test.operation_runs USING btree "
                       f"((diagnostic #>> '{{{path}}}'::text[]), task_id, run_no DESC, id DESC) WHERE diagnostic IS NOT NULL",
            predicate='(diagnostic IS NOT NULL)', method='btree', key_count=4, attribute_count=4,
            unique=False, exclusion=False,
            keys=[f"(diagnostic #>> '{{{path}}}'::text[])", 'task_id', 'run_no', 'id'],
            options=[0, 0, 3, 3],
        )
        for name, path in INDEX_PATHS.items()
    ]


def inspect_diagnostic_index_rows(rows):
    """通过离线游标调用实际索引检查器，不建立数据库连接。"""
    from unittest.mock import Mock
    from core.storage.migrations.operation_diagnostic_indexes import inspect_indexes

    cur = Mock()
    cur.fetchall.return_value = rows
    return inspect_indexes(cur)
