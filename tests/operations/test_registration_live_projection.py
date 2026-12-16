"""真实注册进度入口的并发、乱序与持久补偿。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch

from core import db
from core.storage import db_legacy, registration
from core.storage.operations import projection, store
from tests.storage_support import operations_account_facts, record_fixtures
from tests.storage_support import registration_live_projection as facts
from tests.storage_support.registration_progress_facts import progress_events
from tests.support_pg import PostgresTestCase


class LiveProjectionTests(PostgresTestCase):
    def setUp(self):
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        store.reset_ready()
        store.init()
        self.job = record_fixtures.create_registration_job({
            "job_uuid": "live-projection", "email": "live@example.test", "status": "running",
            "job_type": "registration", "batch_id": "live", "progress_stage": "network",
            "started_at": "2026-12-01T12:00:00Z", "created_at": "2026-12-01T12:00:00Z",
        })
        projection.sync_registration_job(self.job)
        self.task = facts.current(self.job)

    def test_live_progress_does_not_wait_for_shared_rows(self):
        def report(stage):
            db.update_job_progress(self.job, stage)
            db.update_job(self.job, email="live@example.test")
            db.update_job(self.job, proxy_status="ready")
            return facts.current(self.job)
        with ThreadPoolExecutor(1) as pool:
            for index, (kind, stage) in enumerate((("queue", "email"), ("batch", "page")), 1):
                with self.subTest(kind=kind), facts.block_shared_row(kind, self.task["batch_id"]):
                    row = pool.submit(report, stage).result(timeout=4)
                    self.assertEqual((stage, stage), (row["current_stage"], row["progress_stage"]))
                    self.assertEqual("running", row["progress_steps"][stage]["state"])
                    self.assertEqual(index, len(progress_events(self.task["id"])))

    def test_callback_delayed_before_queue_lock_cannot_reopen_run(self):
        entered, resume = Event(), Event()
        def pause():
            if not entered.is_set():
                entered.set()
                self.assertTrue(resume.wait(15))

        with ThreadPoolExecutor(1) as pool, facts.before_queue_lock(pause):
            future = pool.submit(projection.sync_registration_job, self.job)
            try:
                self.assertTrue(entered.wait(10))
                record_fixtures.update_registration_job(self.job, {
                    "progress_stage": "email", "status": "success", "completed_at": "2026-12-01T12:01:00Z",
                })
                projection.sync_registration_job(self.job)
            finally:
                resume.set()
            future.result(timeout=10)
        row = facts.current(self.job)
        self.assertEqual(("success", "success", "email"), (row["status"], row["run_status"], row["current_stage"]))

    def test_worker_recovers_more_routes_than_fit_in_snapshot(self):
        with patch.object(db_legacy, "_sync_operation_job"):
            for i in range(12):
                db.update_job_progress(self.job, "email", detail=f"合成阶段{i}")
                db.begin_job_route_attempt(self.job, retry_kind="test")
            db.update_job_progress(self.job, "page")
        self.assertFalse(progress_events(self.task["id"]))
        self.assertGreater(facts.make_available(), 12)
        self.assertGreater(facts.replay_once(), 0)
        self.assertEqual(0, facts.pending_count())
        events = progress_events(self.task["id"])
        self.assertEqual(list(range(1, 14)), [row["detail"]["route_attempt_no"] for row in events])
        row = facts.current(self.job)
        self.assertEqual(("13", "page"), (row["route"], row["progress_stage"]))
        self.assertEqual(0, facts.replay_once())

    def test_checkpoint_after_progress_gets_its_own_durable_delivery(self):
        db.update_job_progress(self.job, "email", "success")
        job = record_fixtures.snapshot_registration_job(self.job)
        registration.advance_checkpoint(job["attempt_id"], "email_claimed", job_id=self.job, event_uuid="late-fact")
        rows = facts.pending_rows()
        self.assertEqual(["fact", "job"], [row["kind"] for row in rows])
        self.assertEqual(1, facts.replay_once())
        self.assertEqual(0, facts.pending_count())
        events = store.list_task_events(self.task["id"], after_id=0)["items"]
        self.assertEqual(1, sum(row["source_system"] == "registration_events" for row in events))

    def test_failed_projection_retries_and_newer_source_stays_durable(self):
        with patch.object(db_legacy, "_sync_operation_job"):
            db.update_job_progress(self.job, "email")
        facts.make_available()
        with patch.object(projection, "sync_registration_job", side_effect=RuntimeError("合成投影故障")):
            self.assertEqual(0, facts.replay_once())
        before, = facts.pending_rows()
        self.assertIsNone(before["leased_until"])
        self.assertEqual(1, before["attempts"])
        with patch.object(db_legacy, "_sync_operation_job"):
            db.update_job_progress(self.job, "page")
        self.assertEqual(2, facts.make_available())
        self.assertEqual(2, facts.replay_once())
        self.assertEqual(["email", "page"], [row["stage"] for row in progress_events(self.task["id"])])
        self.assertEqual(0, facts.pending_count())

    def test_commit_before_pending_settle_replays_without_duplicate_events(self):
        job = record_fixtures.snapshot_registration_job(self.job)
        registration.advance_checkpoint(job["attempt_id"], "email_claimed", job_id=self.job, event_uuid="crash-fact")
        with facts.fail_replay_settle():
            with self.assertRaisesRegex(RuntimeError, "合成确认前退出"):
                facts.replay_once()
        events = store.list_task_events(self.task["id"], after_id=0)["items"]
        self.assertEqual(1, len(events))
        self.assertEqual(1, facts.pending_count())
        facts.expire_pending_leases()
        self.assertEqual(1, facts.replay_once())
        self.assertEqual(events, store.list_task_events(self.task["id"], after_id=0)["items"])
        self.assertEqual(0, facts.pending_count())
