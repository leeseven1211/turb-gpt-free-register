"""按场景拆分的回归用例；由原测试类组合并收集。"""

from threading import Event
import threading
import json
from unittest.mock import patch
from core import db
from core.registration import service
from core.storage import registration
from core.storage.registration import bulk_submission
from tests.support_pg import PostgresTestCase
from tests.storage_support import team_registration_records
from tests.storage_support import registration_batch_stop_dbfacts1
from tests.storage_support import registration_batch_stop_registrationbatchstoptests_cases1_observer7


class RegistrationBatchStopTestsCases1:
    def test_older_batch_is_found_beyond_latest_thousand_jobs(self):
        running, pending = self._batch("old-selected", 2)
        db.update_job(running["id"], status="running")
        newer = self._batch("new-unselected", 1001)
        with (
            patch.object(service, "_ACTIVE_JOBS", set()),
            patch.object(service, "_STOP_EVENTS", {}),
            patch.object(service, "_append_job_log"),
        ):
            result = service.request_stop_batch("old-selected")
        self.assertTrue(result["ok"])
        self.assertEqual(1, result["stopped"])
        self.assertEqual(0, result["cancelled"])
        self.assertEqual("stopped", db.get_job(running["id"])["status"])
        self.assertEqual("pending", db.get_job(pending["id"])["status"])
        self.assertTrue(all(db.get_job(job["id"])["status"] == "pending" for job in (newer[0], newer[-1])))

    def test_active_worker_gets_signal_and_keeps_cooperative_stopping_state(self):
        [selected] = self._batch("active-selected")
        [unselected] = self._batch("active-unselected")
        db.update_job(selected["id"], status="running")
        db.update_job(unselected["id"], status="running")
        selected_signal, unselected_signal = Event(), Event()
        with (
            patch.object(service, "_ACTIVE_JOBS", {selected["id"], unselected["id"]}),
            patch.object(
                service, "_STOP_EVENTS", {selected["id"]: selected_signal, unselected["id"]: unselected_signal}
            ),
            patch.object(service, "_append_job_log"),
        ):
            result = service.request_stop_batch("active-selected")
        self.assertTrue(result["ok"])
        self.assertEqual(1, result["stopping"])
        self.assertEqual(0, result["stopped"])
        self.assertTrue(selected_signal.is_set())
        self.assertFalse(unselected_signal.is_set())
        selected_job = db.get_job(selected["id"])
        self.assertEqual("stopping", selected_job["status"])
        self.assertIsNone(selected_job.get("completed_at"))
        self.assertEqual("running", db.get_job(unselected["id"])["status"])

    def test_cancel_pending_only_cancels_selected_batch(self):
        selected = self._batch("cancel-selected", 2)
        unselected = self._batch("cancel-unselected", 2)
        result = service.request_stop_batch("cancel-selected", cancel_pending=True)
        self.assertTrue(result["ok"])
        self.assertEqual(2, result["cancelled"])
        self.assertEqual(0, result["stopping"])
        self.assertTrue(all(db.get_job(job["id"])["status"] == "cancelled" for job in selected))
        self.assertTrue(all(db.get_job(job["id"])["status"] == "pending" for job in unselected))

    def test_running_batch_uses_a_constant_number_of_queries(self):
        counts = []
        owner_thread = threading.get_ident()
        for index, count in enumerate((1, 5)):
            batch_id = f"query-budget-{index}"
            jobs = self._batch(batch_id, count)
            for job in jobs:
                db.update_job(job["id"], status="running")
            ids = {job["id"] for job in jobs}
            statements = []

            with (
                patch.object(service, "_ACTIVE_JOBS", ids),
                patch.object(service, "_STOP_EVENTS", {ident: Event() for ident in ids}),
                patch.object(db, "get_job", side_effect=AssertionError("unexpected per-job read")),
                patch.object(db, "transition_job_status", side_effect=AssertionError("unexpected per-job CAS")),
                registration_batch_stop_registrationbatchstoptests_cases1_observer7.observe_execute(
                    owner_thread, statements
                ),
            ):
                result = service.request_stop_batch(batch_id)
            self.assertEqual(count, result["stopping"])
            counts.append(len(statements))
        self.assertTrue(0 < counts[0] == counts[1], counts)

    def test_finished_job_is_not_overwritten_after_batch_snapshot(self):
        from core.storage.registration import batch_stop

        [job] = self._batch("finish-between-read-and-write")
        db.update_job(job["id"], status="running")
        original = batch_stop.request_stops

        def finish_first(*args, **kwargs):
            db.update_job(job["id"], status="success")
            return original(*args, **kwargs)

        with (
            patch.object(service, "_ACTIVE_JOBS", {job["id"]}),
            patch.object(service, "_STOP_EVENTS", {job["id"]: Event()}),
            patch.object(batch_stop, "request_stops", side_effect=finish_first),
        ):
            result = service.request_stop_batch("finish-between-read-and-write")
        self.assertEqual(1, result["completed"])
        self.assertEqual(0, result["stopping"])
        self.assertEqual(0, result["stopped"])
        self.assertEqual("success", db.get_job(job["id"])["status"])

    def test_orphan_stop_keeps_immediate_actions_and_error_projection(self):
        from core.storage.operations import store

        [job] = self._batch("orphan-projection")
        db.update_job(job["id"], status="running")
        with patch.object(service, "_ACTIVE_JOBS", set()), patch.object(service, "_STOP_EVENTS", {}):
            result = service.request_stop_batch("orphan-projection")
        self.assertEqual(1, result["stopped"])
        row = registration_batch_stop_dbfacts1.facts_orphan_stop_keeps_immediate_actions_and_error_projection_1(job)
        self.assertEqual(
            [{"action": "registration_retry", "label": "重新执行注册", "source_job_id": job["id"]}], row["next_actions"]
        )
        self.assertEqual(
            ("user", "user.interrupted", "user", "user.interrupted"),
            (row["error_category"], row["error_code"], row["run_category"], row["run_code"]),
        )
        self.assertEqual(1, row["diagnostic_revision"])
        self.assertEqual("user.interrupted", row["diagnostic"]["primary"]["reason_code"])
        self.assertEqual("control", row["diagnostic"]["primary"]["category"])

    def test_orphan_stop_closes_registration_run_before_same_identity_bulk_retry(self):
        """准入后尚未激活 Worker 的任务停止后，原邮箱和 Attempt 必须仍能批量重跑。"""
        for run_status in ("queued", "running"):
            with self.subTest(run_status=run_status):
                [job] = self._batch(f"orphan-retry-{run_status}")
                email = f"orphan-retry-{run_status}@example.test"
                pool_id = team_registration_records.create_outlook_mailbox(
                    {
                        "email": email,
                        "status": "used",
                        "note": "已分配给原注册任务",
                    }
                )
                db.update_job(job["id"], email=email)
                execution_id = f"orphan-execution-{run_status}"
                self.assertTrue(db.claim_job_for_execution(job["id"], execution_id=execution_id))
                if run_status == "running":
                    registration.start_run(
                        job["attempt_id"],
                        job_id=job["id"],
                        execution_id=execution_id,
                        initial_status="running",
                    )
                original_run = registration.list_runs(job["attempt_id"])[0]
                self.assertEqual(run_status, original_run["status"])

                with patch.object(service, "_ACTIVE_JOBS", set()), patch.object(service, "_STOP_EVENTS", {}):
                    stopped = service.request_stop_batch(job["batch_id"])
                self.assertEqual(1, stopped["stopped"])
                with (
                    patch.object(service, "start_dispatcher"),
                    patch.object(service, "notify_dispatch"),
                    patch.object(service, "registration_deployment_unavailable", return_value=None),
                ):
                    retry = service.retry_jobs([job["id"]], workers=2)[job["id"]]

                self.assertTrue(retry["ok"], retry)
                self.assertTrue(retry["created"], retry)
                self.assertEqual((job["attempt_id"], email), (retry["job"]["attempt_id"], retry["job"]["email"]))
                runs = registration.list_runs(job["attempt_id"])
                self.assertEqual(["queued", "stopped"], [run["status"] for run in runs])
                self.assertEqual(original_run["id"], runs[1]["id"])
                self.assertIsNotNone(runs[1]["completed_at"])
                self.assertEqual("used", team_registration_records.snapshot_outlook_mailbox(pool_id)["status"])

    def test_stop_only_closes_registration_runs_owned_by_changed_orphan_jobs(self):
        """活跃 Worker、其他任务、终态及 Attempt 归属不符的执行记录均保持原状。"""
        jobs = self._batch("stop-run-boundaries", 4)
        for job in jobs:
            db.update_job(job["id"], status="running")
        active, terminal, mismatched, orphan = jobs
        registration.finish_run(registration.list_runs(terminal["attempt_id"])[0]["id"], status="success")
        [other] = self._batch("other-run-owner")
        registration.finish_run(registration.list_runs(other["attempt_id"])[0]["id"], status="failed")
        registration_batch_stop_dbfacts1.facts_stop_only_closes_registration_runs_owned_by_changed_orphan_jobs_2(
            mismatched, other
        )
        before = {job["id"]: registration.list_runs(job["attempt_id"]) for job in (active, terminal, other)}
        signal = Event()
        with (
            patch.object(service, "_ACTIVE_JOBS", {active["id"]}),
            patch.object(service, "_STOP_EVENTS", {active["id"]: signal}),
        ):
            result = service.request_stop_batch("stop-run-boundaries")
        self.assertEqual((1, 3), (result["stopping"], result["stopped"]))
        self.assertTrue(signal.is_set())
        for job in (active, terminal, other):
            self.assertEqual(before[job["id"]], registration.list_runs(job["attempt_id"]))
        self.assertEqual("stopped", registration.list_runs(orphan["attempt_id"])[0]["status"])

    def test_split_worker_permit_keeps_running_run_until_worker_finishes(self):
        """跨进程活跃许可保留 running Run，queued 或已释放许可仍可收口。"""
        from core.storage.operations import permits

        permits.ensure_tables()
        cases = (
            ("running", "same", False, "running"),
            ("running", "different", False, "running"),
            ("queued", "same", False, "stopped"),
            ("running", "same", True, "stopped"),
        )
        for index, (run_status, generation, released, expected_status) in enumerate(cases):
            with self.subTest(run_status=run_status, generation=generation, released=released):
                [job] = self._batch(f"split-worker-permit-{index}")
                execution_id = f"split-execution-{index}"
                self.assertTrue(db.claim_job_for_execution(job["id"], execution_id=execution_id))
                if run_status == "running":
                    registration.start_run(
                        job["attempt_id"],
                        job_id=job["id"],
                        execution_id=execution_id,
                        initial_status="running",
                    )
                original_run = registration.list_runs(job["attempt_id"])[0]
                registration_batch_stop_dbfacts1.facts_split_worker_permit_keeps_running_run_until_worker_finishes_3(
                    execution_id, generation, index, job, released
                )
                with patch.object(service, "_ACTIVE_JOBS", set()), patch.object(service, "_STOP_EVENTS", {}):
                    result = service.request_stop_batch(job["batch_id"])
                self.assertEqual(1, result["stopped"])
                current_run = registration.list_runs(job["attempt_id"])[0]
                self.assertEqual(expected_status, current_run["status"])
                if expected_status == "running":
                    self.assertEqual(original_run, current_run)
                else:
                    self.assertIsNotNone(current_run["completed_at"])

    def test_orphan_registration_run_close_rolls_back_with_stop_projection(self):
        """停止投影失败时，Job 和 RegistrationRun 一起回滚，不能提前释放重跑名额。"""
        from core.storage.registration import batch_stop_projection

        [job] = self._batch("orphan-run-rollback")
        db.update_job(job["id"], status="running")
        original_run = registration.list_runs(job["attempt_id"])[0]
        with (
            patch.object(service, "_ACTIVE_JOBS", set()),
            patch.object(service, "_STOP_EVENTS", {}),
            patch.object(batch_stop_projection, "ensure_missing", side_effect=RuntimeError("停止投影故障")),
        ):
            with self.assertRaisesRegex(RuntimeError, "停止投影故障"):
                service.request_stop_batch(job["batch_id"])
        self.assertEqual("running", db.get_job(job["id"])["status"])
        self.assertEqual([original_run], registration.list_runs(job["attempt_id"]))
