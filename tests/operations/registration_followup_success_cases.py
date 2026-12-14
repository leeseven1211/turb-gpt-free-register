"""注册补跑收口的主题行为回归。"""
from __future__ import annotations
from core import db
from core.storage.operations import store as operation
from tests.storage_support import record_fixtures
from tests.storage_support import operations_registration_facts as registration_fixture


class FollowupSuccessCases:
    def test_real_child_success_closes_legacy_job_and_sync_keeps_failure_evidence(self):
        queued = self.enqueue_child()
        child = operation.get_task(queued["task_id"], include_events=False)
        self.assertEqual("webui_runtime", child["source_system"])
        self.assertEqual("account_setup_retry", child["task_type"])
        self.assertEqual(self.parent_id, child["parent_task_id"])
        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])

        operation.finish_run(
            queued["run_id"],
            status="success",
            result_summary={"setup_step_receipts": [{
                "step": "twofa", "ok": True, "receipt_state": "confirmed",
            }]},
        )

        child_after = operation.get_task(queued["task_id"], include_events=False)
        self.assertEqual("success", child_after["status"])
        self.assertEqual("success", operation.get_run(queued["run_id"])["status"])
        parent_batch_id = self.parent()["batch_id"]
        self.assertIsNotNone(parent_batch_id)
        batch = next(item for item in operation.list_batches() if item["id"] == parent_batch_id)
        self.assertEqual(1, batch["success_count"])

        closed = db.get_job(self.job["id"])
        self.assertEqual("success", closed["status"])
        self.assertEqual("", closed["error_message"] or "")
        self.assertEqual("failed", closed["progress_steps"]["twofa"]["state"])
        self.assertEqual("历史 2FA 失败", closed["progress_steps"]["twofa"]["detail"])

        task = self.parent()
        self.assertTrue(any(event["message"] == "历史 2FA 失败" for event in task["events"]))
        operation.sync_registration_job(self.job["id"])
        synced = db.get_job(self.job["id"])
        self.assertEqual("success", synced["status"])
        self.assertEqual("", synced["error_message"] or "")
        self.assertTrue(any(event["message"] == "历史 2FA 失败" for event in self.parent()["events"]))


    def test_child_success_rolls_back_with_parent_job_and_child_run(self):
        queued = self.enqueue_child()

        with self.assertRaisesRegex(RuntimeError, "故意回滚"):
            registration_fixture.finish_registration_and_abort(queued["run_id"])

        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])
        self.assertNotEqual("success", operation.get_run(queued["run_id"])["status"])


    def test_old_child_success_cannot_close_job_after_child_retry_created(self):
        queued = self.enqueue_child()
        operation.finish_run(queued["run_id"], status="success", result_summary={"ok": True})
        db.update_job(self.job["id"], status="partial_success", error="新的补跑待完成")

        retried = operation.retry_runtime_task(queued["task_id"], trigger="manual_retry")
        self.assertNotEqual(queued["run_id"], retried["id"])
        operation.finish_run(queued["run_id"], status="success", result_summary={"ok": True})

        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])
        self.assertEqual("queued", operation.get_run(retried["id"])["status"])


    def test_old_child_success_cannot_close_old_job_after_parent_run_is_newer(self):
        queued = self.enqueue_child()
        newer, _ = db.create_retry_job(
            self.job["id"],
            job_type="registration_resume",
            email_source="outlook",
            email=self.email,
            account_id=self.account_id,
        )
        latest_parent = operation.get_task(self.parent_id, include_events=False)["last_run_id"]
        self.assertNotEqual(self.parent_run_id, latest_parent)

        operation.finish_run(queued["run_id"], status="success", result_summary={"ok": True})

        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])
        self.assertIn(db.get_job(newer["id"])["status"], {"pending", "queued", "running"})


    def test_closeout_uses_job_snapshot_and_does_not_treat_missing_required_step_as_skipped(self):
        record_fixtures.update_account(self.account_id, {"codex_status": "failed"})
        record_fixtures.update_registration_job(self.job["id"], {
            "data": {
                "config_snapshot": {
                    "password_enabled": True,
                    "plan_check_enabled": True,
                    "twofa_enabled": True,
                    "codex_enabled": False,
                },
                "progress_steps": {},
            },
        })
        queued = self.enqueue_child()
        operation.finish_run(
            queued["run_id"],
            status="success",
            result_summary={"setup_step_receipts": [{
                "step": "twofa", "ok": True, "receipt_state": "confirmed",
            }]},
        )
        self.assertEqual("success", db.get_job(self.job["id"])["status"])

        record_fixtures.update_account(self.account_id, {"totp_secret": ""})
        db.update_job(self.job["id"], status="partial_success", error="等待原要求步骤")
        retried = operation.retry_runtime_task(queued["task_id"], trigger="manual_retry")
        operation.finish_run(
            retried["id"],
            status="success",
            result_summary={"setup_step_receipts": [{
                "step": "twofa", "ok": True, "receipt_state": "confirmed",
            }]},
        )
        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])
