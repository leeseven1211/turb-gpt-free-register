"""OAuth 巡检后只同步原后端中仍属于该凭证的目标。"""
from unittest.mock import patch

from core.storage import sub2api as sub2api_store
from core.storage.operations import store as operation
from tests.codex.support_oauth_sub2api import OAuthSub2ApiCase


class CodexOAuthSub2ApiMonitorTests(OAuthSub2ApiCase):
    def test_monitor_success_queues_original_targets_without_generic_upload(self):
        targets = {"backend_identity": "original-backend", "remote_account_ids": [41, 42]}
        with (
            patch.object(sub2api_store, "association_policy", return_value={
                "disconnected": False, "remote_account_ids": [41, 42],
            }) as policy,
            patch("core.integrations.sub2api.jobs.queue_sync", return_value={"accepted": True, "pending": True}) as queue,
        ):
            returned, run, row, upload = self._execute(targets=targets)
        self.assertEqual("success", run["status"])
        self.assertEqual("pending", returned["sub2api_sync"]["status"])
        policy.assert_called_once_with(row["id"], "original-backend")
        queue.assert_called_once_with(
            self.filename, remote_account_ids=[41, 42], trigger="sub2api_monitor",
            expected_backend="original-backend", expected_credential_id=row["id"],
        )
        upload.assert_not_called()

    def test_monitor_oauth_queues_only_original_targets_that_are_still_associated(self):
        targets = {"backend_identity": "original-backend", "remote_account_ids": [41, 42]}
        with (
            patch.object(sub2api_store, "association_policy", return_value={
                "disconnected": True, "remote_account_ids": [42, 43],
            }) as policy,
            patch("core.integrations.sub2api.jobs.queue_sync", return_value={"accepted": True, "pending": True}) as queue,
        ):
            returned, run, row, upload = self._execute(targets=targets)
        self.assertEqual("success", run["status"])
        self.assertEqual("pending", returned["sub2api_sync"]["status"])
        policy.assert_called_once_with(row["id"], "original-backend")
        queue.assert_called_once_with(
            self.filename, remote_account_ids=[42], trigger="sub2api_monitor",
            expected_backend="original-backend", expected_credential_id=row["id"],
        )
        upload.assert_not_called()

    def test_disconnected_backend_skips_oauth_auto_upload_without_failing_authorization(self):
        with (
            patch.object(sub2api_store, "association_policy", return_value={
                "disconnected": True, "remote_account_ids": [],
            }) as policy,
            patch("core.integrations.sub2api.jobs.queue_sync") as queue,
        ):
            returned, run, row, upload = self._execute()
        self.assertEqual("success", returned["status"])
        self.assertEqual("success", run["status"])
        sync = run["result_summary"]["sub2api_sync"]
        self.assertEqual("skipped", sync["status"])
        self.assertEqual("sub2api_remote_deleted", sync["reason_code"])
        events = operation.list_task_events(run["task_id"])["items"]
        self.assertIn("stage.skipped", [event["event_type"] for event in events if event["stage"] == "sub2api_sync"])
        self.assertIsNone(row.get("sub2_sync_error"))
        policy.assert_called_once_with(row["id"], "backend-test")
        queue.assert_not_called()
        upload.assert_not_called()

    def test_monitor_cancel_after_oauth_skips_followup_sync(self):
        targets = {"backend_identity": "original-backend", "remote_account_ids": [41]}
        with patch("core.integrations.sub2api.jobs.queue_sync") as queue:
            returned, run, _, upload = self._execute(targets=targets, cancelled=True)
        self.assertEqual("success", run["status"])
        self.assertEqual("cancelled", returned["sub2api_sync"]["status"])
        queue.assert_not_called()
        upload.assert_not_called()
