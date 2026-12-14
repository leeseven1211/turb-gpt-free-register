"""验证批次分段投影失败后的持久恢复及 dirty 重放。"""
from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from threading import Event
import uuid
from unittest.mock import patch


from core.operations.diagnostics.adapters.registration import (
    registration_diagnostic_source,
    registration_observation,
)
from core.storage import registration
from core.storage.operations import common, projection, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_account_facts as account_fixture
from tests.storage_support import operations_projection_records as projection_records
from tests.storage_support import operations_projection_writer as projection_fixture


class ProjectionTransactionRecoveryTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.enterContext(patch("core.runtime.execution_access.execution_owner_valid", return_value=True))
        self.assertEqual(self.schema, common._schema_name())
        account_fixture.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()

    def fixture(self):
        token = uuid.uuid4().hex
        batch = projection_records.create_projection_batch({
            "batch_uuid": token, "source_system": "registration_batches", "source_id": token,
            "batch_type": "registration", "title": "合成恢复批次", "status": "running",
            "requested_count": 1,
        })
        job = projection_records.create_source_job({
            "job_uuid": token, "email": f"{token}@example.test", "status": "failed",
            "batch_id": token, "created_at": "2026-12-01T12:00:00Z",
            "updated_at": "2026-12-01T12:01:00Z", "data": {},
        })
        attempt = projection_records.create_source_attempt({
            "attempt_uuid": token, "root_job_id": job, "source_root_job_id": job,
            "checkpoint": "failed",
        })
        projection_records.bind_job_attempt(job, attempt)
        task = projection_records.create_projection_task({
            "task_uuid": token, "source_system": "projection_recovery", "source_id": token,
            "batch_id": batch, "attempt_id": attempt, "task_type": "registration",
            "target_type": "synthetic", "requested_action": "registration", "status": "running",
        })
        result = {"batch": batch, "job": job, "attempt": attempt, "task": task}
        result.update(self.add_run(result, job=job, run_no=1))
        return result

    def add_run(self, fixture, *, job, run_no, cause="protocol_post_otp_transport_failed"):
        token = uuid.uuid4().hex
        facts = {"cause_code": cause,
                 "registration_diagnostics": {"operation": "otp_validate", "http_status": 403}}
        observation = registration_observation(facts, status="failed", driver="protocol_oss_2")
        summary = {**facts, "registration_diagnostic_source":
                   registration_diagnostic_source(observation, "protocol_oss_2")}
        source_run = projection_records.create_source_run({
            "run_uuid": token, "attempt_id": fixture["attempt"], "job_id": job,
            "run_no": run_no, "status": "failed", "execution_id": f"synthetic-{token}",
            "completed_at": "2026-12-01T12:01:00Z", "result_summary": summary,
        })
        run = projection_records.create_projection_run({
            "run_uuid": token, "task_id": fixture["task"], "run_no": run_no,
            "source_system": "registration_jobs", "source_id": str(job),
            "batch_id": fixture["batch"], "status": "running",
        })
        projection_records.select_current_run(fixture["task"], run, running=True)
        event_uuid = uuid.uuid4().hex
        projection_records.create_source_event({
            "event_uuid": event_uuid, "attempt_id": fixture["attempt"], "run_id": source_run,
            "job_id": job, "checkpoint": "failed", "event_type": "registration.failed",
            "message": "合成恢复事件", "detail": {"ordinal": run_no},
        })
        return {"run": run, "source_run": source_run, "event_uuid": event_uuid}

    def events(self, fixture):
        return projection_records.source_events_for_task(fixture["task"])

    def make_retry_due(self, queue_id):
        projection_records.make_projection_retry_due(queue_id)

    def assert_repair_committed(self, fixture):
        run = projection_records.projection_run(fixture["run"])
        self.assertEqual("failed", run["status"])
        self.assertEqual(1, run["diagnostic_revision"])
        self.assertEqual("protocol_post_otp_transport_failed", run["diagnostic"]["primary"]["reason_code"])
        self.assertEqual(str(fixture["run"]), run["diagnostic"]["scope"]["run_id"])
        self.assertEqual("failed", projection_records.projection_task(fixture["task"])["status"])
        return {key: run[key] for key in ("diagnostic", "diagnostic_revision", "diagnostic_updated_at")}

    def assert_stage_failure_recovers(self, stage):
        fixture = self.fixture()
        source_before = projection_records.source_run(fixture["source_run"])
        projection.enqueue_batch_projection(fixture["batch"], reason="合成阶段故障")
        function_name = "_project_registration_fact_events" if stage == "events" else "_refresh_batches"
        original = getattr(projection, function_name)

        def fail_after_sql(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError(f"合成{stage}阶段故障")

        with self.assertLogs(projection.logger, level="ERROR"), \
                patch.object(projection, function_name, side_effect=fail_after_sql):
            failed = projection.run_projection_once(worker_id="recovery-failure")
        self.assertEqual("failed", failed["status"])
        self.assertEqual(1, failed["attempts"])
        self.assertIn(f"合成{stage}阶段故障", failed["last_error"])
        diagnostic_before = self.assert_repair_committed(fixture)
        batch = projection_records.projection_batch(fixture["batch"])
        self.assertEqual("failed", batch["projection_status"])
        self.assertIsNotNone(batch["projection_next_retry_at"])
        self.assertEqual(0, batch["failed_count"])
        previous_events = self.events(fixture)
        self.assertEqual(0 if stage == "events" else 1, len(previous_events))
        self.assertEqual(source_before, projection_records.source_run(fixture["source_run"]))

        self.make_retry_due(failed["id"])
        replayed = projection.run_projection_once(worker_id="recovery-replay")
        self.assertEqual(("succeeded", 2), (replayed["status"], replayed["attempts"]))
        self.assertIsNone(replayed["last_error"])
        self.assertEqual(diagnostic_before, self.assert_repair_committed(fixture))
        events = self.events(fixture)
        self.assertEqual(1, len(events))
        self.assertEqual((fixture["event_uuid"], fixture["run"]),
                         (events[0]["source_id"], events[0]["run_id"]))
        if previous_events:
            self.assertEqual(previous_events, events)
        batch = projection_records.projection_batch(fixture["batch"])
        self.assertEqual(("failed", "succeeded", 1),
                         (batch["status"], batch["projection_status"], batch["failed_count"]))
        self.assertEqual(source_before, projection_records.source_run(fixture["source_run"]))

        projection.enqueue_batch_projection(fixture["batch"], reason="合成幂等重放")
        self.assertEqual("succeeded", projection.run_projection_once(worker_id="recovery-idempotent")["status"])
        self.assertEqual(events, self.events(fixture))
        self.assertEqual(diagnostic_before, self.assert_repair_committed(fixture))

    def test_event_failure_preserves_committed_repair_and_replays_without_duplicates(self):
        self.assert_stage_failure_recovers("events")

    def test_refresh_failure_preserves_committed_repair_and_events(self):
        self.assert_stage_failure_recovers("refresh")

    def test_late_run_and_enqueue_between_repair_and_refresh_force_dirty_replay(self):
        fixture = self.fixture()
        projection.enqueue_batch_projection(fixture["batch"], reason="合成迟到事实")
        original_events = projection._project_registration_fact_events
        late = {}

        def write_late_run():
            job = projection_records.create_source_job({
                "job_uuid": uuid.uuid4().hex, "email": "synthetic-late@example.test", "status": "failed",
                "batch_id": projection_records.source_job(fixture["job"])["batch_id"],
                "attempt_id": fixture["attempt"], "created_at": "2026-12-01T12:02:00Z",
                "updated_at": "2026-12-01T12:03:00Z", "data": {},
            })
            result = self.add_run(fixture, job=job, run_no=2, cause="account_create_invalid_state")
            queued = projection.enqueue_batch_projection(fixture["batch"], reason="合成新 Run 已提交")
            self.assertEqual(("running", True), (queued["status"], queued["dirty"]))
            return result

        def after_repair(cur, batch_id):
            # 用独立连接确认先前阶段已经提交，再让另一个线程提交新事实及 dirty。
            late["old_diagnostic"] = self.assert_repair_committed(fixture)
            with ThreadPoolExecutor(max_workers=1) as executor:
                late.update(executor.submit(write_late_run).result(timeout=5))
            return original_events(cur, batch_id)

        with patch.object(projection, "_project_registration_fact_events", side_effect=after_repair):
            first = projection.run_projection_once(worker_id="late-run-first")
        self.assertEqual(("queued", False), (first["status"], first["dirty"]))
        task = projection_records.projection_task(fixture["task"])
        self.assertEqual(("running", late["run"]), (task["status"], task["last_run_id"]))
        self.assertEqual("running", projection_records.projection_run(late["run"])["status"])
        events_before = self.events(fixture)
        self.assertEqual(2, len(events_before))
        self.assertEqual({fixture["event_uuid"]: fixture["run"], late["event_uuid"]: late["run"]},
                         {event["source_id"]: event["run_id"] for event in events_before})

        replayed = projection.run_projection_once(worker_id="late-run-replay")
        self.assertEqual(("succeeded", 2), (replayed["status"], replayed["attempts"]))
        task = projection_records.projection_task(fixture["task"])
        self.assertEqual(("failed", late["run"]), (task["status"], task["last_run_id"]))
        current = projection_records.projection_run(late["run"])
        self.assertEqual(("failed", 1), (current["status"], current["diagnostic_revision"]))
        self.assertEqual("account_create_invalid_state", current["diagnostic"]["primary"]["reason_code"])
        self.assertEqual(str(late["run"]), current["diagnostic"]["scope"]["run_id"])
        self.assertEqual(late["old_diagnostic"], self.assert_repair_committed(fixture))
        self.assertEqual(events_before, self.events(fixture))

    def test_task_repair_waiting_for_writer_does_not_close_newer_running_run(self):
        fixture = self.fixture()
        projection.enqueue_batch_projection(fixture["batch"], reason="合成并发前置修复")
        self.assertEqual("succeeded", projection.run_projection_once(worker_id="concurrent-prepare")["status"])
        old_diagnostic = self.assert_repair_committed(fixture)
        projection_fixture.mark_projection_task_running(fixture["task"])
        worker_started = Event()
        worker_state = {}

        def repair_task():
            return projection_fixture.repair_task_projection(fixture["batch"], worker_started, worker_state)

        with projection_fixture.projection_writer_scope() as writer:
            new_run = writer.create_late_running_run(fixture)
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(repair_task)
                try:
                    self.assertTrue(worker_started.wait(timeout=2), "修复线程应在限定时间内启动")
                    blocked = writer.observe_blocked_repair(worker_state["pid"])
                    self.assertTrue(blocked, "修复查询应已取得旧 Run 快照并等待任务行锁")
                finally:
                    # 提交较新的 Run 后，等待方必须重新校验 last_run_id 再收口。
                    writer.publish_new_run()
                self.assertEqual(0, future.result(timeout=6))
        task = projection_records.projection_task(fixture["task"])
        self.assertEqual(("running", new_run), (task["status"], task["last_run_id"]))
        self.assertEqual("running", projection_records.projection_run(new_run)["status"])
        old = projection_records.projection_run(fixture["run"])
        self.assertEqual(old_diagnostic, {key: old[key] for key in old_diagnostic})
