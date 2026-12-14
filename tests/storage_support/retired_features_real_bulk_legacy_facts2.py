"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_statement_15():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "SELECT tgenabled FROM pg_trigger WHERE tgrelid='operation_selection_targets'::regclass AND tgname='bulk_frozen_target'"
        )
        return cursor.fetchall() if cursor.description else []


def foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_16():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_tasks WHERE id=2")
        return cursor.fetchall() if cursor.description else []


def foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_17():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_runs WHERE id=12")
        return cursor.fetchall() if cursor.description else []


def foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_18(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """SELECT c.relname AS index_name,t.relname AS table_name,
                            i.indisvalid,i.indisready,a.attname AS leading_column,pg_get_expr(i.indpred,i.indrelid) AS predicate
                            FROM pg_index i JOIN pg_class c ON c.oid=i.indexrelid
                            JOIN pg_class t ON t.oid=i.indrelid JOIN pg_namespace n ON n.oid=t.relnamespace
                            JOIN pg_attribute a ON a.attrelid=i.indrelid AND a.attnum=i.indkey[0]
                            WHERE n.nspname=%s AND c.relname=ANY(%s)""",
            parameters,
        )
        return cursor.fetchall() if cursor.description else []


def foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_19():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []


def foreign_task_indexes_exist_for_fresh_and_upgraded_schema_without_changing_kept_tasks_statement_20():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_runs")
        return cursor.fetchall() if cursor.description else []
