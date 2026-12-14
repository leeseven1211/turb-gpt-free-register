"""投影回归专用固定实体写入和独立原始行读取。"""
from psycopg.rows import dict_row
from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def _create(table, fields):
    require_isolated()
    from psycopg.types.json import Jsonb
    fields = {key: Jsonb(value) if isinstance(value, (dict, list)) else value for key, value in fields.items()}
    names = list(fields)
    with pg.connect(row_factory=dict_row) as conn:
        return conn.execute(f"INSERT INTO {pg.qualified(table)} ({','.join(pg.quote_identifier(name) for name in names)}) "
                            f"VALUES ({','.join(['%s'] * len(names))}) RETURNING id", list(fields.values())).fetchone()['id']


def create_projection_batch(fields):
    return _create('operation_batches', fields)


def create_source_job(fields):
    return _create('registration_jobs', fields)


def create_source_attempt(fields):
    return _create('registration_attempts', fields)


def create_projection_task(fields):
    return _create('operation_tasks', fields)


def create_projection_run(fields):
    return _create('operation_runs', fields)


def create_source_run(fields):
    return _create('registration_runs', fields)


def create_source_event(fields):
    return _create('registration_events', fields)


def _snapshot(table, row_id):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        return conn.execute(f"SELECT * FROM {pg.qualified(table)} WHERE id=%s", (row_id,)).fetchone()


def projection_run(row_id):
    return _snapshot('operation_runs', row_id)


def projection_task(row_id):
    return _snapshot('operation_tasks', row_id)


def projection_batch(row_id):
    return _snapshot('operation_batches', row_id)


def projection_queue(row_id):
    return _snapshot('operation_projection_queue', row_id)


def source_run(row_id):
    return _snapshot('registration_runs', row_id)


def source_job(row_id):
    return _snapshot('registration_jobs', row_id)


def bind_job_attempt(job_id, attempt_id):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('registration_jobs')} SET attempt_id=%s WHERE id=%s", (attempt_id, job_id))


def select_current_run(task_id, run_id, *, running=False):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('operation_tasks')} SET last_run_id=%s"
                     + (",status='running'" if running else '') + ' WHERE id=%s', (run_id, task_id))


def make_projection_retry_due(queue_id):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('operation_projection_queue')} SET available_at=now() WHERE id=%s", (queue_id,))


def source_events_for_task(task_id):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        return conn.execute(f"SELECT *,xmin::text AS xmin FROM {pg.qualified('operation_events')} "
                            "WHERE task_id=%s AND source_system='registration_events' ORDER BY source_id", (task_id,)).fetchall()


def projected_events(*, xmin=False):
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        return list(conn.execute(f"SELECT *{',xmin::text AS xmin' if xmin else ''} FROM {pg.qualified('operation_events')} "
                                 "WHERE source_system='registration_events' ORDER BY source_id").fetchall())


def registration_source_snapshot():
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        return {name: list(conn.execute(f'SELECT * FROM {pg.qualified(name)} ORDER BY id').fetchall())
                for name in ('registration_jobs', 'registration_attempts', 'registration_runs', 'registration_events')}


def correct_source_event(event_uuid):
    require_isolated()
    from psycopg.types.json import Jsonb
    with pg.connect() as conn:
        conn.execute(f'UPDATE {pg.qualified("registration_events")} SET message=%s,detail=%s WHERE event_uuid=%s',
                     ('corrected message', Jsonb({'ordinal': 2}), event_uuid))
