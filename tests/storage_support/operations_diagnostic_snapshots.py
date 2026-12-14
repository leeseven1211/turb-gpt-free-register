"""已保存诊断读模型测试的独立来源变更和旧schema夹具。"""
from contextlib import contextmanager
from unittest.mock import patch
from psycopg import Cursor
from core.storage.operations import common
from tests.storage_support.isolation import require_isolated


def correct_event_message(event_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_events')} SET message='正文已更正' WHERE id=%s", (event_id,))


def correct_legacy_error(task_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('account_action_tasks')} SET error='来源原文更正' WHERE id=%s", (task_id,))


def correct_registration_error(job_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('registration_jobs')} "
                     "SET data=jsonb_set(data,'{error_message}',to_jsonb(%s::text)) WHERE id=%s", ('新原文', job_id))


def hide_registration_runs():
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"ALTER TABLE IF EXISTS {common._table('registration_runs')} RENAME TO saved_registration_runs")


def restore_registration_runs():
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"DROP TABLE IF EXISTS {common._table('registration_runs')}")
        conn.execute(f"ALTER TABLE IF EXISTS {common._table('saved_registration_runs')} RENAME TO registration_runs")


def create_legacy_run_cause(job_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"CREATE TABLE {common._table('registration_runs')} (job_id bigint PRIMARY KEY,status text,result_summary jsonb)")
        conn.execute(f"INSERT INTO {common._table('registration_runs')} VALUES (%s,'request_unknown',"
                     "jsonb_build_object('cause_code','email_otp_no_mail'))", (job_id,))


def change_legacy_run_cause(job_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('registration_runs')} SET "
                     "result_summary=jsonb_build_object('cause_code','email_resource_expired') WHERE job_id=%s", (job_id,))


def change_registration_identity(job_id, kind, value):
    require_isolated()
    columns = {'execution_id': 'execution_id', 'attempt_id': 'attempt_id', 'job_uuid': 'job_uuid'}
    column = columns[kind]
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('registration_jobs')} SET {column}=%s WHERE id=%s", (value, job_id))


def saved_diagnostic_rows():
    require_isolated()
    with common._connect() as conn:
        return conn.execute(f"SELECT id,diagnostic,diagnostic_revision,diagnostic_updated_at "
                            f"FROM {common._table('operation_runs')} ORDER BY id").fetchall()


@contextmanager
def saved_snapshot_queries_only():
    require_isolated()
    execute = Cursor.execute

    def saved_reads_only(cursor, query, *args, **kwargs):
        for forbidden in ('diagnostic_registration_source', 'evidence_tokens', 'AS source_token'):
            if forbidden in str(query):
                raise AssertionError(f'普通读取不得核验诊断来源或证据: {forbidden}')
        return execute(cursor, query, *args, **kwargs)

    with patch.object(Cursor, 'execute', saved_reads_only):
        yield


def mark_historical_run_running(run_id):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} SET status='running' WHERE id=%s", (run_id,))
