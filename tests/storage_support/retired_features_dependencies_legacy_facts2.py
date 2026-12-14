"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_14():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                        CREATE TABLE operation_bulk_mutation_commands(id BIGINT PRIMARY KEY,operation TEXT,task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL,
                            input_targets JSONB,targets JSONB,parameters JSONB,payload_hash TEXT,result JSONB,duplicate_count INTEGER DEFAULT 0);
                        CREATE TABLE operation_bulk_mutation_receipts(command_id BIGINT REFERENCES operation_bulk_mutation_commands,
                            chunk_index INTEGER,run_id BIGINT,items JSONB);
                        INSERT INTO operation_tasks VALUES (3,'old-control','task_terminate_bulk','success','native','old-control',NULL,NULL,NULL);
                        INSERT INTO operation_runs(id,run_uuid,task_id,status) VALUES (13,'old-control-run',3,'success');
                        INSERT INTO operation_bulk_mutation_commands VALUES
                            (701,'operation_terminate',NULL,'[1,2,1]','[1,2]','{}','old-hash','{"items":[{"key":1,"status":"updated"},{"key":2,"status":"updated"}]}',1),
                            (702,'operation_terminate',3,'[1]','[1]','{}','old-hash','{"items":[{"key":1,"status":"updated"}]}',0),
                            (703,'account_archive',NULL,'[1,2]','[1,2]','{}','keep-hash',NULL,0);
                        INSERT INTO operation_bulk_mutation_receipts VALUES
                            (701,0,12,'[{"key":1,"status":"updated"},{"key":2,"status":"updated"}]'),
                            (702,0,13,'[{"key":1,"status":"updated"}]');
                    """
        )
        return cursor.fetchall() if cursor.description else []


def bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_15():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT id,targets,input_targets,result FROM operation_bulk_mutation_commands ORDER BY id")
        return cursor.fetchall() if cursor.description else []


def bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_16():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT items FROM operation_bulk_mutation_receipts")
        return cursor.fetchall() if cursor.description else []


def bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_17():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT id FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []


def bulk_commands_trim_only_task_targets_and_collect_fully_retired_coordinator_statement_18():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT id FROM operation_runs")
        return cursor.fetchall() if cursor.description else []
