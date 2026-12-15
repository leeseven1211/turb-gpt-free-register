"""注册批次公开状态、统计与原始重跑依据。"""

from copy import deepcopy
import logging
from unittest.mock import patch

from flask import Flask

from core.registration.batch_progress import group_progress_batch
from core.storage import admin_repository as repository
from tests.support_pg import PostgresTestCase
from webui.presentation.job_batches import _latest_progress_batch
from webui.routes.jobs import create_jobs_blueprint
from webui.runtime import WebUIContext
from tests.storage_support import account_record_access, record_fixtures


class JobPublicStatusTests(PostgresTestCase):
    def setUp(self):
        account_record_access.initialize_record_schema()
        repository.clear_progress_batches_cache()
        self.ids = {}
        for status in ("failed", "request_unknown", "attention_required", "manual_reconcile", "success", "pending"):
            self.ids[status] = record_fixtures.create_registration_job(
                {
                    "job_uuid": f"public-job-{status}",
                    "status": status,
                    "batch_id": "public-jobs",
                    "cause_code": "email_otp_failed" if status != "success" else None,
                    "auth_diagnostics": {"operation": "email_otp", "failure_kind": "no_mail"},
                }
            )

    def test_retry_uses_original_current_status_before_public_projection(self):
        previous = self.ids["request_unknown"]
        current = record_fixtures.create_registration_job({
            "job_uuid": "public-job-retry", "status": "request_unknown", "batch_id": "retry",
            "parent_job_id": previous, "root_job_id": previous, "retry_attempt": 1,
        })
        seen = {}

        def retry(rows):
            seen.update({row["id"]: row["status"] for row in rows})
            return {
                row["id"]: {"retryable": True, "retry_action": "registration_resume", "display_status": row["status"]}
                for row in rows
            }

        with patch("core.registration.service.get_retry_info_bulk", side_effect=retry):
            batch = repository.list_jobs(progress_batch_id="public-jobs")["batch"]
        expected = {job_id: status for status, job_id in self.ids.items()}
        expected[current] = expected.pop(previous)
        self.assertEqual(expected, seen)
        self.assertEqual([previous, current], [row["id"] for row in batch.slots[previous]])
        self.assertTrue(all(row["status"] == "failed" for row in batch.slots[previous]))
        self.assertTrue(all(row["display_status"] == "failed" for row in batch.slots[previous]))
        self.assertNotIn("retry_action", batch.slots[previous][0])
        self.assertTrue(batch.slots[previous][-1]["retryable"])
        self.assertEqual("registration_resume", batch.slots[previous][-1]["retry_action"])
        self.assertEqual("request_unknown", record_fixtures.snapshot_registration_job(current)["status"])

    def test_public_batch_and_dashboard_counts_match_the_job_rows(self):
        public = repository.list_jobs(progress_batch_id="public-jobs")
        batch = public["progress_batches"][0]
        self.assertEqual(4, batch["status_counts"]["failed"])
        self.assertEqual(1, batch["status_counts"]["pending"])
        self.assertNotIn("request_unknown", batch["status_counts"])
        self.assertNotIn("manual_reconcile", batch["status_counts"])
        self.assertEqual({"failed", "success", "pending"}, {row["status"] for row in public["batch"].rows})
        dashboard = repository.dashboard_aggregates(public_status=True)
        self.assertEqual({"failed": 4, "success": 1, "pending": 1}, dashboard["jobs"]["counts"])
        self.assertIn("request_unknown", repository.dashboard_aggregates()["jobs"]["counts"])

    def test_saved_partial_result_is_preserved_in_every_public_query(self):
        partial_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "saved-partial",
                "status": "attention_required",
                "requested_status": "partial_success",
                "batch_id": "partial-batch",
            }
        )
        batches = repository.list_jobs(progress_batch_id="partial-batch")
        item, = batches["batch"].rows
        self.assertEqual(partial_id, item["id"])
        self.assertEqual("partial_success", item["status"])
        batch = next(item for item in batches["progress_batches"] if item["batch_id"] == "partial-batch")
        self.assertEqual(1, batch["status_counts"]["partial_success"])
        self.assertEqual(1, repository.dashboard_aggregates(public_status=True)["jobs"]["counts"]["partial_success"])
        self.assertEqual("attention_required", record_fixtures.snapshot_registration_job(partial_id)["status"])

    def test_historical_twofa_failure_does_not_override_current_complete_account(self):
        account_id = record_fixtures.create_account(
            {
                "email": "historical-twofa-failure@example.test",
                "access_token": "current-token",
                "extra_json": {
                    "account_password": "current-password",
                    "account_password_state": "confirmed",
                },
                "totp_secret": "current-totp",
                "plan_check_status": "success",
                "codex_status": "success",
            }
        )
        job_id = record_fixtures.create_registration_job(
            {
                "job_uuid": "historical-twofa-failure-job",
                "email": "historical-twofa-failure@example.test",
                "account_id": account_id,
                "status": "partial_success",
                "batch_id": "historical-twofa-failure-batch",
                "data": {
                    "config_snapshot": {
                        "password_enabled": True,
                        "plan_check_enabled": True,
                        "twofa_enabled": True,
                        "codex_enabled": True,
                    },
                    "progress_steps": {"twofa": {"state": "failed", "detail": "历史失败"}},
                },
            }
        )
        listing = repository.list_jobs(progress_batch_id="historical-twofa-failure-batch", progress_detail=False)
        item, = listing["batch"].current
        self.assertEqual(job_id, item["id"])
        self.assertEqual("success", item["display_status"])
        self.assertEqual("partial_success", record_fixtures.snapshot_registration_job(job_id)["status"])

    def test_jobs_api_enables_public_queries_and_classifies_empty_error_messages(self):
        app = Flask("public-jobs")
        context = WebUIContext(app, logging.getLogger("public-jobs"))
        app.register_blueprint(create_jobs_blueprint(context))
        result = app.test_client().get("/api/jobs?view=batch&progress_batch_id=public-jobs&progress_detail=0")
        self.assertEqual(200, result.status_code)
        payload = result.get_json()
        self.assertEqual({"ok", "total", "status_counts", "progress_batch", "progress_batches"}, set(payload))
        self.assertEqual(len(self.ids), payload["total"])
        failed = [row for row in payload["progress_batch"]["items"] if row["status"] == "failed"]
        self.assertEqual({self.ids[key] for key in (
            "failed", "request_unknown", "attention_required", "manual_reconcile",
        )}, {row["id"] for row in failed})
        for row in failed:
            self.assertEqual("MAIL-OTP-002", row["error_info"]["display_code"])
            self.assertEqual("未收到新的验证码邮件", row["error_info"]["summary"])

    def test_public_progress_history_changes_only_display_and_keeps_receipts(self):
        rows = [
            {
                "id": 1,
                "batch_id": "history",
                "status": "request_unknown",
                "batch_index": 1,
                "result_summary": {"outcome": "request_unknown", "remote_intent_state": "unknown"},
                "progress": {
                    "outcome": {"status": "request_unknown"},
                    "routes": [{"run_status": "attention_required", "steps": [{"display_status": "unconfirmed"}]}],
                    "remote_intent": {"state": "unknown"},
                },
            }
        ]
        before = deepcopy(rows)
        batch = group_progress_batch(rows)
        public = _latest_progress_batch(batch, public_status=True)
        self.assertEqual({"failed": 1, "active": 0}, public["status_counts"])
        item = public["items"][0]
        self.assertEqual("failed", item["status"])
        self.assertEqual("failed", item["attempts"][0]["status"])
        self.assertEqual("failed", item["progress"]["outcome"]["status"])
        self.assertEqual("failed", item["progress"]["routes"][0]["run_status"])
        self.assertEqual("unknown", item["progress"]["remote_intent"]["state"])
        self.assertEqual(before, rows)
        self.assertEqual("request_unknown", _latest_progress_batch(batch)["items"][0]["status"])

    def test_job_log_detail_exposes_failed_without_mutating_stored_result(self):
        app = Flask("public-job-log")
        app.register_blueprint(create_jobs_blueprint(WebUIContext(app, logging.getLogger("public-job-log"))))
        job_id = self.ids["request_unknown"]
        with patch("core.registration.service.read_job_log", return_value="历史日志"):
            response = app.test_client().get(f"/api/jobs/{job_id}/log")
        self.assertEqual(200, response.status_code)
        job = response.get_json()["job"]
        self.assertEqual("failed", job["status"])
        self.assertEqual("MAIL-OTP-002", job["error_info"]["display_code"])
        self.assertEqual("request_unknown", record_fixtures.snapshot_registration_job(job_id)["status"])
