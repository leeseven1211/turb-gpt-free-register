"""固定旧版表夹具和独立 SQL 断言，不接受 SQL 或动态表身份。"""

from psycopg.rows import dict_row
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def setUp_statement_1():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """
                    CREATE TABLE IF NOT EXISTS registered_accounts(id BIGINT PRIMARY KEY, email TEXT, access_token TEXT,
                        current_plan_type TEXT, extract_link_status TEXT, data JSONB);
                    CREATE TABLE IF NOT EXISTS operation_batches(id BIGINT PRIMARY KEY, batch_type TEXT, status TEXT);
                    CREATE TABLE IF NOT EXISTS operation_tasks(id BIGINT PRIMARY KEY, task_uuid TEXT, task_type TEXT,
                        status TEXT, source_system TEXT, source_id TEXT, batch_id BIGINT REFERENCES operation_batches,
                        parent_task_id BIGINT REFERENCES operation_tasks, root_task_id BIGINT REFERENCES operation_tasks);
                    CREATE TABLE IF NOT EXISTS operation_runs(id BIGINT PRIMARY KEY, run_uuid TEXT, task_id BIGINT REFERENCES operation_tasks,
                        status TEXT, batch_id BIGINT REFERENCES operation_batches, log_file TEXT,
                        task_extract_dummy TEXT GENERATED ALWAYS AS ('old'::text) STORED);
                    CREATE TABLE IF NOT EXISTS operation_diagnostic_revisions(id BIGINT PRIMARY KEY,
                        run_id BIGINT REFERENCES operation_runs ON DELETE SET NULL, run_uuid TEXT, task_uuid TEXT);
                    CREATE TABLE IF NOT EXISTS operation_diagnostic_manifests(id BIGINT PRIMARY KEY,
                        task_id BIGINT REFERENCES operation_tasks ON DELETE SET NULL, task_uuid TEXT);
                    CREATE TABLE IF NOT EXISTS operation_settlement_receipts(id BIGINT PRIMARY KEY, task_id BIGINT, run_id BIGINT, run_uuid TEXT);
                    CREATE TABLE IF NOT EXISTS operation_settlement_cleanup(id BIGINT PRIMARY KEY,
                        receipt_id BIGINT REFERENCES operation_settlement_receipts, run_id BIGINT);
                    CREATE TABLE IF NOT EXISTS operation_events(id BIGINT PRIMARY KEY, task_id BIGINT REFERENCES operation_tasks,
                        run_id BIGINT REFERENCES operation_runs);
                    CREATE TABLE IF NOT EXISTS account_operation_leases(id BIGINT PRIMARY KEY, run_id BIGINT REFERENCES operation_runs);
                    CREATE TABLE IF NOT EXISTS operation_resources(id BIGINT PRIMARY KEY, run_id BIGINT REFERENCES operation_runs);
                    CREATE TABLE IF NOT EXISTS operation_execution_permits(permit_id TEXT PRIMARY KEY, run_id BIGINT,
                        task_type TEXT, execution_key TEXT, released_at TIMESTAMPTZ, metadata JSONB DEFAULT '{}');
                    CREATE TABLE IF NOT EXISTS operation_execution_permit_scopes(permit_id TEXT REFERENCES operation_execution_permits);
                    CREATE TABLE IF NOT EXISTS operation_execution_requests(execution_key TEXT PRIMARY KEY, task_type TEXT);
                    CREATE TABLE IF NOT EXISTS extract_link_provider_jobs(run_id BIGINT REFERENCES operation_runs);
                    CREATE TABLE IF NOT EXISTS extract_link_payment_orders(task_id BIGINT REFERENCES operation_tasks);
                    CREATE TABLE IF NOT EXISTS runtime_config_values(key TEXT PRIMARY KEY, value_encrypted TEXT);
                    CREATE TABLE IF NOT EXISTS runtime_config_history(key TEXT, old_value_encrypted TEXT, new_value_encrypted TEXT);
                    ALTER TABLE registered_accounts ADD COLUMN IF NOT EXISTS extract_link_status TEXT;
                    ALTER TABLE operation_runs ADD COLUMN IF NOT EXISTS task_extract_dummy TEXT GENERATED ALWAYS AS ('old'::text) STORED;
                    """
        )
        return cursor.fetchall() if cursor.description else []


def setUp_statement_2():
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute(
            """INSERT INTO operation_batches VALUES (1,'extract_link','success'),(2,'c2a','success');
                        INSERT INTO operation_tasks VALUES
                        (1,'old-task','extract_link','success','native','old',1,NULL,NULL),
                        (2,'keep-task','c2a_auto_inspection','success','native','keep',2,NULL,NULL);
                        INSERT INTO operation_runs(id,run_uuid,task_id,status,batch_id,log_file) VALUES
                        (11,'old-run',1,'success',1,''),(12,'keep-run',2,'success',2,'');
                        INSERT INTO operation_diagnostic_revisions VALUES (1,NULL,'old-run','old-task'),(2,12,'keep-run','keep-task');
                        INSERT INTO operation_diagnostic_manifests VALUES (1,NULL,'old-task'),(2,2,'keep-task');
                        INSERT INTO operation_settlement_receipts VALUES (1,1,11,'old-run'),(2,2,12,'keep-run');
                        INSERT INTO operation_settlement_cleanup VALUES (1,1,11),(2,2,12);
                        INSERT INTO operation_events VALUES (1,1,11),(2,2,12);
                        INSERT INTO account_operation_leases VALUES (1,11),(2,12);
                        INSERT INTO operation_resources VALUES (1,11),(2,12);
                        INSERT INTO operation_execution_permits(permit_id,run_id,task_type,execution_key,released_at) VALUES
                            ('old',11,'extract_link','operation_run:11',now()),('keep',12,'c2a_auto_inspection','operation_run:12',now());
                        INSERT INTO operation_execution_permit_scopes VALUES ('old'),('keep');
                        INSERT INTO operation_execution_requests VALUES ('operation_run:11','extract_link'),('operation_run:12','c2a_auto_inspection');
                        INSERT INTO registered_accounts(id,email,access_token,current_plan_type,extract_link_status,data) VALUES (1,'kept@example.invalid','keep-token','plus','success',
                            '{"extract_link_url":"old","extract_link_ok":true,"team_id":7,"plan_check_ok":true}'::jsonb);
                        INSERT INTO runtime_config_values VALUES ('EXTRACT_LINK_UNKNOWN_OLD','old'),('BROWSER_USE_OLD','old'),('KEEP_KEY','keep');
                        INSERT INTO runtime_config_history VALUES ('ACCOUNT_INSPECTION_OLD','old','old'),('SKYVERN_OLD','old','old'),('CLOAK_OLD','old','old'),('KEEP_KEY','keep','keep');
                        """
        )
        return cursor.fetchall() if cursor.description else []


def setUp_statement_3(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_runs SET log_file=%s WHERE id=11", parameters)
        return cursor.fetchall() if cursor.description else []


def setUp_statement_4(parameters):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as connection, connection.cursor() as cursor:
        cursor.execute(f'SET LOCAL search_path TO "{schema}"')
        cursor.execute("UPDATE operation_runs SET log_file=%s WHERE id=12", parameters)
        return cursor.fetchall() if cursor.description else []
