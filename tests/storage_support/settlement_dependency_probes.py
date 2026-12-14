"""结算依赖许可台账、清理队列和回滚竞态的独立数据库事实。"""
from core.storage.operations import common
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def permit_ledger(domain):
    require_isolated()
    permit_table = f'{postgres.quote_identifier(domain.permit_schema)}.{postgres.quote_identifier("operation_execution_permits")}'
    scope_table = f'{postgres.quote_identifier(domain.permit_schema)}.{postgres.quote_identifier("operation_execution_permit_scopes")}'
    with common.settlement_scope(domain), common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT permit_id,execution_id,execution_key,run_id,metadata,released_at FROM {permit_table} ORDER BY permit_id")
        rows = [dict(row) for row in cur.fetchall()]
        cur.execute(f"SELECT permit_id,scope_kind,scope_key,units,limit_snapshot FROM {scope_table} ORDER BY permit_id,scope_kind,scope_key")
        return rows, [dict(row) for row in cur.fetchall()]


def cleanup_jobs(execution):
    require_isolated()
    with common.settlement_scope(execution.settlement_domain), common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_settlement_cleanup')} WHERE permit_id=%s ORDER BY id", (execution.permit_id,))
        return [dict(row) for row in cur.fetchall()]


def make_cleanup_due(execution):
    require_isolated()
    with common.settlement_scope(execution.settlement_domain), common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {common._table('operation_settlement_cleanup')} SET next_attempt_at=now() WHERE permit_id=%s AND state='pending'", (execution.permit_id,))


def rollback_snapshot(task, execution):
    require_isolated()
    with common.settlement_scope(execution.settlement_domain), common._connect() as conn, conn.cursor() as cur:
        snapshot = {}
        for table, field, value in (
            ("operation_tasks", "id", task["id"]), ("operation_runs", "id", task["run"]["id"]),
            ("operation_events", "run_id", task["run"]["id"]), ("operation_resources", "run_id", task["run"]["id"]),
            ("account_operation_leases", "run_id", task["run"]["id"]),
            ("operation_settlement_receipts", "permit_id", execution.permit_id),
            ("operation_settlement_cleanup", "permit_id", execution.permit_id),
            ("operation_execution_permits", "permit_id", execution.permit_id),
            ("operation_execution_permit_scopes", "permit_id", execution.permit_id),
        ):
            cur.execute(f"SELECT * FROM {common._table(table)} WHERE {field}=%s", (value,))
            snapshot[table] = [dict(row) for row in cur.fetchall()]
        return snapshot
