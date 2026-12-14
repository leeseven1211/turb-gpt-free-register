"""Sub2ApiMonitorTests：reauthorization 场景，沿用原测试类收集与夹具。"""
import importlib
import json
from unittest.mock import patch


class Sub2ApiMonitorReauthorizationCases:
    def test_merges_email_and_repairs_multiple_remote_ids_with_one_oauth(self):
        self.remote.append({**self.remote[0], "id": 8})
        result = self.monitor._run_once()
        self.oauth.assert_called_once_with(42, trigger="sub2api_monitor", remote_account_ids=[7, 8], backend_identity="test-backend")
        repair = self.store.get_repair("test-backend", 42)
        self.assertEqual(repair["stage"], "reauth_wait")
        self.assertEqual(repair["remote_account_ids"], [7, 8])
        self.assertEqual(result["reauth_queued"], 1)
        self.refresh.assert_not_called()
        self.fetch.assert_called_once_with(group_ids=[3], expected_backend="test-backend")
        self.assertNotIn("monitor@example.test", json.dumps(result))


    def test_new_remote_errors_all_start_oauth_even_with_newer_local_credentials(self):
        for error in ("401 unauthorized", "HTTP 429 too many requests", "HTTP 503 upstream error",
                      "network connection timeout", "unexpected upstream state"):
            with self.subTest(error=error):
                self.store.save_repair("test-backend", 42, stage="idle", remote_account_ids=[], next_attempt_at=0)
                self.remote[0].update(error_message=error)
                self.remote[0]["credentials"]["access_token"] = "older-access"
                self.oauth.reset_mock()
                self.assertEqual(1, self.monitor._run_once()["reauth_queued"])
                self.oauth.assert_called_once()
        self.refresh.assert_not_called()
        self.sync.assert_not_called()


    def test_stale_scan_of_superseded_target_does_not_reauthorize_healthy_replacement(self):
        generation = self.monitor.jobs.credential_generation(self.content)
        self.store.save_repair(
            "test-backend", 42, stage="idle", remote_account_ids=[8],
            superseded_targets={"7": 8}, source_generation=generation,
            last_sync_generation=generation, last_code="sync_complete",
        )
        self.monitor._run_once()
        self.oauth.assert_not_called()
        self.refresh.assert_not_called()
        self.sync.assert_not_called()
        repair = self.store.get_repair("test-backend", 42)
        self.assertEqual([8], repair["remote_account_ids"])
        self.assertEqual(generation, repair["last_sync_generation"])
        self.assertEqual("idle", repair["stage"])


    def test_waiting_manual_oauth_failure_retries_only_after_real_scan_and_cooldown(self):
        self.store.save_repair("test-backend", 42, stage="waiting_manual", run_id=21, remote_account_ids=[7],
            source_generation="old-generation", next_attempt_at=1200, last_code="repair_failed")
        self.run.return_value = {"id": 21, "status": "failed", "result_summary": {"error_code": "inbound_code_timeout"}}
        self.monitor._run_once(continuation_only=True)
        self.oauth.assert_not_called()
        self.assertEqual(1, self.monitor._run_once()["reasons"]["cooldown"])
        with patch.object(self.monitor, "_now", return_value=1400):
            self.monitor._run_once()
        self.oauth.assert_called_once()
        self.sync.assert_not_called()
        self.refresh.assert_not_called()


    def test_waiting_manual_unknown_refresh_can_use_oauth_after_real_error_scan(self):
        self.store.save_repair("test-backend", 42, stage="waiting_manual", run_id=11, remote_account_ids=[7],
            source_generation="old-generation", next_attempt_at=0, last_code="needs_reconciliation")
        self.run.return_value = {"id": 11, "status": "request_unknown", "result_summary": {"error_code": "request_unknown"}}
        self.monitor._run_once()
        self.oauth.assert_called_once()
        self.refresh.assert_not_called()


    def test_cancelled_runs_never_restart_even_after_credential_generation_changes(self):
        for status in ("cancelled", "stopped", "terminated"):
            with self.subTest(status=status):
                self.store.save_repair("test-backend", 42, stage="waiting_manual", run_id=21, remote_account_ids=[7],
                    source_generation="old-generation", next_attempt_at=0, last_code="")
                self.run.return_value = {"id": 21, "status": status}
                self.assertEqual(1, self.monitor._run_once()["reasons"]["repair_cancelled"])
                self.assertEqual("waiting_manual", self.store.get_repair("test-backend", 42)["stage"])
        self.oauth.assert_not_called()
        self.refresh.assert_not_called()
        self.sync.assert_not_called()


    def test_pending_user_cancellation_precedes_new_credential_sync(self):
        for run in ({"id": 21, "status": "cancelling"}, {"id": 21, "status": "stopping"},
                    {"id": 21, "status": "running", "cancel_requested_at": "2026-11-14T23:00:00Z"}):
            with self.subTest(status=run["status"], requested=bool(run.get("cancel_requested_at"))):
                self.store.save_repair("test-backend", 42, stage="reauth_wait", run_id=21, remote_account_ids=[7],
                    source_generation="old-generation", next_attempt_at=0, last_code="")
                self.run.return_value = run
                self.assertEqual(1, self.monitor._run_once(continuation_only=True)["reasons"]["repair_cancelled"])
        self.oauth.assert_not_called()
        self.refresh.assert_not_called()
        self.sync.assert_not_called()


    def test_explicit_remote_deactivation_precedes_network_error_classification(self):
        self.remote[0]["error_message"] = "HTTP 503 network timeout: account_deactivated"
        self.assertEqual(1, self.monitor._run_once()["reasons"]["remote_account_deactivated"])
        self.oauth.assert_not_called()


    def test_cancelled_sync_job_does_not_restart_oauth_on_next_error_scan(self):
        self.store.save_repair("test-backend", 42, stage="sync_wait", remote_account_ids=[7],
            source_generation=self.monitor.jobs.credential_generation(self.content))
        self.sync.return_value = {"accepted": True, "items": [{"status": "cancelled", "error_code": "sub2api_sync_cancelled"}]}
        self.monitor._run_once(continuation_only=True)
        self.sync.reset_mock()
        with patch.object(self.monitor, "_now", return_value=1400):
            self.monitor._run_once()
        self.oauth.assert_not_called()
        self.refresh.assert_not_called()
        self.sync.assert_not_called()


    def test_busy_and_persisted_cooldown_do_not_submit(self):
        self.active.return_value = {"id": 99, "status": "running"}
        self.assertEqual(self.monitor._run_once()["reasons"]["account_busy"], 1)
        self.active.return_value = None
        self.store.save_repair("test-backend", 42, stage="cooldown", next_attempt_at=1200)
        self.assertEqual(self.monitor._run_once()["reasons"]["cooldown"], 1)
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()


    def test_restart_keeps_refresh_wait_then_syncs_new_generation_to_original_ids(self):
        self.seed_refresh_wait()
        self.monitor = importlib.reload(self.monitor)
        self.assertEqual(self.monitor._run_once()["reasons"]["repair_in_progress"], 1)
        self.refresh.assert_not_called()
        self.content["access_token"] = "renewed-access"
        self.remote = []
        result = self.monitor._run_once()
        self.sync.assert_called_once_with("monitor.json", remote_account_ids=[7], trigger="sub2api_monitor", expected_backend="test-backend")
        self.assertEqual(result["sync_queued"], 1)
        self.assertEqual(self.store.get_repair("test-backend", 42)["stage"], "sync_wait")


    def test_failed_sync_is_retried_before_scan_and_never_relogs(self):
        self.store.save_repair("test-backend", 42, stage="sync_wait", remote_account_ids=[7],
            source_generation=self.monitor.jobs.credential_generation(self.content))
        self.monitor._run_once()
        self.sync.return_value = {"accepted": True, "pending": True, "items": [{"status": "failed"}]}
        self.monitor._run_once()
        self.assertEqual(self.drain.call_count, 2)
        self.assertEqual(self.store.get_repair("test-backend", 42)["stage"], "sync_wait")
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()


    def test_deactivated_account_never_refreshes(self):
        self.account["account_status"] = "deactivated"
        self.assertEqual(self.monitor._run_once()["reasons"]["account_deactivated"], 1)
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()


    def test_archived_account_with_active_codex_credential_still_reauthorizes(self):
        self.account["archived"] = True
        result = self.monitor._run_once()
        self.assertEqual(1, result["reauth_queued"])
        self.assertNotIn("account_archived", result["reasons"])
        self.assertEqual("reauth_wait", self.store.get_repair("test-backend", 42)["stage"])


    def test_archived_account_with_newer_credential_also_reauthorizes(self):
        self.account["archived"] = True
        self.remote[0]["credentials"]["access_token"] = "older-access"
        result = self.monitor._run_once()
        self.assertEqual(1, result["reauth_queued"])
        self.assertEqual("reauth_wait", self.store.get_repair("test-backend", 42)["stage"])
        self.refresh.assert_not_called()


    def test_archived_codex_credential_is_classified_without_submitting_repairs(self):
        self.credential["archived"] = True
        result = self.monitor._run_once()
        self.assertEqual(1, result["reasons"]["codex_credential_archived"])
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()
        self.sync.assert_not_called()


    def test_missing_codex_credential_remains_distinct_from_archived(self):
        self.credential["email"] = "another@example.test"
        result = self.monitor._run_once()
        self.assertEqual(1, result["reasons"]["local_credential_missing"])
        self.refresh.assert_not_called()


    def test_explicit_refresh_reauth_reuses_existing_oauth_entry(self):
        self.refresh.return_value = {"accepted": False, "error_code": "reauth_required"}
        self.monitor._run_once()
        self.oauth.assert_called_once_with(42, trigger="sub2api_monitor", remote_account_ids=[7], backend_identity="test-backend")
        self.assertEqual(self.store.get_repair("test-backend", 42)["stage"], "reauth_wait")
        self.monitor._run_once()
        self.oauth.assert_called_once()


    def test_completed_refresh_reauth_failure_advances_once_after_restart(self):
        self.seed_refresh_wait()
        self.run.return_value = {"id": 11, "status": "failed", "result_summary": {"error_code": "reauth_required"}}
        self.monitor._run_once()
        self.oauth.assert_called_once()
        self.assertEqual(self.store.get_repair("test-backend", 42)["run_id"], 21)
