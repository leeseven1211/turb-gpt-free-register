"""捕获业务域读取的合成父任务与同连接结算断言。"""
from contextlib import contextmanager
import uuid
from unittest.mock import patch
import psycopg
from core.storage import postgres, records
from core.storage.operations import common, runtime, store
from tests.storage_support.isolation import require_isolated


def create_waiting_registration_parent(account_id, job_id, child):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        unique = uuid.uuid4().hex
        cur.execute(f"""INSERT INTO {store._table('operation_tasks')}
            (task_uuid,source_system,source_id,task_type,target_type,requested_action,status,account_id)
            VALUES (%s,'registration_chains',%s,'registration_resume','account','registration_resume','waiting',%s)
            RETURNING id""", (unique, unique, account_id))
        parent_id = cur.fetchone()['id']
        cur.execute(f"""INSERT INTO {store._table('operation_runs')}
            (run_uuid,task_id,run_no,source_system,source_id,status,data)
            VALUES (%s,%s,1,'registration_jobs',%s,'waiting',%s::jsonb) RETURNING id""",
            (unique, parent_id, str(job_id), common._json({'completion_handoff': {'task_id': child['id']}})))
        parent_run_id = cur.fetchone()['id']
        cur.execute(f"UPDATE {store._table('operation_tasks')} SET last_run_id=%s WHERE id=%s", (parent_run_id, parent_id))
        cur.execute(f"UPDATE {store._table('operation_runs')} SET status='running' WHERE id=%s", (child['run']['id'],))
        return parent_id


def captured_settlement_domain(schema):
    require_isolated(schema)
    from core.operations.settlement_contracts import SettlementDomain
    return SettlementDomain(postgres.database_url(), schema, schema, 'test-captured')


@contextmanager
def trace_captured_queries():
    queries = []
    execute = psycopg.Cursor.execute

    def traced(cursor, query, *args, **kwargs):
        queries.append(str(query))
        return execute(cursor, query, *args, **kwargs)

    with patch.object(psycopg.Cursor, 'execute', traced):
        yield queries


def finish_captured_run(account_id, child, parent_id, token, domain):
    from tools.test_isolated import validate_test_database_url, _validate_schema
    validate_test_database_url(domain.database_url)
    _validate_schema(domain.operation_schema)
    _validate_schema(domain.permit_schema)
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {postgres.qualified(records.ACCOUNTS.name)} WHERE id=%s FOR UPDATE", (account_id,))
        cur.fetchone()
        result = runtime.finish_run(child['run']['id'], status='success', lease_token=token, _settlement_conn=conn)
        cur.execute(f"SELECT status FROM {store._table('operation_tasks')} WHERE id=%s", (parent_id,))
        parent_status = cur.fetchone()['status']
        cur.execute(f"SELECT count(*) AS n FROM {store._table('account_operation_leases')} WHERE run_id=%s", (child['run']['id'],))
        return result, parent_status, cur.fetchone()['n']
