"""有限数据库事实与原事务作用域；用例保留独立断言。"""
from contextlib import contextmanager
from contextvars import ContextVar
from core.storage.operations import common
from core.storage import postgres
from psycopg.rows import dict_row
from tests.storage_support.isolation import require_isolated

_cursor = ContextVar("settlement_recovery_postgres_facts_cursor", default=None)


@contextmanager
def scope_1():
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        token = _cursor.set(cur)
        try:
            yield
        finally:
            _cursor.reset(token)


def managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_1(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""UPDATE {common._table('operation_runs')} run
                    SET data=run.data || jsonb_build_object('bulk_target_round_id',link.target_round_id)
                    FROM {common._table('operation_batch_run_links')} link
                    WHERE link.run_id=run.id AND run.batch_id=%s""", (batch["id"],))


def managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_2(batch):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""SELECT task.*,link.target_round_id FROM {common._table('operation_tasks')} task
                    JOIN {common._table('operation_batch_run_links')} link ON link.task_id=task.id
                    WHERE task.batch_id=%s""", (batch["id"],))
    return cur.fetchone()




def managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_4(target_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT source_revision FROM {common._table('operation_batch_target_rounds')} WHERE id=%s",
                            (target_id,))
    return cur.fetchone()




def managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_6(target_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"SELECT source_revision FROM {common._table('operation_batch_target_rounds')} WHERE id=%s",
                            (target_id,))
    return cur.fetchone()


def managed_recovery_after_ready_domain_drift_locks_exact_target_and_emits_once_facts_7(before, target_id):
    require_isolated()
    cur = _cursor.get()
    cur.execute(f"""SELECT COUNT(*) AS count FROM {common._table('operation_projection_outbox')}
                    WHERE target_round_id=%s AND source_revision=%s AND event_kind='recovered'""",
                    (target_id, before + 1))
    return cur.fetchone()
