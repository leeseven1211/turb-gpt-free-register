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
