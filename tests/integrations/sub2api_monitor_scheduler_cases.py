"""Sub2ApiMonitorTests：scheduler 场景，沿用原测试类收集与夹具。"""
import importlib
from unittest.mock import patch


class Sub2ApiMonitorSchedulerCases:
    def test_unmatched_historical_repair_does_not_start_a_new_sync(self):
        self.store.save_repair("test-backend", 42, stage="waiting_manual", remote_account_ids=[99], source_generation="old-generation")
        self.remote = []
        self.monitor._run_once()
        self.sync.assert_not_called()
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()


    def test_backend_change_between_identity_and_scan_never_binds_foreign_ids(self):
        self.fetch.side_effect = self.monitor.client.Sub2ApiSyncError(
            "configuration", "sub2api_backend_changed", "模拟扫描前切换后端")
        result = self.monitor._run_once()
        self.fetch.assert_called_once_with(group_ids=[3], expected_backend="test-backend")
        self.assertEqual(1, result["reasons"].get("remote_scan_failed"))
        self.assertEqual([], self.store.list_repairs("test-backend", active_only=False))
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()
        self.sync.assert_not_called()


    def test_new_remote_error_target_reauthorizes_despite_previously_synced_generation(self):
        self.remote[0]["error_message"] = "unexpected upstream state"
        self.sync.return_value = {"accepted": True, "pending": False, "items": [{"status": "success"}]}
        self.store.save_repair("test-backend", 42, stage="idle", remote_account_ids=[7],
            last_sync_generation=self.monitor.jobs.credential_generation(self.content), next_attempt_at=0)
        self.remote.append({**self.remote[0], "id": 8})
        with patch("core.integrations.sub2api.monitor._now", return_value=1400):
            self.monitor._run_once()
        self.assertEqual(1, self.oauth.call_count)
        self.assertEqual(self.oauth.call_args.kwargs["remote_account_ids"], [7, 8])
        self.sync.assert_not_called()


    def test_refresh_unknown_survives_restart_without_new_refresh_or_oauth(self):
        self.seed_refresh_wait()
        self.run.return_value = {"id": 11, "status": "request_unknown", "result_summary": {"error_code": "request_unknown", "error": "token endpoint HTTP 503"}}
        self.monitor._run_once(continuation_only=True)
        self.monitor = importlib.reload(self.monitor)
        self.monitor._run_once(continuation_only=True)
        self.assertEqual(self.store.get_repair("test-backend", 42)["last_code"], "needs_reconciliation")
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()


    def test_cancelled_oauth_sync_receipt_precedes_changed_credential_generation(self):
        self.refresh.return_value = {"accepted": False, "error_code": "reauth_required"}
        self.monitor._run_once(force=True)
        self.content["access_token"] = "reauthorized-but-sync-stopped"
        self.run.return_value = {"id": 21, "status": "success", "result_summary": {
            "sub2api_sync": {"status": "cancelled", "error_code": "sub2api_sync_cancelled"},
        }}
        self.monitor._run_once()
        self.monitor = importlib.reload(self.monitor)
        self.monitor._run_once()
        final = self.store.get_repair("test-backend", 42)
        self.assertEqual("waiting_manual", final["stage"])
        self.assertEqual("sub2api_sync_cancelled", final["last_code"])
        self.assertEqual(self.monitor.jobs.credential_generation(self.content), final["source_generation"])
        self.assertFalse(final["manual_requested"])
        self.sync.assert_not_called()
        self.oauth.assert_called_once()
