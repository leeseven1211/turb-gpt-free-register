"""代理到期结算的固定领域快照；保留独立 SQL 断言来源。"""
from psycopg.rows import dict_row
from core.storage import postgres
from core.storage.operations import common, permits
from tests.storage_support.isolation import require_isolated


def operation_resource(resource_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_resources')} WHERE id=%s", (resource_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def execution_permit(permit_id):
    schema = require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {permits._permit_table(schema)} WHERE permit_id=%s", (permit_id,))
        row = cur.fetchone()
        return dict(row) if row else None


def proxy_state():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        result = {}
        for name in ("proxy_leases", "proxy_pool_resources"):
            cur.execute(f"SELECT * FROM {postgres.qualified(name)} ORDER BY id")
            result[name] = [dict(row) for row in cur.fetchall()]
        return result


def business_state(task_id, run_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        result = {}
        for name, field, value in (
            ("operation_tasks", "id", task_id),
            ("operation_runs", "id", run_id),
            ("operation_events", "run_id", run_id),
            ("operation_settlement_receipts", "run_id", run_id),
            ("operation_settlement_dispositions", "run_id", run_id),
        ):
            cur.execute(f"SELECT * FROM {common._table(name)} WHERE {field}=%s ORDER BY id", (value,))
            result[name] = [dict(row) for row in cur.fetchall()]
        return result


def execution_snapshot(task_id, run_id, permit_schema):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        result = {}
        for key, statement, args in (
            ("task", f"SELECT * FROM {common._table('operation_tasks')} WHERE id=%s", (task_id,)),
            ("run", f"SELECT * FROM {common._table('operation_runs')} WHERE id=%s", (run_id,)),
            ("events", f"SELECT * FROM {common._table('operation_events')} WHERE run_id=%s ORDER BY id", (run_id,)),
            ("leases", f"SELECT * FROM {common._table('account_operation_leases')} WHERE run_id=%s ORDER BY lease_token", (run_id,)),
            ("resources", f"SELECT * FROM {common._table('operation_resources')} WHERE run_id=%s ORDER BY id", (run_id,)),
            ("permits", f"SELECT * FROM {permits._permit_table(permit_schema)} WHERE run_id=%s ORDER BY permit_id", (run_id,)),
        ):
            cur.execute(statement, args)
            result[key] = list(cur.fetchall())
        return result
