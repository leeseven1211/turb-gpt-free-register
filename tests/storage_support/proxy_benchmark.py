"""代理维护基准的隔离建数与连接观测；仅显式基准入口调用。"""
from contextlib import contextmanager
from unittest.mock import patch
import time

import psycopg
from core.storage import postgres as postgres_store, records as record_store
from core.storage.proxy import pool as store
from tests.storage_support.isolation import require_isolated


def prepare_maintenance_dataset(now, old, expires, history_old):
    require_isolated()
    with record_store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"INSERT INTO {postgres_store.qualified(store.LEASES.name)} "
                    "(lease_id, provider, endpoint, proxy_url, state, acquired_at, expires_at, created_at, updated_at) "
                    "SELECT 'anchor-' || n, '1024proxy', 'bench-' || n || ':80', 'http://bench-' || n || ':80', "
                    "'leased', %s, %s, %s, %s FROM generate_series(1, 500) n", (now, expires, now, now))
        cur.execute(f"INSERT INTO {postgres_store.qualified(store.RESOURCES.name)} "
                    "(resource_id, profile_key, provider, state, anchor_lease_id, checked_at, expires_at, "
                    "last_used_at, created_at, updated_at, data) SELECT 'active-' || n, 'bench', '1024proxy', "
                    "CASE WHEN n <= 409 THEN 'cooldown' ELSE 'ready' END, 'anchor-' || n, %s, %s, %s, %s, %s, "
                    "jsonb_build_object('cooldown_until', %s::text) FROM generate_series(1, 500) n",
                    (now, expires, old, now, now, expires))
        cur.execute(f"INSERT INTO {postgres_store.qualified(store.RESOURCES.name)} "
                    "(resource_id, profile_key, provider, state, expires_at, last_used_at, created_at, updated_at) "
                    "SELECT 'terminal-' || n, 'old', '1024proxy', (ARRAY['failed','retired','expired'])[1 + n %% 3], "
                    "%s, %s, %s, %s FROM generate_series(1, 40000) n", (old, old, old, old))
        cur.execute(f"ANALYZE {postgres_store.qualified(store.RESOURCES.name)}")
        cur.execute(f"ANALYZE {postgres_store.qualified(store.LEASES.name)}")
        cur.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT * FROM "
                    f"{postgres_store.qualified(store.RESOURCES.name)} "
                    "WHERE state IN ('failed','retired','expired') AND updated_at <= %s "
                    "ORDER BY updated_at, id LIMIT 200", (history_old,))
        plan = cur.fetchone()["QUERY PLAN"][0]

    return plan


@contextmanager
def instrument_maintenance(metrics, metrics_lock, tx_state):
    require_isolated()
    original_execute = psycopg.Cursor.execute
    original_transaction = record_store.transaction
    def execute(cursor, query, params=None, **kwargs):
        start = time.perf_counter()
        result = original_execute(cursor, query, params, **kwargs)
        elapsed = (time.perf_counter() - start) * 1000
        with metrics_lock:
            metrics["sql"] += 1
            if getattr(tx_state, "maintenance_worker", False):
                metrics["maintenance_sql"] += 1
            if params and params[0] == "proxy-pool-capacity" and "advisory" in str(query):
                metrics["capacity_wait_ms"].append(elapsed)
                tx_state.capacity_since = time.perf_counter()
        return result

    @contextmanager
    def transaction():
        start = time.perf_counter()
        with original_transaction() as conn:
            with metrics_lock:
                metrics["connection_wait_ms"].append((time.perf_counter() - start) * 1000)
            tx_state.capacity_since = None
            yield conn
        if tx_state.capacity_since is not None:
            with metrics_lock:
                metrics["capacity_hold_ms"].append((time.perf_counter() - tx_state.capacity_since) * 1000)

    with patch.object(record_store, "transaction", side_effect=transaction), \
         patch.object(psycopg.Cursor, "execute", execute):
        yield


def expire_terminal_history(history_old, cutoff):
    require_isolated()
    with record_store.transaction() as conn, conn.cursor() as cur:
        cur.execute(f"UPDATE {postgres_store.qualified(store.RESOURCES.name)} "
                    "SET updated_at = %s WHERE state IN ('failed','retired','expired')", (history_old,))
        cur.execute(f"ANALYZE {postgres_store.qualified(store.RESOURCES.name)}")
        cur.execute(f"EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT * FROM "
                    f"{postgres_store.qualified(store.RESOURCES.name)} "
                    "WHERE state IN ('failed','retired','expired') AND updated_at <= %s "
                    "ORDER BY updated_at, id LIMIT 200", (cutoff,))
        plan = cur.fetchone()["QUERY PLAN"][0]

    return plan


def probe_ready_read():
    require_isolated()
    with record_store.transaction() as conn:
        return record_store.count_rows(store.RESOURCES, where="state = 'ready'", conn=conn)
