"""显式启用的真实代理进程验收：固定事实范围、许可和资源快照。"""
from psycopg.rows import dict_row
from core.storage import postgres, records
from core.storage.operations import common, legacy_task_store, permits, store
from tests.storage_support.isolation import require_isolated


def initialize_process_schema():
    schema = require_isolated()
    if common._schema_name() != schema:
        raise AssertionError('真实进程验收要求独占同一测试schema')
    legacy_task_store._SCHEMA = schema
    legacy_task_store._READY_KEY = ''
    legacy_task_store.init()
    store.reset_ready()
    store.init()
    permits.ensure_tables()
    records.init()


def original_permit(origin):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {permits._permit_table()} WHERE permit_id=%s AND execution_id=%s",
                    (origin['permit_id'], origin['execution_id']))
        row = cur.fetchone()
        if row is None:
            raise AssertionError('original permit missing')
        return dict(row)


def original_resource(identity):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_resources')} WHERE id=%s AND run_id=%s AND resource_uuid=%s ORDER BY id",
                    (identity['resource']['id'], identity['origin']['run_id'], identity['resource']['resource_uuid']))
        rows = [dict(row) for row in cur.fetchall()]
        if len(rows) != 1:
            raise AssertionError('original operation resource missing')
        return rows[0]


def _fixed_rows(table, column=None, value=None, *, business=False):
    qualified = postgres.qualified(table) if business else common._table(table)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        query = f"SELECT * FROM {qualified}"
        if column is not None:
            query += f" WHERE {column}=%s"
        cur.execute(query + ' ORDER BY id', (value,) if column is not None else ())
        return [dict(row) for row in cur.fetchall()]


def original_business(identity):
    require_isolated()
    origin = identity['origin']
    return {key: _fixed_rows(table, column, value) for key, table, column, value in (
        ('tasks', 'operation_tasks', 'id', origin['task_id']),
        ('runs', 'operation_runs', 'id', origin['run_id']),
        ('events', 'operation_events', 'run_id', origin['run_id']),
        ('receipts', 'operation_settlement_receipts', 'run_id', origin['run_id']),
        ('dispositions', 'operation_settlement_dispositions', 'run_id', origin['run_id']),
    )}


def shared_proxy_snapshot():
    require_isolated()
    return {name: _fixed_rows(name, business=True) for name in ('proxy_leases', 'proxy_pool_resources')}


def original_cleanup_jobs(identity):
    require_isolated()
    origin = identity['origin']
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common._table('operation_settlement_cleanup')} WHERE permit_id=%s AND execution_id=%s ORDER BY id",
                    (origin['permit_id'], origin['execution_id']))
        return [dict(row) for row in cur.fetchall()]


def owned_process_snapshot(schema):
    require_isolated(schema)
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {permits._permit_table()} ORDER BY permit_id")
        permit_rows = [dict(row) for row in cur.fetchall()]
    return {'schema': schema, 'permits': permit_rows,
            'resources': _fixed_rows('operation_resources'),
            'cleanup': _fixed_rows('operation_settlement_cleanup'),
            'runs': _fixed_rows('operation_runs')}


def proxy_child_lease(lease_id):
    require_isolated()
    return records.get_row_by(records.PROXY_LEASES, 'lease_id', lease_id)


def release_owned_permit(origin, schema):
    require_isolated(schema)
    return permits.release(origin['permit_id'], origin['execution_id'], schema=schema, database_url=postgres.database_url())
