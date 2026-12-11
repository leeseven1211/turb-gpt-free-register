"""注册进度终态、恢复、取消及批次控制用例。"""

import tempfile
from pathlib import Path
from unittest.mock import patch
from core import db
from core.registration import service as registration_service
from core.storage import registration


class JobProgressControlCases:
    def _storage_patches(self, root: Path):
        return (
            patch.object(db, "_DATA_DIR", root),
            patch.object(db, "_LOG_DIR", root / "logs"),
        )

    def test_progress_tracks_stages_and_keeps_explicit_failure(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                job = db.create_job(
                    "icloud_hide",
                    batch_id="batch-demo",
                    batch_index=2,
                    batch_size=4,
                    batch_workers=3,
                )
                db.update_job_progress(job["id"], "email", "running", "领取邮箱")
                db.update_job_progress(job["id"], "browser", "running", "启动浏览器")

                row = db.get_job(job["id"])
                self.assertEqual(row["progress_steps"]["email"]["state"], "running")
                self.assertEqual(row["progress_steps"]["browser"]["state"], "running")
                self.assertEqual(row["batch_index"], 2)
                self.assertEqual(row["batch_size"], 4)
                self.assertEqual(row["batch_workers"], 3)

                db.update_job_progress(job["id"], "codex", "failed", "OAuth 超时")
                db.finish_job_progress(job["id"], success=True)
                row = db.get_job(job["id"])
                self.assertEqual(row["progress_steps"]["codex"]["state"], "failed")
                self.assertEqual(row["progress_steps"]["codex"]["detail"], "OAuth 超时")
                self.assertEqual(row["progress_steps"]["complete"]["state"], "success")
                self.assertEqual(row["progress_steps"]["complete"]["started_at"], row["created_at"])
                self.assertEqual(row["progress_stage"], "complete")

    def test_successful_closeout_marks_never_started_stages_skipped(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                job = db.create_job("icloud_hide")
                db.update_job_progress(job["id"], "email_otp", "success", "邮箱验证码已通过")
                db.update_job_progress(job["id"], "profile", "pending", "尚未开始")

                db.finish_job_progress(job["id"], success=True)

                row = db.get_job(job["id"])
                self.assertEqual(row["progress_steps"]["email_otp"]["state"], "success")
                self.assertEqual(row["progress_steps"]["profile"]["state"], "skipped")
                self.assertEqual(row["progress_steps"]["token"]["state"], "skipped")
                self.assertEqual(row["progress_steps"]["plan_check"]["state"], "skipped")
                self.assertEqual(row["progress_steps"]["complete"]["state"], "success")

    def test_failed_job_lands_on_current_stage(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                job = db.create_job("icloud_hide")
                db.update_job_progress(job["id"], "email_otp", "running")
                db.finish_job_progress(job["id"], success=False, detail="验证码超时")
                row = db.get_job(job["id"])
                self.assertEqual(row["progress_steps"]["email_otp"]["state"], "failed")
                self.assertEqual(row["progress_steps"]["email_otp"]["detail"], "验证码超时")
                self.assertEqual(row["progress_steps"]["profile"]["state"], "skipped")
                self.assertEqual(row["progress_steps"]["plan_check"]["state"], "skipped")
                self.assertEqual(row["progress_steps"]["complete"]["state"], "failed")

    def test_failed_codex_is_not_moved_to_successful_plan_check(self):
        with tempfile.TemporaryDirectory() as td:
            patches = self._storage_patches(Path(td))
            with patches[0], patches[1]:
                job = db.create_job("icloud_hide")
                db.update_job_progress(job["id"], "codex", "failed", "OAuth 失败")
                db.update_job_progress(job["id"], "plan_check", "running", "正在查套餐")
                db.update_job_progress(job["id"], "plan_check", "success", "free")

                db.finish_job_progress(job["id"], success=False, detail="Codex 未完成")

                row = db.get_job(job["id"])
                self.assertEqual(row["progress_steps"]["codex"]["state"], "failed")
                self.assertEqual(row["progress_steps"]["codex"]["detail"], "OAuth 失败")
                self.assertEqual(row["progress_steps"]["plan_check"]["state"], "success")
                self.assertEqual(row["progress_steps"]["complete"]["state"], "failed")

    def test_startup_recovers_interrupted_jobs_and_codex_account(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            patches = self._storage_patches(root)
            with patches[0], patches[1]:
                job = db.create_job("icloud_hide")
                db.update_job(job["id"], status="running", proxy_status="leased")
                db.update_job_progress(job["id"], "email_otp", "running", "等待验证码")

                recovered = db.recover_interrupted_registration_jobs()

                self.assertEqual(recovered, 1)
                row = db.get_job(job["id"])
                self.assertEqual(row["status"], "interrupted")
                self.assertEqual(row["proxy_status"], "interrupted")
                self.assertEqual(row["progress_steps"]["email_otp"]["state"], "failed")
                self.assertIn("WebUI 进程重启", row["error_message"])

    def test_job_stop_state_survives_unrelated_worker_update(self):
        job = db.create_job(
            "icloud_hide",
            batch_id="stop-race",
            batch_index=1,
            batch_size=1,
        )
        self.assertTrue(db.claim_job_for_execution(job["id"]))
        self.assertTrue(
            db.transition_job_status(
                job["id"],
                ("running",),
                "stopping",
                error_message="用户手动停止中",
            )
        )

        # 线程停止前仍可能写入代理/邮箱字段，不能把 stopping 覆盖回 running。
        db.update_job(job["id"], proxy_status="leased", email="race@example.com")
        db.finish_job_progress(job["id"], success=False, detail="用户手动停止", failure_state="stopped")
        row = db.get_job(job["id"])
        self.assertEqual(row["status"], "stopping")
        self.assertEqual(row["proxy_status"], "leased")
        self.assertEqual(row["email"], "race@example.com")
        self.assertFalse(db.claim_job_for_execution(job["id"]))

    def test_batch_control_only_changes_target_batch(self):
        first = db.create_job("icloud_hide", batch_id="batch-a", batch_index=1, batch_size=2)
        second = db.create_job("icloud_hide", batch_id="batch-a", batch_index=2, batch_size=2)
        other = db.create_job("icloud_hide", batch_id="batch-b", batch_index=1, batch_size=1)
        self.assertTrue(db.claim_job_for_execution(first["id"]))
        self.assertTrue(db.claim_job_for_execution(other["id"]))

        stopped = registration_service.request_stop_batch("batch-a")
        self.assertTrue(stopped["ok"])
        self.assertEqual(stopped["stopped"], 1)
        self.assertEqual(db.get_job(first["id"])["status"], "stopped")
        self.assertEqual(db.get_job(second["id"])["status"], "pending")
        self.assertEqual(db.get_job(other["id"])["status"], "running")

        cancelled = registration_service.cancel_pending_jobs(batch_id="batch-a")
        self.assertEqual(cancelled, 1)
        self.assertEqual(db.get_job(second["id"])["status"], "cancelled")
        self.assertEqual(db.get_job(other["id"])["status"], "running")

    def test_batch_cancel_closes_only_cancelled_jobs_queued_runs(self):
        # verify() 只读取已安装迁移的事实；新测试 schema 先登记迁移版本。
        registration.backfill()
        first = db.create_job("icloud_hide", batch_id="cancel-a")
        second = db.create_job("icloud_hide", batch_id="cancel-a")
        other = db.create_job("icloud_hide", batch_id="cancel-b")

        self.assertEqual(registration_service.cancel_pending_jobs(batch_id="cancel-a"), 2)

        for job in (first, second):
            run = registration.list_runs(int(job["attempt_id"]))[0]
            self.assertEqual(db.get_job(int(job["id"]))["status"], "cancelled")
            self.assertEqual(run["status"], "cancelled")
            self.assertIsNotNone(run["completed_at"])
        self.assertEqual(registration.list_runs(int(other["attempt_id"]))[0]["status"], "queued")
        self.assertEqual(registration.verify()["checks"]["terminal_jobs_with_active_run"], 0)

    def test_single_pending_cancel_closes_queued_run(self):
        job = db.create_job("icloud_hide", batch_id="cancel-single")

        result = registration_service.request_stop_job(int(job["id"]))

        self.assertEqual(result["state"], "cancelled")
        run = registration.list_runs(int(job["attempt_id"]))[0]
        self.assertEqual(run["status"], "cancelled")
        self.assertIsNotNone(run["completed_at"])

    def test_retry_after_pending_cancel_gets_its_own_run(self):
        root = db.create_job("icloud_hide", batch_id="cancel-retry")
        self.assertEqual(registration_service.cancel_pending_jobs(batch_id="cancel-retry"), 1)

        child, created = db.create_retry_job(
            int(root["id"]), job_type="registration", email_source="icloud_hide",
        )

        self.assertTrue(created)
        runs = registration.list_runs(int(root["attempt_id"]))
        run_by_job = {int(run["job_id"]): run for run in runs}
        self.assertEqual(set(run_by_job), {int(root["id"]), int(child["id"])})
        self.assertEqual(run_by_job[int(root["id"])]["status"], "cancelled")
        self.assertEqual(run_by_job[int(child["id"])]["status"], "queued")
