"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def precise_cleanup_keeps_other_business_and_account_facts_statement_1():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT id FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []


def precise_cleanup_keeps_other_business_and_account_facts_statement_2():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT permit_id FROM operation_execution_permits")
        return cursor.fetchall() if cursor.description else []


def precise_cleanup_keeps_other_business_and_account_facts_statement_3():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT key FROM runtime_config_values")
        return cursor.fetchall() if cursor.description else []


def precise_cleanup_keeps_other_business_and_account_facts_statement_4():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT key FROM runtime_config_history")
        return cursor.fetchall() if cursor.description else []


def precise_cleanup_keeps_other_business_and_account_facts_statement_5():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM registered_accounts")
        return cursor.fetchall() if cursor.description else []


def precise_cleanup_keeps_other_business_and_account_facts_statement_6(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT to_regclass(%s) AS table", parameters)
        return cursor.fetchall() if cursor.description else []


def nonterminal_task_refuses_and_rolls_back_without_unlink_statement_7():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_runs SET status='running' WHERE id=11")
        return cursor.fetchall() if cursor.description else []


def nonterminal_task_refuses_and_rolls_back_without_unlink_statement_8():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []


def failed_transaction_does_not_schedule_or_delete_files_statement_9():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []


def outside_root_rejected_before_database_deletion_statement_10(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_runs SET log_file=%s WHERE id=11", parameters)
        return cursor.fetchall() if cursor.description else []


def outside_root_rejected_before_database_deletion_statement_11():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []


def file_failure_is_retryable_with_persistent_manifest_statement_12():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM retired_feature_log_cleanup")
        return cursor.fetchall() if cursor.description else []


def file_failure_is_retryable_with_persistent_manifest_statement_13():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM retired_feature_log_cleanup")
        return cursor.fetchall() if cursor.description else []


def shared_log_reference_is_kept_statement_14(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_runs SET log_file=%s WHERE id=12", parameters)
        return cursor.fetchall() if cursor.description else []


def generated_columns_are_physically_removed_statement_15():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("CREATE INDEX old_extract_index ON operation_runs(task_extract_dummy)")
        return cursor.fetchall() if cursor.description else []


def generated_columns_are_physically_removed_statement_16(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "SELECT column_name FROM information_schema.columns WHERE table_schema=%s AND table_name='operation_runs'",
            parameters,
        )
        return cursor.fetchall() if cursor.description else []


def bootstrap_cleanup_waits_for_commit_and_preserves_other_bytes_and_mode_statement_17():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM retired_feature_bootstrap_cleanup")
        return cursor.fetchall() if cursor.description else []


def bootstrap_cleanup_waits_for_commit_and_preserves_other_bytes_and_mode_statement_18():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM retired_feature_bootstrap_cleanup")
        return cursor.fetchall() if cursor.description else []


def legacy_account_collection_and_worker_components_are_precise_statement_19():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                        CREATE TABLE runtime_workers(id TEXT PRIMARY KEY,status JSONB);
                        INSERT INTO runtime_workers VALUES ('keep-worker','{"components":{"extract_executor":{"alive":false},"registration_executor":{"alive":true}},"worker_pid":42}');
                        INSERT INTO app_collections(name,payload) VALUES
                            ('注册成功的邮箱.json','[{"email":"kept@example.invalid","extract_link_url":"old","password":"keep","data":{"extract_link_ok":true,"team_id":7}}]'),
                            ('unrelated','[{"extract_link_url":"must-keep"}]');
                    """
        )
        return cursor.fetchall() if cursor.description else []
