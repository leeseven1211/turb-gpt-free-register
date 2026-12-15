"""Sub2API 上传接口只接收任务，实际远端上传和本地写回由后台执行。"""
import unittest
from unittest.mock import patch

from core.integrations.sub2api import client as sub2api_client, manual_upload
from core.storage import codex
from webui.app import create_app
from webui.routes.account_routes import integrations


class Sub2ApiWebUploadTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app(auth_code="test-auth").test_client()
        self.client.environ_base["HTTP_X_AUTH_CODE"] = "test-auth"
        self.enterContext(patch("core.runtime.capabilities.require_feature", return_value=(True, "")))
        self.upload = self.enterContext(patch.object(sub2api_client, "upload_codex_oauth_credential"))
        self.mark = self.enterContext(patch.object(codex, "mark_codex_sub2_uploaded"))

    def tearDown(self):
        self.upload.assert_not_called()
        self.mark.assert_not_called()

    def test_single_account_returns_202_reference_without_remote_or_local_success_write(self):
        account = {"id": 23, "email": "fixture@example.test"}
        queued = {"accepted": True, "task_id": 17, "run_id": 29, "status": "queued"}
        with (
            patch.object(integrations.db, "get_account", return_value=account) as read,
            patch.object(manual_upload, "queue_account", return_value=queued) as queue,
        ):
            response = self.client.post("/api/accounts/23/codex/upload-sub2")
        self.assertEqual(202, response.status_code)
        self.assertEqual(17, response.json["task_id"])
        self.assertEqual("queued", response.json["status"])
        read.assert_called_once_with(23)
        queue.assert_called_once_with(account)

    def test_account_bulk_delegates_duplicates_and_returns_only_queue_receipts(self):
        result = {
            "accepted": True, "queued": [{"id": 23, "task_id": 17, "run_id": 29}],
            "queued_count": 1, "uploaded": [], "uploaded_count": 0,
        }
        with (
            patch.object(integrations.db, "get_account", side_effect=AssertionError("不应逐条读取账号")),
            patch.object(manual_upload, "queue_accounts", return_value=result) as queue,
        ):
            response = self.client.post("/api/accounts/codex/upload-sub2-bulk", json={"account_ids": [23, 23]})
        self.assertEqual(202, response.status_code)
        self.assertEqual(1, response.json["queued_count"])
        self.assertEqual("17", response.json["queued"][0]["task_id"])
        self.assertEqual(0, response.json["uploaded_count"])
        queue.assert_called_once_with([23, 23])

    def test_filename_bulk_delegates_duplicates_and_keeps_classified_enqueue_failures(self):
        filenames = ["fixture.json", "fixture.json", "stopped.json", ""]
        result = {
            "accepted": True, "queued": [{"filename": "fixture.json", "task_id": 17, "run_id": 29}],
            "queued_count": 1, "uploaded": [], "uploaded_count": 0,
            "failed": [{"filename": "stopped.json", "error_code": "sub2api_account_deactivated"}],
            "failed_count": 1, "skipped": [{"filename": "", "reason": "文件名非法"}], "skipped_count": 1,
        }
        with patch.object(manual_upload, "queue_filenames", return_value=result) as queued:
            response = self.client.post("/api/codex/upload-sub2-bulk", json={"filenames": filenames})
        self.assertEqual(202, response.status_code)
        queued.assert_called_once_with(filenames)
        self.assertEqual(1, response.json["queued_count"])
        self.assertEqual(0, response.json["uploaded_count"])
        self.assertEqual(1, response.json["failed_count"])
        self.assertEqual("sub2api_account_deactivated", response.json["failed"][0]["error_code"])
        self.assertEqual(1, response.json["skipped_count"])

    def test_deactivated_account_is_rejected_before_queue_or_remote(self):
        account = {
            "id": 23, "email": "fixture@example.test", "codex_status": "success",
            "account_status": "deactivated",
        }
        with (
            patch.object(integrations.db, "get_account", return_value=account),
            patch.object(manual_upload, "queue_filename") as queue,
        ):
            response = self.client.post("/api/accounts/23/codex/upload-sub2")
        self.assertEqual(400, response.status_code)
        self.assertEqual("sub2api_account_deactivated", response.json["error_code"])
        queue.assert_not_called()


if __name__ == "__main__":
    unittest.main()
