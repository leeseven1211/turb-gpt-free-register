"""真实 PostgreSQL 验证批次投影与同步写入之间的事务锁边界。"""
from tests.storage_support import internal_projection_commands as projection_commands
from concurrent.futures import ThreadPoolExecutor
import os
from unittest.mock import patch

from core.storage import registration
from core.storage.operations import projection, runtime, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import record_fixtures
from tests.storage_support import operations_account_facts as account_fixture
from tests.storage_support import operations_projection_locks as fixture_support


class ProjectionTransactionLockTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        account_fixture.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()

    def _terminal_registration(self):
        job_id = record_fixtures.create_registration_job({
            "job_uuid": "projection-lock-job", "email": "projection-lock@example.test",
            "status": "failed", "job_type": "registration_resume", "batch_id": "projection-lock-batch",
            "created_at": "2026-10-08T12:00:00Z", "updated_at": "2026-10-08T12:02:00Z",
            "completed_at": "2026-10-08T12:02:00Z", "error_message": "合成并发测试失败事实",
        })
        projection.sync_registration_job(job_id)
        job = record_fixtures.snapshot_registration_job(job_id)
        source_run = registration.start_run(
            job["attempt_id"], job_id=job_id, action_type="registration_resume",
            execution_id="projection-lock-source", initial_status="running",
        )
        registration.finish_run(source_run["id"], status="failed", result_summary={})
        return fixture_support.prepare_terminal_projection_run(job_id)

    def test_registration_sync_and_projection_release_run_before_batch_refresh(self):
        fixture = self._terminal_registration()
        race = fixture_support.ProjectionLockRace(fixture, "batch")
        with race.observing(), ThreadPoolExecutor(max_workers=2, thread_name_prefix="projection-lock") as pool:
            projected = pool.submit(race.run_participant, "projection", lambda: projection_commands.project_claimed_batch({
                "batch_id": fixture["batch_id"], "batch_source_system": "registration_batches",
            }))
            synced = pool.submit(race.run_participant, "sync", lambda: projection.sync_registration_job(fixture["job_id"]))
            projected.result(timeout=12)
            synced.result(timeout=12)

        self.assertEqual(["同步持有 Batch", "同步写入同一 Run"], race.observed_paths)
        self.assertEqual([], race.database_failures, "投影不得持有 Run 锁等待 Batch，也不能依赖死锁检测或重试恢复")
        self.assertEqual(("failed", "failed"), fixture_support.projection_statuses(fixture))

    def test_runtime_finish_holding_run_can_refresh_batch_during_projection(self):
        fixture = self._terminal_registration()
        fixture_support.allow_runtime_closeout(fixture)
        race = fixture_support.ProjectionLockRace(fixture, "runtime")
        with race.observing(), ThreadPoolExecutor(max_workers=2, thread_name_prefix="projection-runtime-lock") as pool:
            finished = pool.submit(race.run_participant, "runtime", lambda: runtime.finish_run(
                fixture["run_id"], status="failed", error="合成运行时失败事实",
            ))
            projected = pool.submit(race.run_participant, "projection", lambda: projection_commands.project_claimed_batch({
                "batch_id": fixture["batch_id"], "batch_source_system": "registration_batches",
            }))
            result = finished.result(timeout=12)
            projected.result(timeout=12)

        self.assertEqual(["运行时持有 Run", "投影请求 Run", "运行时完成 Batch 汇总"], race.observed_paths)
        self.assertEqual([], race.database_failures, "投影不得先持有 Batch 再等待运行时 Run 锁")
        self.assertEqual("failed", result["status"])

    def test_registration_sync_and_projection_release_run_before_task_repair(self):
        fixture = self._terminal_registration()
        fixture_support.set_projection_task_running(fixture)
        race = fixture_support.ProjectionLockRace(fixture, "task")
        with race.observing(), ThreadPoolExecutor(max_workers=2, thread_name_prefix="projection-task-lock") as pool:
            projected = pool.submit(race.run_participant, "projection", lambda: projection_commands.project_claimed_batch({
                "batch_id": fixture["batch_id"], "batch_source_system": "registration_batches",
            }))
            synced = pool.submit(race.run_participant, "sync", lambda: projection.sync_registration_job(fixture["job_id"]))
            projected.result(timeout=12)
            synced.result(timeout=12)

        self.assertEqual(["投影进入 Task 收口", "同步持有 Task 并请求 Run"], race.observed_paths)
        self.assertEqual([], race.database_failures, "投影不得持有 Run 锁等待 Task，也不能依赖死锁检测或重试恢复")
        self.assertEqual(("failed", "failed"), fixture_support.projection_statuses(fixture))
