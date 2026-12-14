"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def legacy_account_collection_and_worker_components_are_precise_statement_20():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT payload FROM app_collections WHERE name='注册成功的邮箱.json'")
        return cursor.fetchall() if cursor.description else []


def legacy_account_collection_and_worker_components_are_precise_statement_21():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT payload FROM app_collections WHERE name='unrelated'")
        return cursor.fetchall() if cursor.description else []


def legacy_account_collection_and_worker_components_are_precise_statement_22():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT status FROM runtime_workers")
        return cursor.fetchall() if cursor.description else []


def hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_23():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                        CREATE TABLE IF NOT EXISTS account_action_tasks(id BIGINT PRIMARY KEY,task_uuid TEXT,task_type TEXT,
                            status TEXT,batch_id TEXT,log_file TEXT);
                    """
        )
        return cursor.fetchall() if cursor.description else []


def hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_24(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_runs SET log_file=%s WHERE id=12", parameters)
        return cursor.fetchall() if cursor.description else []


def hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_25(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "INSERT INTO account_action_tasks(id,task_uuid,task_type,status,log_file) "
            "VALUES(31,'keep-legacy-log','check_plan','success',%s)",
            parameters,
        )
        return cursor.fetchall() if cursor.description else []


def hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_26():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_runs SET log_file='' WHERE id=11")
        return cursor.fetchall() if cursor.description else []


def hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_27():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("DELETE FROM operation_runs WHERE id>=1000")
        return cursor.fetchall() if cursor.description else []


def hundred_log_candidates_preserve_shared_paths_with_fixed_query_count_statement_28(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """INSERT INTO operation_runs(id,run_uuid,task_id,status,batch_id,log_file)
                            SELECT r.id,r.run_uuid,1,'success',1,r.log_file FROM jsonb_to_recordset(%s::jsonb)
                            r(id BIGINT,run_uuid TEXT,log_file TEXT)""",
            parameters,
        )
        return cursor.fetchall() if cursor.description else []
