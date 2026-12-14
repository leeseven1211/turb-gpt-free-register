"""真实投影事务的有界连接、独立行读数和并发锁观测。"""
from contextlib import contextmanager, ExitStack
from threading import Event, local
from unittest.mock import patch

from psycopg import Cursor, Error
from core.storage.operations import common, projection, projection_batches, projection_registration_job
from tests.storage_support.isolation import require_isolated


def prepare_terminal_projection_run(job_id):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"""SELECT r.id AS run_id, t.id AS task_id, t.batch_id
            FROM {common._table('operation_runs')} r
            JOIN {common._table('operation_tasks')} t ON t.id=r.task_id
            WHERE r.source_system='registration_jobs' AND r.source_id=%s""", (str(job_id),))
        fixture = dict(cur.fetchone())
        # Task 保持终态，只制造 Run 与 Batch 之间的锁竞争。
        cur.execute(f"UPDATE {common._table('operation_runs')} SET status='running' WHERE id=%s", (fixture["run_id"],))
    return {**fixture, "job_id": job_id}


def projection_statuses(fixture):
    require_isolated()
    with common._connect() as conn, conn.cursor() as cur:
        cur.execute(f"SELECT status FROM {common._table('operation_runs')} WHERE id=%s", (fixture["run_id"],))
        run_status = cur.fetchone()["status"]
        cur.execute(f"SELECT status FROM {common._table('operation_tasks')} WHERE id=%s", (fixture["task_id"],))
        return run_status, cur.fetchone()["status"]


def allow_runtime_closeout(fixture):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_runs')} SET batch_id=%s,log_file='' WHERE id=%s",
                     (fixture["batch_id"], fixture["run_id"]))


def set_projection_task_running(fixture):
    require_isolated()
    with common._connect() as conn:
        conn.execute(f"UPDATE {common._table('operation_tasks')} SET status='running' WHERE id=%s", (fixture["task_id"],))


class ProjectionLockRace:
    """通过指定锁阶段同步两条业务路径，所有实际 SQL 仅留在夹具。"""
    def __init__(self, fixture, scenario):
        require_isolated()
        if scenario not in {"batch", "runtime", "task"}:
            raise ValueError("未知投影锁场景")
        self.fixture = fixture
        self.scenario = scenario
        self.participant = local()
        self.database_failures = []
        self.observed_paths = []
        self.repair_finished = Event()
        self.batch_locked = Event()
        self.sync_requests_run = Event()
        self.runtime_locked_run = Event()
        self.projection_requests_run = Event()
        self.repair_requests_task = Event()

    @staticmethod
    def _await(event, message):
        if not event.wait(5):
            raise AssertionError(message)

    def run_participant(self, role, action):
        self.participant.role = role
        try:
            if role == "sync":
                if self.scenario == "batch":
                    self._await(self.repair_finished, "投影没有完成真实 Run 修复")
                elif self.scenario == "task":
                    self._await(self.repair_requests_task, "投影没有进入真实 Task 收口")
            if role == "projection" and self.scenario == "runtime":
                self._await(self.runtime_locked_run, "运行时没有取得真实 Run 行锁")
            return action()
        except Error as exc:
            self.database_failures.append((role, type(exc).__name__, exc.sqlstate, exc.diag.message_primary))

    @contextmanager
    def observing(self):
        require_isolated()
        real_connect = common._connect
        real_execute = Cursor.execute
        real_upsert_batch = projection_registration_job._upsert_batch
        real_project_events = projection._project_registration_fact_events
        real_refresh = projection_batches._refresh_batch

        @contextmanager
        def bounded_connect():
            with real_connect() as conn:
                conn.execute("SET LOCAL statement_timeout='5000ms'")
                yield conn

        def observed_execute(cursor, query, params=None, **kwargs):
            # ORM 与手写 SQL 对小写标识符的引号选择等价；探针只规范化
            # 引号/大小写，触发点、真实执行、物理锁和等待次序全部保留。
            sql = str(query).replace('"', '').casefold()
            role = getattr(self.participant, "role", "")
            if self.scenario in {"batch", "task"} and role == "sync" and sql.lstrip().startswith("insert into"):
                if common._table("operation_runs").replace('"', '').casefold() in sql:
                    self.observed_paths.append("同步写入同一 Run" if self.scenario == "batch" else "同步持有 Task 并请求 Run")
                    self.sync_requests_run.set()
            if self.scenario == "task" and role == "projection" and common._table("operation_tasks").replace('"', '').casefold() in sql:
                if "set status=latest.status" in sql:
                    self.observed_paths.append("投影进入 Task 收口")
                    self.repair_requests_task.set()
                    self._await(self.sync_requests_run, "同步没有取得 Task 锁后进入真实 Run UPSERT")
            if self.scenario == "runtime" and role == "projection" and "with latest_fact as" in sql:
                self.observed_paths.append("投影请求 Run")
                self.projection_requests_run.set()
            result = real_execute(cursor, query, params, **kwargs)
            if (self.scenario == "runtime" and role == "runtime" and "for update of" in sql
                    and common._table("operation_runs").replace('"', '').casefold() in sql):
                self.observed_paths.append("运行时持有 Run")
                self.runtime_locked_run.set()
                self._await(self.projection_requests_run, "投影没有进入真实 Run 修复")
            return result

        def observed_batch(cur, **kwargs):
            batch_id = real_upsert_batch(cur, **kwargs)
            if getattr(self.participant, "role", "") == "sync":
                if self.fixture["batch_id"] != batch_id:
                    raise AssertionError("同步使用了不同 Batch")
                self.observed_paths.append("同步持有 Batch")
                self.batch_locked.set()
            return batch_id

        def observed_events(cur, batch_id):
            self.repair_finished.set()
            self._await(self.batch_locked, "同步没有取得真实 Batch 行锁")
            self._await(self.sync_requests_run, "同步没有进入真实 Run UPSERT")
            return real_project_events(cur, batch_id)

        def observed_refresh(cur, batch_id):
            result = real_refresh(cur, batch_id)
            if getattr(self.participant, "role", "") == "runtime":
                self.observed_paths.append("运行时完成 Batch 汇总")
            return result

        with ExitStack() as stack:
            stack.enter_context(patch.object(common, "_connect", bounded_connect))
            stack.enter_context(patch.object(Cursor, "execute", observed_execute))
            if self.scenario in {"batch", "task"}:
                stack.enter_context(patch.object(projection, "_PROJECTION_WRITE_RETRY_LIMIT", 1))
            if self.scenario == "batch":
                stack.enter_context(patch.object(projection_registration_job, "_upsert_batch", observed_batch))
                stack.enter_context(patch.object(projection, "_project_registration_fact_events", observed_events))
            if self.scenario == "runtime":
                stack.enter_context(patch.object(projection_batches, "_refresh_batch", observed_refresh))
            yield
