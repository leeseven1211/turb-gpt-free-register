"""流式归档并发回归的有限事实变更和真实行锁。"""
from contextlib import contextmanager
from core.storage import postgres
from tests.storage_support.isolation import require_isolated


def verify_archive_released_locks(task_id, run_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute("SET LOCAL lock_timeout='200ms'")
        conn.execute(f"LOCK TABLE {postgres.qualified('registration_jobs')} IN ACCESS EXCLUSIVE MODE NOWAIT")
        conn.execute(f"LOCK TABLE {postgres.qualified('operation_events')} IN ACCESS EXCLUSIVE MODE NOWAIT")
        conn.execute(f"SELECT id FROM {postgres.qualified('operation_runs')} WHERE id=%s FOR UPDATE NOWAIT", (run_id,))
        conn.execute(f"SELECT id FROM {postgres.qualified('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT", (task_id,))


def event_evidence_tokens(task_id, run_id):
    require_isolated()
    from core.storage.operations.diagnostics import diagnostic_event_token_sql
    with postgres.connect() as conn:
        return conn.execute(f"SELECT {diagnostic_event_token_sql(event_alias='e')} "
                            f"FROM {postgres.qualified('operation_events')} e WHERE e.task_id=%s AND e.run_id=%s ORDER BY e.id",
                            (task_id, run_id)).fetchall()


@contextmanager
def hold_terminal_tasks(ids):
    require_isolated()
    with postgres.connect() as holder:
        holder.execute(f"SELECT FROM {postgres.qualified('operation_tasks')} WHERE id=ANY(%s) FOR UPDATE", (ids,))
        yield


def protect_managed_tasks(ids):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET data='{{\"bulk_target_round_id\":1}}' WHERE id=ANY(%s)", (ids,))


def mark_history_task_running(task_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET status='running' WHERE id=%s", (task_id,))


def attach_batch_reference(reference, batch_id, task_id, run_id):
    require_isolated()
    if reference not in {'projection', 'run', 'task'}:
        raise ValueError('未知归档批次引用')
    with postgres.connect() as conn:
        if reference == 'projection':
            conn.execute(f"INSERT INTO {postgres.qualified('operation_projection_queue')} (batch_id) VALUES (%s)", (batch_id,))
        elif reference == 'run':
            conn.execute(f"UPDATE {postgres.qualified('operation_runs')} SET batch_id=%s WHERE id=%s", (batch_id, run_id))
        else:
            conn.execute(f"UPDATE {postgres.qualified('operation_tasks')} SET batch_id=%s WHERE id=%s", (batch_id, task_id))


def remaining_batch_count():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(f"SELECT count(*) FROM {postgres.qualified('operation_batches')}").fetchone()[0]


def mark_history_batch_running(batch_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_batches')} SET status='running' WHERE id=%s", (batch_id,))


def history_event_ids():
    require_isolated()
    with postgres.connect() as conn:
        return [row[0] for row in conn.execute(f"SELECT id FROM {postgres.qualified('operation_events')} ORDER BY id")]


def grow_event_message(event_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_events')} SET message=repeat('x',8192) WHERE id=%s", (event_id,))


def first_history_event_id():
    require_isolated()
    with postgres.connect() as conn:
        return conn.execute(f"SELECT min(id) FROM {postgres.qualified('operation_events')}").fetchone()[0]


def claim_archive_run(run_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"INSERT INTO {postgres.qualified('operation_execution_permits')} "
                     "(permit_id,execution_key,execution_id,run_id,task_type,owner) VALUES ('claim','work','exec',%s,'test','{}')", (run_id,))


def release_archive_run(run_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"UPDATE {postgres.qualified('operation_execution_permits')} SET released_at=now() WHERE run_id=%s", (run_id,))


def cross_link_event(task_id, run_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"INSERT INTO {postgres.qualified('operation_events')} "
                     "(event_uuid,task_id,run_id,source_system,source_id,stage,message) "
                     "VALUES ('cross-link',%s,%s,'legacy','legacy','test','legacy')", (task_id, run_id))


class BusyArchiveRun:
    def __init__(self, holder):
        self.__holder = holder

    def close(self):
        self.__holder = None

    def verify_task_unlocked(self, task_id):
        self.__holder.execute(f"SELECT id FROM {postgres.qualified('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT", (task_id,))


@contextmanager
def hold_archive_run(run_id):
    require_isolated()
    with postgres.connect() as holder:
        holder.execute(f"SELECT id FROM {postgres.qualified('operation_runs')} WHERE id=%s FOR UPDATE", (run_id,))
        facts = BusyArchiveRun(holder)
        try:
            yield facts
        finally:
            facts.close()


def change_archived_event(task_id, run_id, event_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"SELECT id FROM {postgres.qualified('operation_runs')} WHERE id=%s FOR UPDATE NOWAIT", (run_id,))
        conn.execute(f"SELECT id FROM {postgres.qualified('operation_tasks')} WHERE id=%s FOR UPDATE NOWAIT", (task_id,))
        conn.execute(f"UPDATE {postgres.qualified('operation_events')} SET message='new' WHERE id=%s", (event_id,))


def add_unfinished_archive_dependency():
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"INSERT INTO {postgres.qualified('operation_task_dependencies')} "
                     "(parent_source_system,parent_source_id,child_source_system,child_source_id,dependency_type) "
                     "VALUES ('retention-test','task','other','2','wait')")


def extend_history_events(task_id):
    require_isolated()
    with postgres.connect() as conn:
        conn.execute(f"INSERT INTO {postgres.qualified('operation_events')} "
                     "(event_uuid,task_id,source_system,source_id,stage,message) "
                     "SELECT 'extra-'||n,%s,'extra',n::text,'test','history' FROM generate_series(1,2500) n", (task_id,))
