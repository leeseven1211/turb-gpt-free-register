"""Sub2ApiMonitorTests：continuation 场景，沿用原测试类收集与夹具。"""
import importlib
import json
from unittest.mock import Mock, patch


class Sub2ApiMonitorContinuationCases:
    def test_continuation_advances_refresh_failure_before_hourly_scan_is_due(self):
        self.seed_refresh_wait()
        self.run.return_value = {"id": 11, "status": "failed", "result_summary": {"error_code": "reauth_required"}}
        self.fetch.reset_mock()
        with patch.object(self.monitor._cfg, "SUB2API_MONITOR_INTERVAL_SECONDS", 3600):
            self.monitor.scheduler_state.mark_ran("sub2api_monitor")
            before = self.monitor.scheduler_state.last_run_at("sub2api_monitor")
            result = self.monitor._run_once(continuation_only=True)
            self.assertGreater(self.monitor.scheduler_state.seconds_until_due("sub2api_monitor", 3600), 3500)
            self.assertEqual(before, self.monitor.scheduler_state.last_run_at("sub2api_monitor"))
        self.assertEqual(1, result["reauth_queued"])
        self.fetch.assert_not_called()
        self.oauth.assert_called_once_with(42, trigger="sub2api_monitor", remote_account_ids=[7], backend_identity="test-backend")


    def test_continuation_syncs_new_generation_to_original_targets_without_rescan(self):
        self.remote.append({**self.remote[0], "id": 8})
        self.seed_refresh_wait(targets=[7, 8])
        self.content["access_token"] = "fresh-access"
        self.run.return_value = {"id": 11, "status": "success"}
        self.fetch.reset_mock()
        self.monitor = importlib.reload(self.monitor)
        self.monitor._run_once(continuation_only=True)
        self.fetch.assert_not_called()
        self.sync.assert_called_once_with("monitor.json", remote_account_ids=[7, 8], trigger="sub2api_monitor", expected_backend="test-backend")
        self.refresh.assert_not_called()


    def test_continuation_does_not_dispatch_again_while_refresh_run_is_active(self):
        self.seed_refresh_wait()
        self.fetch.reset_mock()
        for _ in range(2):
            self.assertEqual(1, self.monitor._run_once(continuation_only=True)["reasons"]["repair_in_progress"])
        self.fetch.assert_not_called()
        self.refresh.assert_not_called()
        self.oauth.assert_not_called()
        self.sync.assert_not_called()


    def test_continuation_ignores_cooldown_and_waiting_manual_repairs(self):
        self.store.save_repair("test-backend", 42, stage="waiting_manual", remote_account_ids=[7], source_generation="old")
        result = self.monitor._run_once(continuation_only=True)
        self.assertEqual(0, result["processed"])
        self.fetch.assert_not_called()
        self.sync.assert_not_called()
        self.refresh.assert_not_called()


    def test_legacy_continuation_permanent_block_is_persisted(self):
        self.seed_refresh_wait()
        for code in ("account_deactivated", "codex_credential_archived", "local_credential_missing"):
            with self.subTest(code=code):
                self.store.save_repair("test-backend", 42, stage="refresh_wait", remote_account_ids=[7], run_id=11)
                self.account.pop("account_status", None)
                self.credential.update(archived=False, email=self.account["email"])
                if code == "account_deactivated":
                    self.account["account_status"] = "deactivated"
                elif code == "codex_credential_archived":
                    self.credential["archived"] = True
                else:
                    self.credential["email"] = "missing@example.test"
                self.monitor._run_once(continuation_only=True)
                state = self.store.get_repair("test-backend", 42)
                self.assertEqual(("waiting_manual", code), (state["stage"], state["last_code"]))


    def test_restart_starts_only_configured_scan_scheduler_without_progress_polling(self):
        self.seed_refresh_wait()
        self.monitor.scheduler_state.mark_ran("sub2api_monitor")
        before = self.monitor.scheduler_state.last_run_at("sub2api_monitor")
        self.run.return_value = {"id": 11, "status": "failed", "result_summary": {"error_code": "reauth_required"}}
        self.monitor = importlib.reload(self.monitor)
        threads = []
        def thread_factory(**kwargs):
            thread = Mock()
            thread.is_alive.return_value = True
            thread.options = kwargs
            threads.append(thread)
            return thread
        with patch.object(self.monitor._cfg, "SUB2API_MONITOR_INTERVAL_SECONDS", 3600), patch(
            "core.runtime.periodic.threading.Thread", side_effect=thread_factory
        ), patch.object(self.monitor.task_gateway, "submit_durable_operation") as submit, patch.object(
            self.monitor.scheduler_state, "run_periodic"
        ) as run_periodic:
            self.assertTrue(self.monitor.start_periodic_monitor())
            self.assertFalse(self.monitor.start_periodic_monitor())
            self.assertEqual(1, len(threads))
            self.assertEqual("sub2api-monitor", threads[0].options["name"])
            threads[0].options["target"]()
            options = run_periodic.call_args.kwargs
            self.assertEqual("sub2api_monitor", options["task"])
            self.assertEqual(3600, options["interval_seconds"]())
            self.assertIs(options["stop"], self.monitor._SCHEDULER.stop_event)
            self.assertIs(options["lifecycle"], self.monitor._SCHEDULER)
            self.assertIs(options["work"], self.monitor.run_once)
            submit.assert_not_called()
            threads[0].is_alive.return_value = False
            self.assertTrue(self.monitor.stop_periodic_monitor())
            self.assertTrue(self.monitor._SCHEDULER.stop_event.is_set())
        self.oauth.assert_not_called()
        self.fetch.assert_not_called()
        self.assertEqual(before, self.monitor.scheduler_state.last_run_at("sub2api_monitor"))


    def test_temporary_credential_read_failure_keeps_continuation_retryable(self):
        self.seed_refresh_wait()
        self.run.return_value = {"id": 11, "status": "failed", "result_summary": {"error_code": "reauth_required"}}
        with patch.object(self.monitor.db, "read_codex_credential", side_effect=RuntimeError("模拟临时存储读取失败")):
            result = self.monitor._run_once(continuation_only=True)
        self.assertEqual(1, result["reasons"]["local_credential_unreadable"])
        self.assertEqual("refresh_wait", self.store.get_repair("test-backend", 42)["stage"])
        self.monitor._run_once(continuation_only=True)
        self.oauth.assert_called_once()


    def test_disabled_manual_continuation_survives_temporary_credential_read_failure(self):
        self.seed_refresh_wait(manual_requested=True)
        self.run.return_value = {"id": 11, "status": "failed", "result_summary": {"error_code": "reauth_required"}}
        with patch.object(self.monitor._cfg, "SUB2API_MONITOR_ENABLED", False):
            with patch.object(self.monitor.db, "read_codex_credential", side_effect=RuntimeError("模拟临时存储读取失败")):
                self.monitor._run_once(continuation_only=True)
            state = self.store.get_repair("test-backend", 42)
            self.assertTrue(state["manual_requested"])
            self.monitor._run_once(continuation_only=True)
        self.oauth.assert_called_once()


    def test_missing_automatic_login_material_has_retryable_reason(self):
        self.account["extra_json"] = {}
        self.refresh.return_value = {"accepted": False, "error_code": "reauth_required"}
        self.monitor._run_once()
        self.oauth.assert_not_called()
        self.assertEqual(self.store.get_repair("test-backend", 42)["last_code"], "automatic_login_material_missing")
        self.assertGreater(self.store.get_repair("test-backend", 42)["next_attempt_at"], 1000)


    def test_unrecognized_error_starts_oauth_once_while_repair_is_active(self):
        self.remote[0]["error_message"] = "unexpected upstream state"
        self.sync.return_value = {"accepted": True, "pending": False, "items": [{"status": "success"}]}
        self.assertEqual(1, self.monitor._run_once()["reauth_queued"])
        with patch("core.integrations.sub2api.monitor._now", return_value=1400):
            self.monitor._run_once()
        self.sync.assert_not_called()
        self.refresh.assert_not_called()
        self.oauth.assert_called_once()


    def test_disabled_monitor_still_drains_failed_uploads_and_status_is_safe(self):
        with patch.object(self.monitor._cfg, "SUB2API_MONITOR_ENABLED", False):
            result = self.monitor._run_once()
        self.drain.assert_called_once()
        self.fetch.assert_not_called()
        self.assertFalse(result["enabled"])
        self.assertEqual([3], result["group_ids"])
        self.assertNotIn("monitor@example.test", json.dumps(self.monitor.status()))


    def test_missing_remote_id_never_uses_a_general_upload(self):
        self.remote[0].pop("id")
        result = self.monitor._run_once()
        self.assertEqual(result["reasons"].get("remote_account_id_missing"), 1)
        self.sync.assert_not_called()
        self.refresh.assert_not_called()


    def test_known_enabled_mfa_without_saved_secret_cannot_start_automatic_oauth(self):
        self.account["twofa_status"] = "success"
        self.refresh.return_value = {"accepted": False, "error_code": "reauth_required"}
        self.monitor._run_once()
        self.oauth.assert_not_called()
        self.assertEqual(self.store.get_repair("test-backend", 42)["last_code"], "automatic_login_material_missing")


    def test_cooldown_account_does_not_starve_another_account_at_cycle_limit(self):
        second = {"id": 43, "email": "other@example.test", "extra_json": {"account_password": "saved-password"}}
        self.remote.append({"id": 9, "credentials": {**self.remote[0]["credentials"], "email": second["email"]},
                            "error_message": "401 unauthorized"})
        self.credential["email"] = second["email"]
        self.content["email"] = second["email"]
        self.patch("db.get_account_by_email", side_effect=lambda email: self.account if email == self.account["email"] else second)
        self.store.save_repair("test-backend", 42, stage="cooldown", next_attempt_at=1500)
        with patch.object(self.monitor._cfg, "SUB2API_MONITOR_MAX_PER_CYCLE", 1):
            self.monitor._run_once()
        self.oauth.assert_called_once()


    def test_comma_separated_group_filter_is_parsed_before_remote_scan(self):
        with patch.object(self.monitor._cfg, "SUB2API_MONITOR_GROUP_IDS", "2,5"):
            result = self.monitor._run_once()
        self.fetch.assert_called_once_with(group_ids=[2, 5], expected_backend="test-backend")
        self.assertEqual([2, 5], result["group_ids"])
        self.assertEqual([3], self.monitor.status()["group_ids"])


    def test_empty_scan_scope_does_not_fall_back_to_upload_group_configuration(self):
        with patch.object(self.monitor._cfg, "SUB2API_MONITOR_GROUP_IDS", ""):
            result = self.monitor._run_once()
        self.fetch.assert_called_once_with(group_ids=[], expected_backend="test-backend")
        self.assertEqual([], result["group_ids"])


    def test_new_scan_drops_historical_targets_from_finished_repair(self):
        self.store.save_repair("test-backend", 42, stage="cooldown", remote_account_ids=[99], next_attempt_at=0)
        self.remote[0]["credentials"]["access_token"] = "older-access"
        self.monitor._run_once()
        self.oauth.assert_called_once_with(42, remote_account_ids=[7], trigger="sub2api_monitor", backend_identity="test-backend")
        self.assertEqual([7], self.store.get_repair("test-backend", 42)["remote_account_ids"])
