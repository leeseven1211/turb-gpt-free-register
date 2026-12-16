"""进度、终态及投影待办必须在同一短事务内落库。"""
import multiprocessing
from unittest.mock import patch

from core import db
from tests.storage_support import job_source_writes as fixture
from tests.support_pg import PostgresTestCase


def _append_after_first_stage(schema, job_id, ready, start):
    fixture.check_worker_schema(schema)
    with patch.object(db, "_sync_operation_job"), patch("core.operations.run_log.append"):
        ready.set()
        if not start.wait(15):
            raise AssertionError("另一进程未就绪")
        db.update_job_progress(job_id, "email", "running")


class JobSourceWriteTests(PostgresTestCase):
    def test_two_processes_merge_under_job_lock(self):
        job_id = db.create_job("outlook")["id"]
        spawn = multiprocessing.get_context("spawn")
        ready, start = spawn.Event(), spawn.Event()
        child = spawn.Process(target=_append_after_first_stage, args=(self.schema, job_id, ready, start))
        child.start()
        try:
            self.assertTrue(ready.wait(20))
            with fixture.uncommitted_stage(job_id):
                start.set()
        finally:
            start.set()
            child.join(15)
            if child.is_alive():
                child.terminate()
                child.join(5)
        self.assertEqual(0, child.exitcode)
        self.assertEqual({"network", "email"}, set(db.get_job(job_id)["progress_steps"]))

    def test_pending_failure_rolls_back_progress_and_status_without_sync(self):
        job_id = db.create_job("outlook")["id"]
        before = db.get_job(job_id)
        with patch.object(db, "_sync_operation_job") as sync, fixture.fail_pending_insert():
            for write in (
                lambda: db.update_job_progress(job_id, "network", "running"),
                lambda: db.update_job(job_id, status="running"),
                lambda: db.claim_job_for_execution(job_id),
                lambda: db.transition_job_status(job_id, ("pending",), "cancelled"),
                lambda: db.begin_job_route_attempt(job_id, retry_kind="rotation"),
                lambda: db.finish_job_progress(job_id, success=False),
            ):
                with self.assertRaisesRegex(RuntimeError, "注入投影待办写入中断"):
                    write()
                self.assertEqual(before, db.get_job(job_id))
            sync.assert_not_called()

    def test_pending_preserves_each_transition_and_omits_credentials(self):
        with patch.object(db, "_sync_operation_job"):
            job_id = db.create_job("outlook")["id"]
            db.update_job_progress(job_id, "network", "success", "token=synthetic-secret", step_instance_id="one")
            db.update_job_progress(job_id, "network", "running", "迟到通知", step_instance_id="one")
            db.update_job(job_id, proxy_endpoint="synthetic-secret")
            db.record_job_otp_evidence(job_id, detail="synthetic-secret")
            row = db.get_job(job_id)
            db.begin_job_route_attempt(job_id, retry_kind="rotation")
            db.finish_job_progress(job_id, success=True)
        pending = fixture.pending_payloads(job_id)
        self.assertEqual(7, len(pending))
        self.assertNotIn("synthetic-secret", str(pending))
        self.assertEqual({}, pending[0])
        self.assertEqual(["network", "network"], [item["stage"] for item in pending[1:3]])
        self.assertEqual(
            [step["transition_id"] for step in row["progress_steps"]["network"]["transitions"]],
            [item["transition"]["transition_id"] for item in pending[1:3]],
        )
        self.assertEqual([{"metadata": True}] * 2, pending[3:5])
        self.assertIn("complete", {item["stage"] for item in pending[-1]["transitions"]})

    def test_guard_rejection_does_not_enqueue(self):
        with patch.object(db, "_sync_operation_job"):
            job_id = db.create_job("outlook")["id"]
            self.assertFalse(db.transition_job_status(job_id, ("running",), "success"))
            self.assertTrue(db.claim_job_for_execution(job_id))
            self.assertFalse(db.claim_job_for_execution(job_id))
            self.assertTrue(db.transition_job_status(job_id, ("running",), "success"))
        self.assertEqual([{}, {}, {}], fixture.pending_payloads(job_id))

    def test_startup_preserves_run_after_source_cas_miss(self):
        from core.storage import registration

        job = db.create_job("outlook")
        with fixture.publish_progress_during_startup(job["id"]):
            self.assertEqual(0, db.recover_interrupted_registration_jobs())
        current = db.get_job(job["id"])
        self.assertEqual("email", current["progress_stage"])
        self.assertEqual("pending", current["status"])
        self.assertEqual("queued", registration.list_runs(job["attempt_id"])[0]["status"])

    def test_cancel_ack_failure_retains_source_result_and_pending(self):
        from core import operation_task_store

        job = db.create_job("outlook")
        before = fixture.pending_payloads(job["id"])
        with fixture.fail_pending_ack():
            self.assertEqual(1, operation_task_store.cancel_pending_jobs_many([job["id"]]))
        self.assertEqual("cancelled", db.get_job(job["id"])["status"])
        self.assertEqual([*before, {}], fixture.pending_payloads(job["id"]))

    def test_crash_during_initial_registration_run_rolls_back_job_and_attempt(self):
        from core.storage import registration

        registration.init()
        with fixture.fail_registration_run_insert(), self.assertRaisesRegex(RuntimeError, "注入注册 Run 写入中断"):
            db.create_job("outlook")
        self.assertEqual((0, 0, 0, 0), fixture.source_counts())

    def test_crash_during_retry_rolls_back_job_and_preserves_source(self):
        from core.storage import registration

        root = db.create_job("outlook")
        run = registration.list_runs(root["attempt_id"])[0]
        registration.finish_run(run["id"], status="failed")
        db.update_job(root["id"], status="failed")
        counts = fixture.source_counts()
        with fixture.fail_registration_run_insert(), self.assertRaisesRegex(RuntimeError, "注入注册 Run 写入中断"):
            db.create_retry_job(root["id"], job_type="registration", email_source="outlook")
        self.assertEqual(counts, fixture.source_counts())

    def test_run_finish_projection_is_atomic_and_never_contains_summary(self):
        from core.storage import registration

        root = db.create_job("outlook")
        run = registration.list_runs(root["attempt_id"])[0]
        before = fixture.pending_payloads(root["id"])
        with fixture.fail_pending_insert(), self.assertRaisesRegex(RuntimeError, "注入投影待办写入中断"):
            registration.finish_run(run["id"], status="failed")
        self.assertEqual(run["status"], registration.get_run(run["id"])["status"])
        registration.finish_run(run["id"], status="failed", result_summary={"reason": "synthetic-private"})
        self.assertEqual([*before, {}], fixture.pending_payloads(root["id"]))

    def test_finish_from_previous_execution_cannot_enqueue_for_replacement_job(self):
        from core.storage import registration
        from tests.storage_support import record_fixtures

        root = db.create_job("outlook")
        run = registration.start_run(root["attempt_id"], job_id=root["id"], execution_id="old-generation")
        record_fixtures.update_registration_job(root["id"], {"execution_id": "new-generation"})
        before = fixture.pending_payloads(root["id"])
        registration.finish_run(run["id"], status="failed")
        self.assertEqual(before, fixture.pending_payloads(root["id"]))

    def test_core_account_notifies_only_on_new_job_binding(self):
        from core.storage import registration

        job = db.create_job("outlook")
        before = fixture.pending_payloads(job["id"])
        for index in range(2):
            result = registration.persist_core_account(
                job["attempt_id"], job_id=job["id"], access_token=f"synthetic-session-{index}",
                account={"email": "projection-source@example.invalid"},
            )
            self.assertEqual(result["account_id"], db.get_job(job["id"])["account_id"])
            self.assertEqual([*before, {}], fixture.pending_payloads(job["id"]))
