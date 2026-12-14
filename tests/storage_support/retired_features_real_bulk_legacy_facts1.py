"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def setUp_statement_1():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("ALTER TABLE operation_selection_targets ENABLE TRIGGER bulk_frozen_target")
        return cursor.fetchall() if cursor.description else []


def real_frozen_fixture_statement_2():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                        INSERT INTO operation_batches(id,batch_uuid,source_system,source_id,batch_type,title,status) VALUES
                          (1,'old-batch','native','old-batch','extract_link','退役','success'),
                          (2,'keep-batch','native','keep-batch','plan_check','保留','success');
                        INSERT INTO operation_tasks(id,task_uuid,source_system,source_id,task_type,target_type,requested_action,status,batch_id) VALUES
                          (1,'old-task','native','old-task','extract_link','account','extract_link','success',1),
                          (2,'keep-task','native','keep-task','plan_check','account','plan_check','success',2);
                        INSERT INTO operation_runs(id,run_uuid,task_id,run_no,source_system,source_id,status,batch_id) VALUES
                          (11,'old-run',1,1,'native','old-run','success',1),(12,'keep-run',2,1,'native','keep-run','success',2);
                        INSERT INTO operation_selections(id,selection_kind,request_key,request_hash,query_version,query_spec,action_key,
                          action_version,parameters_hash,config_revision,status,total_count,selected_at,expires_at)
                        OVERRIDING SYSTEM VALUE VALUES
                          (101,'explicit_ids','old-selection','hash',1,'{}','extract_link',1,'hash','test','preparing',1,now(),now()),
                          (102,'explicit_ids','keep-selection','hash',1,'{}','plan_check',1,'hash','test','preparing',1,now(),now()),
                          (103,'retry_members','old-retry','hash',1,'{}','extract_link',1,'hash','test','preparing',1,now(),now()),
                          (104,'retry_members','keep-cross-reference','hash',1,'{}','plan_check',1,'hash','test','preparing',1,now(),now());
                        INSERT INTO operation_selection_targets(id,selection_id,target_kind,target_id,ordinal,display_snapshot,baseline)
                        OVERRIDING SYSTEM VALUE VALUES
                          (301,101,'account',1,1,'{"label":"old"}','{"old":true}'),
                          (302,102,'account',2,1,'{"label":"keep"}','{"keep":true}'),
                          (303,103,'account',1,1,'{"label":"old-retry"}','{"old":true}'),
                          (304,104,'account',2,1,'{"label":"keep-cross"}','{"keep":true}');
                        UPDATE operation_selection_targets SET canonical_target_id=id WHERE id IN (301,302);
                        INSERT INTO operation_batch_controls(batch_id,manager_version,selection_id,action_key,action_version,result_version,
                          parameters,config_snapshot,config_revision,request_key,request_hash,state,desired_workers,counts) VALUES
                          (1,1,101,'extract_link',1,1,'{}','{}','test','old-control','hash','ended',1,'{}'),
                          (2,1,102,'plan_check',1,1,'{}','{}','test','keep-control','hash','ended',1,'{}');
                        INSERT INTO operation_batch_rounds(id,batch_id,round_no,request_kind,request_key,request_hash,state,member_selection_id)
                        OVERRIDING SYSTEM VALUE VALUES
                          (201,1,1,'initial','old-round','hash','completed',101),
                          (202,2,1,'initial','keep-round','hash','completed',102),
                          (203,1,2,'manual_retry','old-retry-round','hash','completed',103);
                        INSERT INTO operation_batch_target_rounds(id,batch_id,round_id,member_target_id,canonical_target_id,ordinal,
                            admission_state,chain_state,result_version)
                        OVERRIDING SYSTEM VALUE VALUES
                          (401,1,201,301,301,1,'submitted','closed',1),(402,2,202,302,302,1,'submitted','closed',1);
                        UPDATE operation_selection_targets SET canonical_target_id=301,source_target_round_id=401 WHERE id=303;
                        UPDATE operation_selection_targets SET canonical_target_id=301,source_target_round_id=401 WHERE id=304;
                        INSERT INTO operation_batch_target_rounds(id,batch_id,round_id,member_target_id,canonical_target_id,ordinal,
                            admission_state,chain_state,result_version,retry_from_target_round_id)
                        OVERRIDING SYSTEM VALUE VALUES (403,1,203,303,301,1,'submitted','closed',1,401);
                        INSERT INTO operation_batch_run_links(target_round_id,task_id,run_id,task_id_snapshot,run_id_snapshot,step_key,
                          execution_generation,relation) VALUES
                          (401,1,11,1,11,'extract_link',1,'owned_root'),(402,2,12,2,12,'plan_check',1,'owned_root');
                        UPDATE operation_selections SET status='consumed',consumed_by_batch_id=1 WHERE id=101;
                        UPDATE operation_selections SET status='consumed',consumed_by_batch_id=2 WHERE id=102;
                        UPDATE operation_selections SET status='consumed',consumed_by_round_id=203 WHERE id=103;
                        UPDATE operation_selections SET status='ready' WHERE id=104;
                    """
        )
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_3():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_selection_targets WHERE id IN (302,304) ORDER BY id")
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_4():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_selection_targets ORDER BY id")
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_5():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_selection_targets SET canonical_target_id=NULL WHERE id=303")
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_6():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT id FROM operation_tasks")
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_7():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT id FROM operation_batch_rounds")
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_8():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "SELECT tgenabled FROM pg_trigger WHERE tgrelid='operation_selection_targets'::regclass AND tgname='bulk_frozen_target'"
        )
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_9():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_selection_targets SET display_snapshot='{}' WHERE id=302")
        return cursor.fetchall() if cursor.description else []


def real_frozen_selection_migration_preserves_keep_targets_and_restores_guard_statement_10():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_selection_targets ORDER BY id")
        return cursor.fetchall() if cursor.description else []


def three_bulk_producer_payload_hashes_allow_original_idempotency_reuse_statement_11():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                        INSERT INTO operation_tasks(id,task_uuid,source_system,source_id,task_type,target_type,requested_action,status) VALUES
                          (1,'old-hash-task','native','old-hash-task','extract_link','account','extract_link','success'),
                          (2,'keep-hash-task','native','keep-hash-task','plan_check','account','plan_check','success');
                        INSERT INTO operation_runs(id,run_uuid,task_id,run_no,source_system,source_id,status) VALUES
                          (11,'old-hash-run',1,1,'native','old-hash-run','success'),(12,'keep-hash-run',2,1,'native','keep-hash-run','success');
                    """
        )
        return cursor.fetchall() if cursor.description else []


def precise_trigger_maintenance_restores_disabled_replica_and_always_modes_statement_12():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            "SELECT tgenabled FROM pg_trigger WHERE tgrelid='operation_selection_targets'::regclass AND tgname='bulk_frozen_target'"
        )
        return cursor.fetchall() if cursor.description else []


def precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_statement_13():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_selection_targets ORDER BY id")
        return cursor.fetchall() if cursor.description else []


def precise_trigger_maintenance_failure_rolls_back_data_and_trigger_state_statement_14():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("SELECT * FROM operation_selection_targets ORDER BY id")
        return cursor.fetchall() if cursor.description else []
