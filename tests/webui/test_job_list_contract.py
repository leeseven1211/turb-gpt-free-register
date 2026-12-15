"""注册进度只接受批次视图，卡片仅公开展示所需的字段。"""
from unittest import TestCase
from unittest.mock import patch

from core.registration.batch_progress import group_progress_batch
from webui.app import create_app


class JobListContractTests(TestCase):
    def setUp(self):
        self.client = create_app(auth_code="job-list-contract").test_client()
        self.headers = {"X-Auth-Code": "job-list-contract"}

    def test_missing_or_unsupported_view_is_rejected_before_reading_jobs(self):
        with patch("webui.routes.job_routes.queries.admin_repository.list_jobs") as read:
            for url in ("/api/jobs", "/api/jobs?view=unknown"):
                with self.subTest(url=url):
                    response = self.client.get(url, headers=self.headers)
                    self.assertEqual(400, response.status_code)
                    self.assertFalse(response.get_json()["ok"])
                    self.assertIn("view=batch", response.get_json()["error"])
        read.assert_not_called()

    def test_batch_card_exposes_driver_without_private_snapshot_or_storage_rows(self):
        stored = {
            "id": 7, "batch_id": "public", "status": "success",
            "email": "example@example.test", "email_source": "icloud_hide",
            "config_snapshot": {"registration_driver": "protocol_oss_2", "private": "synthetic"},
            "progress": {"status": "success", "routes": []},
        }
        repository_payload = {
            "ok": True, "total": 1, "status_counts": {"active": 0},
            "batch": group_progress_batch([stored]), "progress_batches": [{"batch_id": "public"}],
        }
        with patch(
            "webui.routes.job_routes.queries.admin_repository.list_jobs", return_value=repository_payload,
        ), patch("webui.routes.job_routes.common.operation_task_store.list_batches", return_value=[]):
            response = self.client.get("/api/jobs?view=batch", headers=self.headers)

        self.assertEqual(200, response.status_code)
        payload = response.get_json()
        self.assertEqual({"ok", "total", "status_counts", "progress_batch", "progress_batches"}, set(payload))
        self.assertEqual([{"batch_id": "public"}], payload["progress_batches"])
        card, = payload["progress_batch"]["items"]
        self.assertEqual((7, "success", "protocol_oss_2"), (card["id"], card["status"], card["registration_driver"]))
        self.assertEqual((stored["email"], stored["email_source"]), (card["email"], card["email_source"]))
        self.assertNotIn("config_snapshot", card)
        self.assertNotIn("synthetic", response.get_data(as_text=True))
