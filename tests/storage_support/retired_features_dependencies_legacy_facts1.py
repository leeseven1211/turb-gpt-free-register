"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def bulk_cycles_legacy_rows_and_orphan_dependencies_are_precise_statement_1():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                        CREATE TABLE operation_selections(id BIGINT PRIMARY KEY,action_key TEXT,
                            consumed_by_batch_id BIGINT REFERENCES operation_batches,basis_batch_id BIGINT REFERENCES operation_batches,
                            consumed_by_round_id BIGINT);
                        CREATE TABLE operation_batch_controls(batch_id BIGINT PRIMARY KEY REFERENCES operation_batches,
                            selection_id BIGINT REFERENCES operation_selections,initial_round_id BIGINT);
                        CREATE TABLE operation_batch_rounds(id BIGINT PRIMARY KEY,batch_id BIGINT REFERENCES operation_batch_controls,
                            member_selection_id BIGINT REFERENCES operation_selections,control_command_id BIGINT);
                        CREATE TABLE operation_selection_targets(id BIGINT PRIMARY KEY,selection_id BIGINT REFERENCES operation_selections,
                            canonical_target_id BIGINT REFERENCES operation_selection_targets,latest_requested_round_id BIGINT,
                            source_target_round_id BIGINT);
                        CREATE TABLE operation_batch_target_rounds(id BIGINT PRIMARY KEY,batch_id BIGINT REFERENCES operation_batch_controls,
                            round_id BIGINT REFERENCES operation_batch_rounds,member_target_id BIGINT REFERENCES operation_selection_targets,
                            canonical_target_id BIGINT REFERENCES operation_selection_targets,retry_from_target_round_id BIGINT REFERENCES operation_batch_target_rounds);
                        CREATE TABLE operation_batch_run_links(id BIGINT PRIMARY KEY,target_round_id BIGINT REFERENCES operation_batch_target_rounds,
                            task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL,run_id BIGINT REFERENCES operation_runs ON DELETE SET NULL,
                            task_id_snapshot BIGINT,run_id_snapshot BIGINT);
                        CREATE TABLE operation_projection_outbox(id BIGINT PRIMARY KEY,target_round_id BIGINT REFERENCES operation_batch_target_rounds,
                            task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL,task_id_snapshot BIGINT);
                        CREATE TABLE operation_batch_control_commands(id BIGINT PRIMARY KEY,batch_id BIGINT REFERENCES operation_batch_controls,
                            scope_round_id BIGINT REFERENCES operation_batch_rounds);
                        ALTER TABLE operation_batch_controls ADD FOREIGN KEY(initial_round_id) REFERENCES operation_batch_rounds DEFERRABLE INITIALLY DEFERRED;
                        ALTER TABLE operation_batch_rounds ADD FOREIGN KEY(control_command_id) REFERENCES operation_batch_control_commands DEFERRABLE INITIALLY DEFERRED;
                        CREATE TABLE operation_task_dependencies(id BIGINT PRIMARY KEY,parent_source_system TEXT,parent_source_id TEXT,
                            child_source_system TEXT,child_source_id TEXT);
                        CREATE TABLE account_action_batches(id TEXT PRIMARY KEY,action_type TEXT);
                        CREATE TABLE account_action_tasks(id BIGINT PRIMARY KEY,task_uuid TEXT,task_type TEXT,status TEXT,
                            batch_id TEXT REFERENCES account_action_batches,log_file TEXT);
                        CREATE TABLE account_action_events(id BIGINT PRIMARY KEY,task_id BIGINT REFERENCES account_action_tasks);
                        INSERT INTO operation_selections VALUES (101,'extract_link',1,NULL,NULL),(102,'c2a',2,NULL,NULL),(103,'account_inspection',NULL,NULL,NULL);
                        INSERT INTO operation_batch_controls VALUES (1,101,NULL),(2,102,NULL);
                        INSERT INTO operation_batch_rounds VALUES (201,1,101,NULL),(202,2,102,NULL);
                        INSERT INTO operation_selection_targets VALUES (301,101,NULL,NULL,NULL),(302,102,NULL,NULL,NULL),(303,103,NULL,NULL,NULL);
                        UPDATE operation_selection_targets SET canonical_target_id=id;
                        INSERT INTO operation_batch_target_rounds VALUES (401,1,201,301,301,NULL),(402,2,202,302,302,NULL);
                        INSERT INTO operation_batch_control_commands VALUES (501,1,201),(502,2,202);
                        UPDATE operation_batch_rounds SET control_command_id=id+300;
                        UPDATE operation_batch_controls SET initial_round_id=batch_id+200;
                        INSERT INTO operation_batch_run_links VALUES (1,401,NULL,NULL,1,11),(2,402,2,12,2,12);
                        INSERT INTO operation_projection_outbox VALUES (1,401,NULL,1),(2,402,2,2);
                        INSERT INTO operation_task_dependencies VALUES (1,'native','old','native','anything'),(2,'other','old','native','keep');
                        INSERT INTO account_action_batches VALUES ('old','extract_link'),('keep','check_plan');
                        INSERT INTO account_action_tasks VALUES (31,'legacy-old','extract_link','failed','old',NULL),(32,'legacy-keep','check_plan','success','keep',NULL);
                        INSERT INTO account_action_events VALUES (1,31),(2,32);
                    """
        )
        return cursor.fetchall() if cursor.description else []


def bulk_cycles_legacy_rows_and_orphan_dependencies_are_precise_statement_2():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT action_key FROM operation_selections")
        return cursor.fetchall() if cursor.description else []


def separate_operation_schema_keeps_foreign_permit_with_same_numeric_run_id_statement_3(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT table_name FROM information_schema.tables WHERE table_schema=%s", parameters)
        return cursor.fetchall() if cursor.description else []


def separate_operation_schema_keeps_foreign_permit_with_same_numeric_run_id_statement_4(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "INSERT INTO operation_execution_permits(permit_id,run_id,task_type,execution_key,released_at,metadata) "
            "VALUES ('foreign',11,'check_plan','foreign_run:11',now(),%s::jsonb)",
            parameters,
        )
        return cursor.fetchall() if cursor.description else []


def separate_operation_schema_keeps_foreign_permit_with_same_numeric_run_id_statement_5():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT permit_id FROM operation_execution_permits")
        return cursor.fetchall() if cursor.description else []


def mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets_statement_6():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                        ALTER TABLE operation_diagnostic_manifests ADD COLUMN IF NOT EXISTS manifest JSONB;
                        ALTER TABLE operation_diagnostic_manifests ADD COLUMN IF NOT EXISTS manifest_hash TEXT;
                        CREATE TABLE proxy_leases(id BIGINT PRIMARY KEY,operation_task_id BIGINT,operation_run_id BIGINT);
                        CREATE TABLE browser_traffic_summaries(id BIGINT PRIMARY KEY,operation_task_id BIGINT,operation_run_id BIGINT);
                        INSERT INTO proxy_leases VALUES (1,1,11),(2,2,12);
                        INSERT INTO browser_traffic_summaries VALUES (1,1,11),(2,2,12);
                    """
        )
        return cursor.fetchall() if cursor.description else []


def mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets_statement_7(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "INSERT INTO operation_diagnostic_manifests(id,task_id,task_uuid,manifest,manifest_hash) VALUES (3,2,'keep-task',%s::jsonb,'old-hash')",
            parameters,
        )
        return cursor.fetchall() if cursor.description else []


def mixed_diagnostic_manifest_and_runtime_facts_keep_other_targets_statement_8():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT manifest,manifest_hash FROM operation_diagnostic_manifests WHERE id=3")
        return cursor.fetchall() if cursor.description else []


def active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_9():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "ALTER TABLE account_operation_leases ADD COLUMN IF NOT EXISTS expires_at TIMESTAMPTZ DEFAULT now()-interval '1 day'"
        )
        return cursor.fetchall() if cursor.description else []


def active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_10():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE account_operation_leases SET expires_at=now()+interval '1 hour' WHERE id=1")
        return cursor.fetchall() if cursor.description else []


def active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_11():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE account_operation_leases SET expires_at=now()-interval '1 day'")
        return cursor.fetchall() if cursor.description else []


def active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_12():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS state TEXT DEFAULT 'released';
                        ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS resource_type TEXT DEFAULT 'roxy_browser';
                        ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS provider TEXT DEFAULT 'roxy';
                        ALTER TABLE operation_resources ADD COLUMN IF NOT EXISTS released_at TIMESTAMPTZ;
                        UPDATE operation_resources SET state='acquired' WHERE id=1;"""
        )
        return cursor.fetchall() if cursor.description else []


def active_resource_and_unexpired_lease_block_terminal_run_cleanup_statement_13():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []
