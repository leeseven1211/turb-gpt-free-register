"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import store
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("native_retry_collection_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with store._connect() as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def concurrent_replay_creates_only_one_new_attempt_facts_1(originals):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT run_no FROM {store._table('operation_runs')} WHERE task_id=%s ORDER BY run_no",
                        (originals[0]["task_id"],))
    return cur.fetchall()




def managed_retry_round_links_only_new_runs_and_emits_outbox_in_collection_facts_3():
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""SELECT tr.round_id,l.target_round_id,l.task_id,l.run_id,r.run_no,
                    (r.data->>'bulk_target_round_id')::bigint AS marker
                FROM {store._table('operation_batch_run_links')} l
                JOIN {store._table('operation_batch_target_rounds')} tr ON tr.id=l.target_round_id
                JOIN {store._table('operation_runs')} r ON r.id=l.run_id ORDER BY l.task_id,r.run_no""")
    return cur.fetchall()


def managed_retry_round_links_only_new_runs_and_emits_outbox_in_collection_facts_4(retry):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""SELECT count(*) AS n FROM {store._table('operation_projection_outbox')} outbox
                JOIN {store._table('operation_batch_target_rounds')} tr ON tr.id=outbox.target_round_id
                WHERE tr.round_id=%s AND outbox.event_kind='submitted'""", (retry["id"],))
    return cur.fetchone()
