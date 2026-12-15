"""历史注册作业及批次进度投影用例。"""

from unittest.mock import patch
from core.storage import admin_repository
from core import db
from core.registration.batch_progress import group_progress_batch
from webui.presentation.job_batches import _latest_progress_batch
from webui.presentation.job_rows import _compact_job_for_list


class JobProgressProjectionCases:
    def test_repository_projects_legacy_retry_batch_back_to_root_batch(self):
        root = db.create_job(
            "icloud_hide", batch_id="root-batch", batch_index=1, batch_size=1, batch_workers=2,
        )
        db.update_job(root["id"], status="partial_success", completed_at="2026-08-28T11:00:00")
        retry, _created = db.create_retry_job(
            root["id"], job_type="registration_resume", email_source="icloud_hide",
            email="pending@example.com", batch_id="legacy-child-batch", batch_index=1,
            batch_size=1, batch_workers=2,
        )
        db.update_job(retry["id"], status="success", completed_at="2026-08-28T11:02:00")

        payload = admin_repository.list_jobs(progress_batch_id="root-batch")
        grouped = payload["batch"]
        self.assertEqual([root["id"], retry["id"]], [row["id"] for row in grouped.rows])
        self.assertEqual([retry["id"]], [row["id"] for row in grouped.current])
        batch = _latest_progress_batch(grouped)

        self.assertEqual(batch["batch_id"], "root-batch")
        self.assertEqual(batch["total"], 1)
        self.assertEqual(batch["status_counts"]["success"], 1)
        self.assertEqual([item["id"] for item in batch["items"][0]["attempts"]], [root["id"], retry["id"]])
        summaries = {item["batch_id"]: item for item in payload["progress_batches"]}
        self.assertEqual(summaries["root-batch"]["total"], 1)
        self.assertNotIn("legacy-child-batch", summaries)

    def test_historical_job_marks_new_auth_redirect_stage_skipped(self):
        row = {
            "id": 1,
            "status": "success",
            "progress_steps": {
                "submit_email": {
                    "state": "success",
                    "started_at": "2026-08-13T12:00:00",
                    "completed_at": "2026-08-13T12:00:20",
                },
                "email_otp": {"state": "success"},
            },
        }

        compact = _compact_job_for_list(row)

        self.assertNotIn("auth_redirect", compact["progress_steps"])
        self.assertEqual(2, compact["progress"]["flow_version"])
        self.assertNotIn("auth_redirect", row["progress_steps"])

    def test_historical_terminal_job_gets_plan_and_total_duration_stages(self):
        row = {
            "id": 2,
            "status": "success",
            "created_at": "2026-08-13T12:00:00",
            "started_at": "2026-08-13T12:00:02",
            "completed_at": "2026-08-13T12:01:30",
            "progress_steps": {
                "codex": {
                    "state": "success",
                    "started_at": "2026-08-13T12:01:00",
                    "completed_at": "2026-08-13T12:01:20",
                },
            },
        }

        compact = _compact_job_for_list(row)

        self.assertNotIn("plan_check", compact["progress_steps"])
        self.assertEqual("success", compact["progress"]["outcome"]["status"])
        self.assertNotIn("plan_check", row["progress_steps"])

    def test_progress_batch_groups_retry_job_into_original_slot(self):
        rows = [
            {
                "id": 751, "status": "partial_success", "batch_id": "original-batch",
                "batch_index": 7, "batch_size": 10, "retry_attempt": 0,
                "created_at": "2026-08-28T11:11:36", "completed_at": "2026-08-28T11:20:45",
                "progress_steps": {"email_otp": {"state": "failed"}},
            },
            {
                "id": 755, "root_job_id": 751, "parent_job_id": 751,
                "status": "success", "batch_id": "legacy-retry-batch", "batch_index": 1,
                "retry_attempt": 1, "created_at": "2026-08-28T11:22:12",
                "completed_at": "2026-08-28T11:24:19", "progress_steps": {"complete": {"state": "success"}},
            },
            {
                "id": 752, "status": "success", "batch_id": "original-batch",
                "batch_index": 8, "batch_size": 10, "retry_attempt": 0,
                "created_at": "2026-08-28T11:11:36", "completed_at": "2026-08-28T11:19:00",
                "progress_steps": {"complete": {"state": "success"}},
            },
        ]

        batch = _latest_progress_batch(group_progress_batch(rows))

        self.assertEqual(batch["batch_id"], "original-batch")
        self.assertEqual(batch["total"], 2)
        self.assertEqual(batch["status_counts"]["success"], 2)
        slot = next(item for item in batch["items"] if item["batch_index"] == 7)
        self.assertEqual(slot["id"], 755)
        self.assertEqual(slot["retry_count"], 1)
        self.assertEqual([item["id"] for item in slot["attempts"]], [751, 755])

    def test_progress_batch_reuses_current_attempt_error_classification(self):
        from webui.presentation import job_diagnostics

        rows = [
            {"id": 1, "batch_id": "batch", "status": "failed", "error_message": "历史请求失败"},
            {"id": 2, "root_job_id": 1, "retry_attempt": 1, "batch_id": "batch",
             "status": "request_unknown", "error_message": "当前请求失败"},
        ]
        with patch.object(job_diagnostics, "_job_error_info", wraps=job_diagnostics._job_error_info) as error_info:
            current = _latest_progress_batch(group_progress_batch(rows), summarize_routes=True, public_status=True)["items"][0]

        attempts = current["attempts"]
        self.assertEqual([1, 2], [attempt["id"] for attempt in attempts])
        self.assertEqual("failed", current["status"])
        self.assertEqual(current["status"], attempts[-1]["status"])
        self.assertEqual(current["error_message"], attempts[-1]["error_message"])
        self.assertEqual(current["error_info"], attempts[-1]["error_info"])
        self.assertEqual([2, 1], [call.args[0]["id"] for call in error_info.call_args_list])

    def test_historical_successful_route_retry_hides_unreliable_stage_timing(self):
        compact = _compact_job_for_list({
            "id": 749,
            "status": "success",
            "error_message": "代理线路瞬时失败，准备换线重试: browser shell failed",
            "progress_steps": {
                "browser": {
                    "state": "success",
                    "started_at": "2026-08-28T11:12:17",
                    "completed_at": "2026-08-28T11:16:38",
                },
            },
        })

        self.assertEqual(compact["internal_retry_count"], 1)
        self.assertTrue(compact["legacy_retry_timing"])
        self.assertNotIn("error_message", compact)
        self.assertIn("换线重试", compact["warning_summary"])
        self.assertNotIn("network", compact["progress_steps"])
        network = next(step for step in compact["progress"]["main_steps"] if step["id"] == "network")
        self.assertNotEqual("success", network["state"])

    def test_compact_job_exposes_only_the_registration_driver_from_its_snapshot(self):
        compact = _compact_job_for_list({
            "id": 912,
            "status": "pending",
            "data": {
                "config_snapshot": {"registration_driver": "protocol_oss"},
                "private_config": {"token": "must-not-be-exposed"},
            },
        })

        self.assertEqual(compact["registration_driver"], "protocol_oss")
        self.assertNotIn("data", compact)
        self.assertNotIn("private_config", compact)
