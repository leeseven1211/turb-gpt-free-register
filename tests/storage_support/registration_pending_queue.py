"""待办队列隔离观测和实际事务。"""
from contextlib import contextmanager

from psycopg.rows import dict_row

from core.storage import postgres as pg
from tests.storage_support.isolation import require_isolated


def schema_state():
    schema = require_isolated()
    with pg.connect() as conn:
        versions = conn.execute(f"SELECT version FROM {pg.qualified('registration_schema_migrations')}").fetchall()
        indexes = conn.execute('SELECT indexname FROM pg_indexes WHERE schemaname=%s', (schema,)).fetchall()
        return {item[0] for item in versions}, {item[0] for item in indexes}


def pending():
    require_isolated()
    with pg.connect(row_factory=dict_row) as conn:
        return conn.execute(f"SELECT * FROM {pg.qualified('registration_projection_pending')} ORDER BY id").fetchall()


def as_v2():
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"DELETE FROM {pg.qualified('registration_schema_migrations')} WHERE version=3")
        conn.execute(f"DROP TABLE IF EXISTS {pg.qualified('registration_projection_pending')}")
        for name in ('registration_events_job_id_idx', 'registration_events_run_id_idx'):
            conn.execute(f"DROP INDEX IF EXISTS {pg.qualified(name)}")


def expire(row_id):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"UPDATE {pg.qualified('registration_projection_pending')} "
                     "SET leased_until=now()-interval '1 second',available_at=now()-interval '1 second' WHERE id=%s",
                     (row_id,))


@contextmanager
def hold(row_id):
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"SELECT id FROM {pg.qualified('registration_projection_pending')} WHERE id=%s FOR UPDATE", (row_id,))
        yield


def enqueue_sources():
    require_isolated()
    from core.storage.registration import projection_pending as queue
    with pg.connect() as conn:
        ids = queue.enqueue_many(conn, 'job', [5, 6, 5])
        queue.ack(conn, [ids[0]])
        queue.enqueue(conn, 'account', 5, {'private': 'ignored'})
        queue.enqueue(conn, 'legacy_task', 8)
        queue.enqueue(conn, 'job', 5, {'metadata': True})
        return ids, queue.list_job_pending(conn, 5)


def enqueue_facts(count):
    require_isolated()
    from core.storage.registration import projection_pending as queue
    with pg.connect() as conn:
        return queue.enqueue_many(conn, 'fact', range(1, count + 1))


def claim(limit=100):
    require_isolated()
    from core.storage.registration import projection_pending as queue
    return queue.claim(limit=limit)


def settle(rows, done):
    require_isolated()
    from core.storage.registration import projection_pending as queue
    queue.settle(rows, done)


def append_job_steps(items):
    require_isolated()
    from core.storage.registration import projection_pending as queue
    with pg.connect() as conn:
        queue.enqueue(conn, 'job', 51, {'transitions': items})
        queue.enqueue(conn, 'job', 51, items[0])
        return queue.list_job_pending(conn, 51)


@contextmanager
def fail_next_enqueue():
    require_isolated()
    with pg.connect() as conn:
        conn.execute(f"ALTER TABLE {pg.qualified('registration_projection_pending')} "
                     "ADD CONSTRAINT reject_new_fact CHECK (kind <> 'fact') NOT VALID")
    try:
        yield
    finally:
        with pg.connect() as conn:
            conn.execute(f"ALTER TABLE {pg.qualified('registration_projection_pending')} "
                         "DROP CONSTRAINT reject_new_fact")


def owns(rows):
    require_isolated()
    from core.storage.registration import projection_pending as queue
    with pg.connect() as conn:
        return queue.owns(conn, rows)


def status():
    require_isolated()
    from core.storage.registration import projection_pending as queue
    return queue.status()
