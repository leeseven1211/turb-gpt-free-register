"""在随机测试库内制造未提交的进度，并独立读取待办。"""
from contextlib import contextmanager
from time import monotonic, sleep

from core.storage import postgres, records
from tests.storage_support.account_statement_capture import observe_statements
from tests.storage_support.isolation import require_isolated


def pending_payloads(job_id):
    require_isolated()
    with postgres.connect() as conn:
        rows = conn.execute(
            f"SELECT payload FROM {postgres.qualified('registration_projection_pending')} "
            "WHERE kind='job' AND source_id=%s ORDER BY id", (int(job_id),),
        ).fetchall()
        return [row[0] for row in rows]


@contextmanager
def fail_pending_insert():
    require_isolated()

    def reject(statement):
        if 'registration_projection_pending' in statement and statement.lstrip().startswith('INSERT INTO'):
            raise RuntimeError("注入投影待办写入中断")

    with observe_statements(reject):
        yield


@contextmanager
def uncommitted_stage(job_id):
    """令另一个连接在读取或写入同一 Job 时等待，随后提交新阶段。"""
    require_isolated()
    with records.transaction() as conn:
        records.patch_row(records.JOBS, job_id, {
            "progress_stage": "network",
            "progress_steps": {"network": {"state": "running", "transition_id": "first-stage"}},
        }, conn=conn)
        yield
        until = monotonic() + 10
        while monotonic() < until:
            if conn.execute(
                "SELECT EXISTS (SELECT FROM pg_stat_activity "
                "WHERE pg_backend_pid()=ANY(pg_blocking_pids(pid))) AS waiting"
            ).fetchone()["waiting"]:
                return
            sleep(.02)
        raise AssertionError("另一进程未等待当前事务释放 Job")


def check_worker_schema(schema):
    require_isolated(schema)
    records.init()


@contextmanager
def publish_progress_during_startup(job_id):
    """读取中断候选后，另一连接先提交进度。"""
    from unittest.mock import patch

    require_isolated()
    read = records.list_rows
    changed = []

    def publish(table, *args, **kwargs):
        rows = read(table, *args, **kwargs)
        if table == records.JOBS and not changed:
            changed.append(records.patch_row(records.JOBS, job_id, {"progress_stage": "email"}))
        return rows

    with patch.object(records, "list_rows", publish):
        yield
    if changed != [True]:
        raise AssertionError("未触发预期并发进度提交")


@contextmanager
def fail_pending_ack():
    require_isolated()

    def reject(statement):
        if 'registration_projection_pending' in statement and statement.lstrip().startswith('DELETE FROM'):
            raise RuntimeError("注入投影确认失败")

    with observe_statements(reject):
        yield


@contextmanager
def fail_registration_run_insert():
    require_isolated()

    def reject(statement):
        if 'registration_runs' in statement and statement.lstrip().startswith('INSERT INTO'):
            raise RuntimeError("注入注册 Run 写入中断")

    with observe_statements(reject):
        yield


def source_counts():
    require_isolated()
    with postgres.connect() as conn:
        return tuple(
            conn.execute(f"SELECT count(*) FROM {postgres.qualified(table)}").fetchone()[0]
            for table in (
                'registration_jobs', 'registration_attempts', 'registration_runs', 'registration_projection_pending',
            )
        )


def relink_retry_attempt(child: dict) -> None:
    """在隔离库重放重试子任务的兼容关联，不向测试暴露事务或内部接口。"""
    from core.storage import db_legacy

    require_isolated()
    db_legacy._ensure_registration_attempt_job(dict(child))
