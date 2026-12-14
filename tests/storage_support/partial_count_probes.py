"""历史部分成功统计的独立写入、读取计划与事务探针。"""
from collections import Counter
from contextlib import contextmanager
from contextvars import ContextVar
from unittest.mock import patch
from psycopg import Cursor
from psycopg.types.json import Jsonb
from core.storage.operations import bulk, bulk_common as common, store
from tests.storage_support.bulk_partial_targets import set_target
from tests.storage_support.isolation import require_isolated

_active = ContextVar("partial_count_probe_cursor", default=None)


@contextmanager
def scope():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _active.set((conn, cur))
        try:
            yield
        finally:
            _active.reset(token)


def _marker(query):
    return "repeatable_read_only" if str(query) == "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY" else None


@contextmanager
def measured_queries():
    require_isolated()
    markers = []
    original = Cursor.execute

    def measured(cursor, query, *args, **kwargs):
        markers.append(_marker(query))
        return original(cursor, query, *args, **kwargs)

    with patch.object(Cursor, "execute", measured):
        yield markers


def batch_outcomes(batch, outcomes, *, operation, paused):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common.table('operation_batch_target_rounds')} WHERE batch_id=%s ORDER BY ordinal", (batch["id"],))
        targets = [dict(row) for row in cur.fetchall()]
        for target, outcome in zip(targets, outcomes):
            set_target(cur, target, outcome)
        values = dict(Counter(outcomes))
        cur.execute(f"UPDATE {common.table('operation_batch_rounds')} SET counts=%s,state='completed' WHERE id=%s", (Jsonb(values), batch["round_id"]))
        cur.execute(f"UPDATE {common.table('operation_batch_controls')} SET counts=%s,state=%s,is_paused=%s,action_key=%s WHERE batch_id=%s",
                    (Jsonb(values), "active" if paused else "ended", paused, operation, batch["id"]))
        return targets


def attention_retry(batch_id, round_id):
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {common.table('operation_batch_target_rounds')} WHERE round_id=%s", (round_id,))
        target = dict(cur.fetchone())
        set_target(cur, target, "attention_required")
        cur.execute(f"UPDATE {common.table('operation_batch_rounds')} SET counts=%s,state='completed' WHERE id=%s", (Jsonb({"attention_required": 1}), round_id))
        cur.execute(f"UPDATE {common.table('operation_batch_controls')} SET counts=%s,state='ended' WHERE batch_id=%s", (Jsonb({"attention_required": 2}), batch_id))
        return target


def list_source_plans(name):
    require_isolated()
    original = Cursor.execute
    queries = []

    def measured(cursor, query, params=None, *args, **kwargs):
        queries.append((str(query), params))
        return original(cursor, query, params, *args, **kwargs)

    with patch.object(Cursor, "execute", measured):
        result = bulk.list_batches(q=name)
    plans = []
    with store._connect() as conn, conn.cursor() as cur:
        for query, params in queries:
            if "operation_runs" not in query:
                continue
            cur.execute("EXPLAIN (ANALYZE, FORMAT JSON) " + query, params)
            plans.append(next(iter(cur.fetchone().values()))[0]["Plan"])
    return result, len(queries), plans


def delete_protected_parent(kind, identity):
    conn, cur = _active.get()
    table, column = {"canonical_target": ("operation_selection_targets", "id"),
                     "control": ("operation_batch_controls", "batch_id")}[kind]
    with conn.transaction():
        cur.execute(f"DELETE FROM {common.table(table)} WHERE {column}=%s", (identity,))


def preserve_empty_counts(row, round_id):
    require_isolated()
    return common.preserve_partial_counts(_active.get()[1], row, round_id=round_id)
