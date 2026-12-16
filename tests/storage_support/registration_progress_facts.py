"""隔离 PostgreSQL 中按插入顺序读取注册进度事件、行版本和语句次数。"""
from collections import Counter
from contextlib import contextmanager
from unittest.mock import patch

from psycopg.rows import dict_row

from core.storage import postgres
from tests.storage_support.account_statement_capture import observe_statements
from tests.storage_support.isolation import require_isolated


@contextmanager
def count_progress_statements(*, fail_at=None):
    table = f"{require_isolated()}.operation_events"
    counts = Counter()

    def observe(statement):
        sql = " ".join(statement.replace('"', '').split())
        if sql.startswith(f"INSERT INTO {table} ") or sql.startswith(f"UPDATE {table} "):
            counts["writes"] += 1
            if counts["writes"] == fail_at:
                raise RuntimeError("注入跨块进度事件写入失败")
        elif sql.startswith("SELECT ") and f" FROM {table} " in sql:
            counts["reads"] += 1

    with observe_statements(observe):
        yield counts


def progress_events(task_id):
    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn:
        return conn.execute(
            f"SELECT *, xmin::text AS xmin FROM {postgres.qualified('operation_events')} "
            "WHERE task_id=%s AND source_system IN ('registration_progress', 'registration_progress_events') "
            "ORDER BY id", (task_id,),
        ).fetchall()


def project_ordered_progress(job_id, task_id, run_id, history, updated_at):
    from core.storage.operations.projection_registration_run import _upsert_registration_progress_events

    require_isolated()
    with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
        _upsert_registration_progress_events(
            cur, job_id=job_id, task_id=task_id, run_id=run_id, task_type="registration",
            progress_steps=history, updated_at=updated_at,
        )


def project_with_obsolete_pointer(job):
    """模拟当前 Run 在定位后已变更，仍由真实 PostgreSQL 判定 CAS 条件。"""
    from core.storage.operations import projection_registration_job as projection

    require_isolated()
    original = projection._lock_current_task

    def obsolete(*args):
        return {**original(*args), "last_run_id": -1}

    with patch.object(projection, "_lock_current_task", obsolete):
        with postgres.connect(row_factory=dict_row) as conn, conn.cursor() as cur:
            projection._upsert_registration_job(cur, job, {}, {})


def project_cancelled(ids, completed_at, *, fail_enqueue=False):
    from core.storage.operations import projection
    from core.storage.operations.projection_registration_run import _project_cancelled_registration_jobs

    require_isolated()
    if fail_enqueue:
        with patch.object(projection, "enqueue_batch_projection", side_effect=RuntimeError("注入批次入队失败")):
            return _project_cancelled_registration_jobs(ids, completed_at=completed_at, error_message="批停")
    return _project_cancelled_registration_jobs(ids, completed_at=completed_at, error_message="批停")
