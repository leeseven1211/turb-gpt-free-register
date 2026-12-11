"""旧数组和分页对象使用相同的任务展示字段。"""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from webui.app import create_app


class JobListContractTests(TestCase):
    def test_default_array_and_paged_response_keep_the_same_public_items(self):
        client = create_app(auth_code="job-list-contract").test_client()
        stored = {
            "id": 7,
            "status": "success",
            "email": "example@example.test",
            "email_source": "icloud_hide",
            "config_snapshot": {"registration_driver": "protocol_oss_2", "private": "synthetic"},
            "progress": {"status": "success", "routes": []},
        }
        repository_payload = {
            "items": [stored],
            "total": 1,
            "page": 1,
            "page_size": 20,
            "progress_rows": [],
        }
        expected = [{
            "id": 7,
            "status": "success",
            "email": "example@example.test",
            "email_source": "icloud_hide",
            "registration_driver": "protocol_oss_2",
            "progress": {"status": "success", "routes": []},
        }]

        for url, paged in (("/api/jobs", False), ("/api/jobs?paged=1&page_size=20", True)):
            with self.subTest(url=url), patch(
                "webui.routes.jobs.admin_repository.list_jobs",
                return_value=deepcopy(repository_payload),
            ), patch(
                "webui.routes.jobs.operation_task_store.get_registration_progress", return_value={},
            ), patch(
                "webui.routes.jobs.operation_task_store.list_batches", return_value=[],
            ), patch("config.email.USE_EMAIL_SERVICE", True):
                response = client.get(url, headers={"X-Auth-Code": "job-list-contract"})

            self.assertEqual(response.status_code, 200)
            payload = response.get_json()
            if paged:
                self.assertEqual(payload["total"], 1)
                self.assertTrue(payload["compact"])
                self.assertIsNone(payload["progress_batch"])
                self.assertNotIn("progress_rows", payload)
                self.assertEqual(payload["items"], expected)
            else:
                self.assertEqual(payload, expected)
