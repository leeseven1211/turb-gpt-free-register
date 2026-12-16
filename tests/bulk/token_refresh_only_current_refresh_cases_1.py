"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from unittest.mock import patch
from core.accounts.liveness import service as live_service
from core.bulk_operations import catalog, results


class TokenRefreshResultTestsPart1:
    def evidence(self):
        return {"run": {"status": "success", "data": {"force_refresh": True,
            "remote_intent": {"action": "token_refresh", "receipt_state": "confirmed"}},
            "result_summary": {"ok": True, "status": "live", "validation_method": "authenticated_session",
                "token_refresh_driver": "protocol_v2", "protocol_version": "v2", "token_expired": False}}}

    def test_only_current_refresh_confirmed_receipt_counts_success(self):
        value = results.project_one(self.evidence(), operation_key="token_refresh")
        self.assertEqual(value["state"], "success")
        self.assertEqual(value["result"]["refresh_outcome"], "success")
        self.assertEqual(value["contribution"]["dimensions"], {"account.token_refresh.confirmed": 1})

    def test_success_without_refresh_or_confirmed_writeback_is_failed(self):
        variants = [{"force_refresh": False}, {"force_refresh": None},
                    {"remote_intent": {"action": "other_action", "receipt_state": "confirmed"}},
                    {"remote_intent": {"action": "token_refresh", "receipt_state": "local_commit_required"}}]
        for change in variants:
            with self.subTest(change=change):
                evidence = self.evidence()
                evidence["run"]["data"].update(change)
                value = results.project_one(evidence, operation_key="token_refresh")
                self.assertEqual(value["state"], "failed")
                self.assertEqual(value["reason"]["code"], "refresh_confirmation_missing")
                self.assertNotIn("account.token_refresh.confirmed", value["contribution"]["dimensions"])
        for change in ({"ok": False}, {"validation_method": "access_token"}, {"reconcile_required": True}, {"manual_reconcile": True}):
            with self.subTest(change=change):
                evidence = self.evidence()
                evidence["run"]["result_summary"].update(change)
                self.assertEqual(results.project_one(evidence, operation_key="token_refresh")["state"], "failed")

    def test_pending_failure_cancel_and_unknown_do_not_reuse_cached_success(self):
        for status, outcome, dimensions in (("queued", "pending", {}), ("running", "pending", {}),
                ("cancelled", "not_executed", {}), ("not_executed", "not_executed", {}),
                ("failed", "failed", {"account.token_refresh.failed": 1}),
                ("request_unknown", "failed", {"account.token_refresh.failed": 1})):
            with self.subTest(status=status):
                evidence = self.evidence()
                evidence["run"]["status"] = status
                evidence["run"]["result_summary"]["access_token"] = "private-test-token"
                value = results.project_one(evidence, operation_key="token_refresh")
                self.assertEqual(value["result"]["refresh_outcome"], outcome)
                self.assertEqual(value["contribution"]["dimensions"], dimensions)
                self.assertNotIn("private-test-token", str(value))

    def test_catalog_freezes_live_settings_and_checks_local_availability(self):
        captured = {"revision": 71, "values": {"ACCOUNT_AT_REFRESH_DRIVER": "protocol",
            "OPENAI_PROTOCOL_VERSION": "v2", "ACCOUNT_AT_REFRESH_COUNTRY": "JP", "ACCOUNT_REFRESH_AT_PROXY_MODE": "pool",
            "ACCOUNT_AT_REFRESH_NETWORK_RETRIES": 2, "LIVE_CHECK_ROXY_FALLBACK_ENABLED": False,
            "EMAIL_BUTLER_API_KEY": "private-key"}}
        with patch("config.schema.non_sensitive_snapshot", return_value=captured), \
                patch.object(live_service, "deployment_unavailable", return_value=None) as deployment, \
                patch("core.proxy.account_routes.proxy_configuration_status", return_value={"ok": True}) as proxy:
            settings = catalog.capture_settings("token_refresh")
        self.assertEqual(settings["config_revision"], "71")
        self.assertEqual(settings["config_snapshot"]["refresh_driver"], "protocol")
        self.assertNotIn("refresh_protocol_version", settings["config_snapshot"])
        self.assertEqual(settings["config_snapshot"]["refresh_at_country"], "JP")
        self.assertNotIn("private-key", str(settings))
        self.assertTrue(deployment.call_args.kwargs["force_refresh"])
        proxy.assert_called_once_with("token-refresh")
        with patch.object(live_service, "deployment_unavailable", return_value=None), \
                patch("core.proxy.account_routes.proxy_configuration_status", return_value={"ok": False, "reason": "test proxy missing"}):
            self.assertFalse(catalog.capture_settings("token_refresh")["availability"]["available"])
        with patch.object(catalog, "capture_settings", return_value=settings):
            operation = next(value for value in catalog.catalog()["operations"] if value["key"] == "token_refresh")
        self.assertEqual(operation["label"], "刷新 AT")
        self.assertEqual(operation["result_panel"], "token_refresh")
