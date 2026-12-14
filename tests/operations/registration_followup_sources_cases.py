"""注册补跑收口的主题行为回归。"""
from __future__ import annotations
from unittest.mock import patch
from core import db
from core.storage.operations import store as operation
from core.registration import service
from tests.storage_support import record_fixtures
from tests.storage_support import operations_followup_facts as fixture


class FollowupSourcesCases:
    def test_periodic_closeout_repairs_historical_successful_child(self):
        queued = self.enqueue_child()
        from core.storage.operations import registration_completion

        with patch.object(
            registration_completion,
            "reconcile_parent_registration_job_for_child",
            return_value=False,
        ):
            operation.finish_run(queued["run_id"], status="success", result_summary={"ok": True})

        self.assertEqual("partial_success", db.get_job(self.job["id"])["status"])
        with fixture.legacy_closeout_search_path():
            closed = service.close_jobs_for_completed_account_tasks(limit=50)
        self.assertGreaterEqual(closed, 1)
        self.assertEqual("success", db.get_job(self.job["id"])["status"])
        self.assertEqual("", db.get_job(self.job["id"])["error_message"] or "")


    def test_native_plan_check_success_closes_job_from_failed_account_status(self):
        record_fixtures.update_account(self.account_id, {
            "plan_check_status": "failed",
            "plan_check_ok": False,
        })
        queued = self.enqueue_plan_check()
        self.assertIsNone(operation.get_task(queued["task_id"], include_events=False)["parent_task_id"])
        record_fixtures.update_account(self.account_id, {
            "plan_check_status": "failed",
            "plan_check_ok": False,
        })
        self.assertEqual("failed", record_fixtures.snapshot_account(self.account_id)["plan_check_status"])

        record_fixtures.update_account(self.account_id, {
            "plan_check_status": "success",
            "plan_check_ok": True,
        })
        operation.finish_run(
            queued["run_id"],
            status="success",
            result_summary={"ok": True, "current_plan_type": "free"},
        )

        self.assertEqual("success", operation.get_task(queued["task_id"], include_events=False)["status"])
        self.assertEqual("success", operation.get_run(queued["run_id"])["status"])
        self.assertEqual("success", record_fixtures.snapshot_account(self.account_id)["plan_check_status"])
        self.assertEqual("success", db.get_job(self.job["id"])["status"])
        self.assertEqual("", db.get_job(self.job["id"])["error_message"] or "")
        self.assertEqual("success", self.parent()["status"])
        batch = next(item for item in operation.list_batches() if item["id"] == self.parent()["batch_id"])
        self.assertEqual(1, batch["success_count"])


    def test_native_codex_retry_success_closes_job_and_persists_parent_success(self):
        job_data = dict(db.get_job(self.job["id"]).get("data") or {})
        job_data["config_snapshot"] = {**self.snapshot, "codex_enabled": True}
        record_fixtures.update_registration_job(self.job["id"], {"data": job_data})
        record_fixtures.update_account(self.account_id, {"codex_status": "failed"})

        queued = self.enqueue_codex_retry()
        child = operation.get_task(queued["task_id"], include_events=False)
        self.assertEqual("native_operations", child["source_system"])
        self.assertEqual(self.parent_id, child["parent_task_id"])
        parent_before = operation.get_task(self.parent_id, include_events=False)
        parent_run_id = int(parent_before["last_run_id"])
        batch_id = int(parent_before["batch_id"])

        record_fixtures.update_account(self.account_id, {"codex_status": "success"})
        operation.finish_run(
            queued["run_id"],
            status="success",
            result_summary={"ok": True, "codex_status": "success"},
        )

        child_after = operation.get_task(queued["task_id"], include_events=False)
        self.assertEqual("success", child_after["status"])
        self.assertEqual("success", operation.get_run(queued["run_id"])["status"])
        parent_after, parent_run_after = self.persisted_task_run(self.parent_id, parent_run_id)
        self.assertEqual("success", parent_after["status"])
        self.assertEqual("success", parent_run_after["status"])
        self.assertEqual("success", db.get_job(self.job["id"])["status"])
        batch = next(item for item in operation.list_batches() if item["id"] == batch_id)
        self.assertEqual(1, batch["success_count"])
