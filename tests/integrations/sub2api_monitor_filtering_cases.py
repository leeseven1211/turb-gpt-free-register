"""ManualSub2ApiContinuationTests：filtering 场景，沿用原测试类收集与夹具。"""
import importlib
from unittest.mock import patch
from core.operations import task_gateway
from core.storage import codex
from core.storage.operations import store as operation
from tests.storage_support import integration_private_facts


class Sub2ApiMonitorFilteringCases:
    def test_manual_refresh_chain_finishes_multiple_targets_without_enabling_new_scans(self):
        self.seed_legacy_refresh_wait()
        repair = self.store.get_repair("manual-backend", self.account_id)
        self.assertTrue(repair.get("manual_requested"))
        self.assertFalse(self.monitor._periodic_enabled())
        self.content["access_token"] = "refreshed-access"
        codex.save_codex_credential_record(self.filename, self.content)
        operation.finish_run(repair["run_id"], status="success")
        self.monitor = importlib.reload(self.monitor)
        continued = self.monitor._run_once()
        self.assertTrue(self.store.list_jobs(filename=self.filename), continued)
        with patch.object(self.monitor.jobs.client, "update_and_enable_configured_account", side_effect=lambda auth, remote_id, **kw: {
            "uploaded": True, "enabled": True, "sub2api_account_id": remote_id,
        }) as update:
            for _ in range(4):
                for job in self.store.list_jobs(filename=self.filename):
                    if job["status"] == "queued":
                        self.execute(job["run_id"])
                self.monitor._run_once()
        self.assertEqual({71, 72}, {call.args[1] for call in update.call_args_list})
        self.assertEqual(["success", "success"], [row["status"] for row in self.store.list_jobs(filename=self.filename)])
        self.assertFalse(self.store.get_repair("manual-backend", self.account_id).get("manual_requested"))
        self.assertFalse(self.monitor._periodic_enabled())
        self.monitor._run_once()
        self.scan.assert_not_called()
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()


    def test_durable_continuation_uses_saved_mode_without_new_remote_scan(self):
        self.seed_legacy_refresh_wait()
        repair = self.store.get_repair("manual-backend", self.account_id)
        self.content["access_token"] = "refreshed-access"
        codex.save_codex_credential_record(self.filename, self.content)
        operation.finish_run(repair["run_id"], status="success")
        queued = self.monitor.run_once(continuation_only=True)
        run = integration_private_facts.operations_store_get_run(queued["run_id"])
        self.assertTrue(run["data"]["continuation_only"])
        result = task_gateway._execute_operation_handler("sub2api_scan", queued["run_id"])
        self.assertTrue(result["ok"])
        self.assertEqual({71, 72}, {row["remote_account_id"] for row in self.store.list_jobs(filename=self.filename)})
        self.scan.assert_not_called()
        self.assertFalse(self.monitor._periodic_enabled())


    def test_disabled_monitor_does_not_resume_unmarked_historical_repairs(self):
        self.store.save_repair("manual-backend", self.account_id, stage="refresh_wait", run_id=123,
            remote_account_ids=[71], source_generation="old-generation")
        self.assertFalse(self.monitor._periodic_enabled())
        self.monitor._run_once()
        self.scan.assert_not_called()
        self.refresh.assert_not_called()
        self.assertEqual([], self.store.list_jobs(filename=self.filename))


    def test_manual_chain_stops_at_unknown_refresh_result_without_new_scan(self):
        self.seed_legacy_refresh_wait()
        repair = self.store.get_repair("manual-backend", self.account_id)
        operation.finish_run(repair["run_id"], status="attention_required", result_summary={"error_code": "request_unknown"})
        self.monitor._run_once()
        final = self.store.get_repair("manual-backend", self.account_id)
        self.assertEqual("waiting_manual", final["stage"])
        self.assertFalse(final.get("manual_requested"))
        self.assertFalse(self.monitor._periodic_enabled())
        self.monitor._run_once()
        self.scan.assert_not_called()
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()


    def test_manual_reauth_chain_preserves_original_targets_without_new_cycle(self):
        self.refresh.side_effect = None
        self.refresh.return_value = {"accepted": False, "error_code": "reauth_required"}
        self.oauth.side_effect = lambda account_id, **kwargs: task_gateway.submit_durable_operation(
            task_type="codex_retry", account_id=account_id, email=self.email, dispatch=False)
        with patch.object(self.monitor, "_automatic_login_ready", return_value=True):
            self.monitor._run_once(force=True)
        repair = self.store.get_repair("manual-backend", self.account_id)
        self.assertEqual("reauth_wait", repair["stage"])
        self.assertTrue(repair["manual_requested"])
        self.content["access_token"] = "reauthorized-access"
        codex.save_codex_credential_record(self.filename, self.content)
        operation.finish_run(repair["run_id"], status="success")
        self.monitor._run_once()
        self.assertEqual({71, 72}, {job["remote_account_id"] for job in self.store.list_jobs(filename=self.filename)})
        self.oauth.assert_not_called()
        created = integration_private_facts.operations_store_get_run(repair["run_id"])
        self.assertEqual(created["data"]["sub2api_targets"],
                         {"backend_identity": "manual-backend", "remote_account_ids": [71, 72]})
        self.scan.assert_called_once()


    def test_manual_sync_failure_stops_continuation_without_enabling_retries(self):
        self.seed_legacy_refresh_wait()
        repair = self.store.get_repair("manual-backend", self.account_id)
        self.content["access_token"] = "refreshed-access"
        codex.save_codex_credential_record(self.filename, self.content)
        operation.finish_run(repair["run_id"], status="success")
        self.monitor._run_once()
        job = next(row for row in self.store.list_jobs(filename=self.filename) if row["status"] == "queued")
        with patch.object(self.monitor.jobs.client, "update_and_enable_configured_account", side_effect=
                          self.monitor.jobs.client.Sub2ApiSyncError("upload", "sub2api_timeout", "模拟超时")):
            self.execute(job["run_id"])
        self.monitor._run_once()
        final = self.store.get_repair("manual-backend", self.account_id)
        self.assertFalse(final["manual_requested"])
        self.assertEqual("waiting_manual", final["stage"])
        self.assertFalse(self.monitor._periodic_enabled())
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()
