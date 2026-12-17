"""异步进度去同步重放及终态后防覆盖回归测试。"""
from __future__ import annotations

from unittest.mock import patch

from core import db, operation_task_store
from core.storage import db_legacy, registration
from tests.operations.support_task_observation import TaskObservationFixture
from tests.storage_support import operations_account_facts
from tests.storage_support.job_source_writes import pending_payloads
from tests.storage_support.projection_replay_fencing import replay_once


class JobProgressTerminalGuardTests(TaskObservationFixture):
    def setUp(self):
        super().setUp()
        operations_account_facts.initialize_records()
        registration.reset_ready()
        registration.init()
        operation_task_store.clear_progress_snapshot_cache()

    def test_async_progress_write_defers_sync_and_replays_immediately(self):
        job = db.create_job("icloud_hide")
        job_id = int(job["id"])
        db.update_job(job_id, status="running")

        with patch.object(db_legacy, "_sync_operation_job") as sync_mock:
            db.update_job_progress(
                job_id, "plan_check", "success", "查套餐完成", sync_projection=False,
            )
            sync_mock.assert_not_called()

        stored = db.get_job(job_id)
        self.assertEqual("plan_check", stored["progress_stage"])
        pending = pending_payloads(job_id)
        self.assertTrue(pending)
        self.assertEqual("plan_check", pending[-1].get("stage"))

        replayed = replay_once()
        self.assertGreaterEqual(replayed, 1)
        self.assertEqual([], pending_payloads(job_id))

        operation_task_store.clear_progress_snapshot_cache()
        mapping = operation_task_store.get_registration_progress([job_id])[job_id]
        self.assertEqual("plan_check", mapping["progress"]["current"]["step_id"])
        task = operation_task_store.get_task(mapping["operation_task_id"], include_events=False)
        self.assertEqual("plan_check", task["current_stage"])

    def test_late_progress_after_finish_does_not_overwrite_complete_stage(self):
        job = db.create_job("icloud_hide")
        job_id = int(job["id"])
        db.update_job(job_id, status="running")
        db.update_job_progress(job_id, "twofa", "running", "正在设置 2FA")
        db.finish_job_progress(job_id, success=True, status="success")

        closed = db.get_job(job_id)
        self.assertEqual("success", closed["status"])
        self.assertEqual("complete", closed["progress_stage"])
        mapping = operation_task_store.get_registration_progress([job_id])[job_id]
        task_id = int(mapping["operation_task_id"])
        task_before = operation_task_store.get_task(task_id, include_events=False)
        self.assertEqual(("success", "complete"), (task_before["status"], task_before["current_stage"]))

        with patch.object(db_legacy, "_sync_operation_job") as sync_mock:
            db.update_job_progress(
                job_id, "plan_check", "success", "晚到查套餐", sync_projection=False,
            )
            db.update_job_progress(
                job_id, "twofa", "success", "晚到 2FA", sync_projection=True,
            )
            sync_mock.assert_not_called()

        after = db.get_job(job_id)
        self.assertEqual("success", after["status"])
        self.assertEqual("complete", after["progress_stage"])
        self.assertEqual(closed["progress_steps"], after["progress_steps"])
        self.assertEqual([], pending_payloads(job_id))
        task_after = operation_task_store.get_task(task_id, include_events=False)
        self.assertEqual(("success", "complete"), (task_after["status"], task_after["current_stage"]))

    def test_closed_guard_covers_finish_without_status_and_terminal_status_without_breaking_preclose_complete(self):
        job_a = db.create_job("icloud_hide")
        job_a_id = int(job_a["id"])
        db.update_job_progress(job_a_id, "complete", "running")
        db.update_job_progress(job_a_id, "email_otp", "running", "继续验证码")
        self.assertEqual("email_otp", db.get_job(job_a_id)["progress_stage"])

        db.finish_job_progress(job_a_id, success=True)
        self.assertEqual("complete", db.get_job(job_a_id)["progress_stage"])
        db.update_job_progress(job_a_id, "twofa", "success", "无 status 收口后晚到")
        self.assertEqual("complete", db.get_job(job_a_id)["progress_stage"])

        job_c = db.create_job("icloud_hide")
        job_c_id = int(job_c["id"])
        db.update_job_progress(job_c_id, "plan_check", "running", "查套餐中")
        db.update_job(job_c_id, status="failed", completed_at="2026-12-17T10:00:00+00:00")
        db.update_job_progress(job_c_id, "twofa", "success", "直接终态后晚到")
        after_c = db.get_job(job_c_id)
        self.assertEqual("plan_check", after_c["progress_stage"])
        self.assertNotIn("twofa", after_c["progress_steps"])
