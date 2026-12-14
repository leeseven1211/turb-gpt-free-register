"""容量观察测试的独立请求与批次运行快照。"""
from core.storage import postgres
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated


def execution_request(run_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {postgres.qualified('operation_execution_requests')} WHERE execution_key=%s",
                    (f"operation_run:{run_id}",))
        return cur.fetchone()


def managed_batch_runs(batch_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT id FROM {store._table('operation_runs')} WHERE batch_id=%s ORDER BY id", (batch_id,))
        return [store.get_run(row["id"]) for row in cur.fetchall()]


def age_execution_request(execution_key):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres.qualified('operation_execution_requests')} "
                    "SET seen_at=now()-interval '20 seconds' WHERE execution_key=%s", (execution_key,))


def execution_request_count():
    require_isolated()
    with postgres.connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT count(*) FROM {postgres.qualified('operation_execution_requests')}")
        return cur.fetchone()[0]


from contextlib import contextmanager
from unittest.mock import patch
import threading
from psycopg import Cursor


@contextmanager
def measure_wait_observation():
    require_isolated()
    queries = []
    original = Cursor.execute
    observer_thread = threading.get_ident()

    def capture(cursor, query, params=None, **kwargs):
        if threading.get_ident() == observer_thread:
            text = str(query)
            queries.append({'request_insert': 'INSERT INTO' in text and 'operation_execution_requests' in text,
                            'write': text.lstrip().upper().startswith(('INSERT', 'UPDATE', 'DELETE'))})
        return original(cursor, query, params, **kwargs)

    with patch.object(Cursor, 'execute', capture):
        yield queries
