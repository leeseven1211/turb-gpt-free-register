"""真实 PostgreSQL 验证批次投影与同步写入之间的事务锁边界。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
from threading import Event, local
from unittest.mock import patch

from psycopg import Cursor, Error

from core.storage import records, registration
from core.storage.operations import common, projection, projection_batches, projection_registration_job, runtime, store
from tests.support_pg import PostgresTestCase


class ProjectionTransactionLockTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        records.init()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()

    def _terminal_registration(self):
        job_id = records.insert_row(records.JOBS, {
            "job_uuid": "projection-lock-job", "email": "projection-lock@example.test",
            "status": "failed", "job_type": "registration_resume", "batch_id": "projection-lock-batch",
            "created_at": "2026-10-08T12:00:00Z", "updated_at": "2026-10-08T12:02:00Z",
            "completed_at": "2026-10-08T12:02:00Z", "error_message": "合成并发测试失败事实",
        })
        projection.sync_registration_job(job_id)
        job = records.get_row(records.JOBS, job_id)
        source_run = registration.start_run(
            job["attempt_id"], job_id=job_id, action_type="registration_resume",
            execution_id="projection-lock-source", initial_status="running",
        )
        registration.finish_run(source_run["id"], status="failed", result_summary={})
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"""SELECT r.id AS run_id, t.id AS task_id, t.batch_id
                FROM {common._table('operation_runs')} r
                JOIN {common._table('operation_tasks')} t ON t.id=r.task_id
                WHERE r.source_system='registration_jobs' AND r.source_id=%s""", (str(job_id),))
            fixture = dict(cur.fetchone())
            # Task 保持终态，第一条回归只制造 Run 与 Batch 之间的锁循环。
            cur.execute(f"UPDATE {common._table('operation_runs')} SET status='running' WHERE id=%s",
                        (fixture["run_id"],))
        return {**fixture, "job_id": job_id}

    def test_registration_sync_and_projection_release_run_before_batch_refresh(self):
        fixture = self._terminal_registration()
        repair_finished, batch_locked, sync_requests_run = Event(), Event(), Event()
        participant = local()
        database_failures = []
        observed_paths = []
        real_connect = common._connect
        real_execute = Cursor.execute
        real_upsert_batch = projection_registration_job._upsert_batch
        real_project_events = projection._project_registration_fact_events

        @contextmanager
        def bounded_connect():
            with real_connect() as conn:
                conn.execute("SET LOCAL statement_timeout='5000ms'")
                yield conn

        def observed_execute(cursor, query, params=None, **kwargs):
            sql = str(query)
            if (getattr(participant, "role", "") == "sync"
                    and sql.lstrip().startswith("INSERT INTO")
                    and common._table("operation_runs") in sql):
                observed_paths.append("同步写入同一 Run")
                sync_requests_run.set()
            return real_execute(cursor, query, params, **kwargs)

        def observed_batch(cur, **kwargs):
            batch_id = real_upsert_batch(cur, **kwargs)
            if getattr(participant, "role", "") == "sync":
                self.assertEqual(fixture["batch_id"], batch_id)
                observed_paths.append("同步持有 Batch")
                batch_locked.set()
            return batch_id

        def observed_events(cur, batch_id):
            # 在真实修复结束后暂停；修复事务必须已在进入后续阶段前提交。
            repair_finished.set()
            self.assertTrue(batch_locked.wait(5), "同步没有取得真实 Batch 行锁")
            self.assertTrue(sync_requests_run.wait(5), "同步没有进入真实 Run UPSERT")
            return real_project_events(cur, batch_id)

        def run_participant(role, action):
            participant.role = role
            try:
                if role == "sync":
                    self.assertTrue(repair_finished.wait(5), "投影没有完成真实 Run 修复")
                action()
            except Error as exc:
                database_failures.append((role, type(exc).__name__, exc.sqlstate, exc.diag.message_primary))

        with patch.object(common, "_connect", bounded_connect), \
                patch.object(Cursor, "execute", observed_execute), \
                patch.object(projection_registration_job, "_upsert_batch", observed_batch), \
                patch.object(projection, "_project_registration_fact_events", observed_events), \
                patch.object(projection, "_PROJECTION_WRITE_RETRY_LIMIT", 1), \
                ThreadPoolExecutor(max_workers=2, thread_name_prefix="projection-lock") as pool:
            projected = pool.submit(run_participant, "projection", lambda: projection._project_claimed_batch({
                "batch_id": fixture["batch_id"], "batch_source_system": "registration_batches",
            }))
            synced = pool.submit(run_participant, "sync", lambda: projection.sync_registration_job(fixture["job_id"]))
            projected.result(timeout=12)
            synced.result(timeout=12)

        self.assertEqual(["同步持有 Batch", "同步写入同一 Run"], observed_paths)
        self.assertEqual([], database_failures, "投影不得持有 Run 锁等待 Batch，也不能依赖死锁检测或重试恢复")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT status FROM {common._table('operation_runs')} WHERE id=%s", (fixture["run_id"],))
            self.assertEqual("failed", cur.fetchone()["status"])
            cur.execute(f"SELECT status FROM {common._table('operation_tasks')} WHERE id=%s", (fixture["task_id"],))
            self.assertEqual("failed", cur.fetchone()["status"])

    def test_runtime_finish_holding_run_can_refresh_batch_during_projection(self):
        fixture = self._terminal_registration()
        with common._connect() as conn:
            # 兼容来源的 Run 也可由真实运行时收口；只关闭本测试的文件日志写入。
            conn.execute(f"UPDATE {common._table('operation_runs')} SET batch_id=%s,log_file='' WHERE id=%s",
                         (fixture["batch_id"], fixture["run_id"]))
        runtime_locked_run, projection_requests_run = Event(), Event()
        participant = local()
        database_failures = []
        observed_paths = []
        real_connect = common._connect
        real_execute = Cursor.execute
        real_refresh = projection_batches._refresh_batch

        @contextmanager
        def bounded_connect():
            with real_connect() as conn:
                conn.execute("SET LOCAL statement_timeout='5000ms'")
                yield conn

        def observed_execute(cursor, query, params=None, **kwargs):
            sql = str(query)
            role = getattr(participant, "role", "")
            if role == "projection" and "WITH latest_fact AS" in sql:
                observed_paths.append("投影请求 Run")
                projection_requests_run.set()
            result = real_execute(cursor, query, params, **kwargs)
            if role == "runtime" and "FOR UPDATE OF r" in sql:
                observed_paths.append("运行时持有 Run")
                runtime_locked_run.set()
                self.assertTrue(projection_requests_run.wait(5), "投影没有进入真实 Run 修复")
            return result

        def observed_refresh(cur, batch_id):
            result = real_refresh(cur, batch_id)
            if getattr(participant, "role", "") == "runtime":
                observed_paths.append("运行时完成 Batch 汇总")
            return result

        def run_participant(role, action):
            participant.role = role
            try:
                if role == "projection":
                    self.assertTrue(runtime_locked_run.wait(5), "运行时没有取得真实 Run 行锁")
                return action()
            except Error as exc:
                database_failures.append((role, type(exc).__name__, exc.sqlstate, exc.diag.message_primary))

        with patch.object(common, "_connect", bounded_connect), \
                patch.object(Cursor, "execute", observed_execute), \
                patch.object(projection_batches, "_refresh_batch", observed_refresh), \
                ThreadPoolExecutor(max_workers=2, thread_name_prefix="projection-runtime-lock") as pool:
            finished = pool.submit(run_participant, "runtime", lambda: runtime.finish_run(
                fixture["run_id"], status="failed", error="合成运行时失败事实",
            ))
            projected = pool.submit(run_participant, "projection", lambda: projection._project_claimed_batch({
                "batch_id": fixture["batch_id"], "batch_source_system": "registration_batches",
            }))
            result = finished.result(timeout=12)
            projected.result(timeout=12)

        self.assertEqual(["运行时持有 Run", "投影请求 Run", "运行时完成 Batch 汇总"], observed_paths)
        self.assertEqual([], database_failures, "投影不得先持有 Batch 再等待运行时 Run 锁")
        self.assertEqual("failed", result["status"])

    def test_registration_sync_and_projection_release_run_before_task_repair(self):
        fixture = self._terminal_registration()
        with common._connect() as conn:
            conn.execute(f"UPDATE {common._table('operation_tasks')} SET status='running' WHERE id=%s",
                         (fixture["task_id"],))
        repair_requests_task, sync_requests_run = Event(), Event()
        participant = local()
        database_failures = []
        observed_paths = []
        real_connect = common._connect
        real_execute = Cursor.execute

        @contextmanager
        def bounded_connect():
            with real_connect() as conn:
                conn.execute("SET LOCAL statement_timeout='5000ms'")
                yield conn

        def observed_execute(cursor, query, params=None, **kwargs):
            sql = str(query)
            role = getattr(participant, "role", "")
            if (role == "projection" and common._table("operation_tasks") in sql
                    and "SET status=latest.status" in sql):
                # 此时实际 Run 修复已完成；不能仍持有 Run 锁进入 Task 收口。
                observed_paths.append("投影进入 Task 收口")
                repair_requests_task.set()
                self.assertTrue(sync_requests_run.wait(5), "同步没有取得 Task 锁后进入真实 Run UPSERT")
            if (role == "sync" and sql.lstrip().startswith("INSERT INTO")
                    and common._table("operation_runs") in sql):
                observed_paths.append("同步持有 Task 并请求 Run")
                sync_requests_run.set()
            return real_execute(cursor, query, params, **kwargs)

        def run_participant(role, action):
            participant.role = role
            try:
                if role == "sync":
                    self.assertTrue(repair_requests_task.wait(5), "投影没有进入真实 Task 收口")
                action()
            except Error as exc:
                database_failures.append((role, type(exc).__name__, exc.sqlstate, exc.diag.message_primary))

        with patch.object(common, "_connect", bounded_connect), \
                patch.object(Cursor, "execute", observed_execute), \
                patch.object(projection, "_PROJECTION_WRITE_RETRY_LIMIT", 1), \
                ThreadPoolExecutor(max_workers=2, thread_name_prefix="projection-task-lock") as pool:
            projected = pool.submit(run_participant, "projection", lambda: projection._project_claimed_batch({
                "batch_id": fixture["batch_id"], "batch_source_system": "registration_batches",
            }))
            synced = pool.submit(run_participant, "sync", lambda: projection.sync_registration_job(fixture["job_id"]))
            projected.result(timeout=12)
            synced.result(timeout=12)

        self.assertEqual(["投影进入 Task 收口", "同步持有 Task 并请求 Run"], observed_paths)
        self.assertEqual([], database_failures, "投影不得持有 Run 锁等待 Task，也不能依赖死锁检测或重试恢复")
        with common._connect() as conn, conn.cursor() as cur:
            cur.execute(f"SELECT status FROM {common._table('operation_runs')} WHERE id=%s", (fixture["run_id"],))
            self.assertEqual("failed", cur.fetchone()["status"])
            cur.execute(f"SELECT status FROM {common._table('operation_tasks')} WHERE id=%s", (fixture["task_id"],))
            self.assertEqual("failed", cur.fetchone()["status"])
