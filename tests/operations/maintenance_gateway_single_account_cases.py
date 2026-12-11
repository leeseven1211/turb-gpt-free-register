"""单账号维护任务的配置快照、网关执行和业务写回用例。"""
from __future__ import annotations

from unittest.mock import patch
from core import db
from core.accounts.deactivation import mail_scan as deactivation_mail_service
from core.accounts.deactivation import reporting
from core.accounts.deactivation import single_scan
from core.accounts.deactivation import settings as mail_settings
from core.accounts.liveness import service as live_check_service
from core.accounts.plans import service as plan_check_service
from core.storage.operations import store as operation
from tests.operations.maintenance_gateway_support import _ConfigSnapshot, _Route


class SingleAccountGatewayCases:
    def test_native_submissions_capture_canonical_revision_without_secrets(self):
        live_id = self._account("snapshot-live@example.test")
        plan_id = self._account("snapshot-plan@example.test")
        mail_id = self._account("snapshot-mail@example.test", email_source="cloudflare")

        with (
            patch.object(live_check_service, "_captured_proxy_source", return_value="direct"),
            patch.object(live_check_service, "resolve_driver", return_value="protocol_current"),
        ):
            live = live_check_service.enqueue_account_live_check(
                account_id=live_id,
                email="snapshot-live@example.test",
            )
        with patch.object(plan_check_service, "_captured_proxy_source", return_value="direct"):
            plan = plan_check_service.enqueue_account_plan_check(
                account_id=plan_id,
                email="snapshot-plan@example.test",
                access_token="synthetic-access-token",
                trigger="manual",
            )
        with patch.object(mail_settings, "_LOOKBACK_DAYS", 123):
            mail = deactivation_mail_service.enqueue(mail_id, trigger="manual")
        self.assertTrue(all(item.get("accepted") for item in (live, plan, mail)))
        for item in (live, plan, mail):
            run = operation.get_run(item["run_id"])
            snapshot = run["data"].get("config_snapshot")
            self.assertIsInstance(snapshot, dict)
            self.assertIn("config_snapshot_revision", snapshot)
            self.assertNotIn("access_token", run["data"])
            self.assertNotIn("cdk", run["data"])
            self.assertNotIn("EMAIL_BUTLER_API_KEY", snapshot)
            self.assertNotIn("ICLOUD_HME_API_TOKEN", snapshot)
            self.assertNotIn("PLAN_CHECK_PROXY", snapshot)

    def test_plan_handler_consumes_captured_config_after_global_mutation(self):
        account_id = self._account("snapshot-plan-execute@example.test")
        snapshot = _ConfigSnapshot({
            "PLAN_CHECK_TIMEOUT": 7.0,
            "PLAN_CHECK_MAX_ATTEMPTS": 1,
            "PLAN_CHECK_RETRY_DELAY": 0.0,
            "PLAN_CHECK_REGISTRATION_RECHECK_DELAY": 0.0,
            "PLAN_CHECK_MIN_INTERVAL": 0.0,
            "PLAN_CHECK_JITTER": 0.0,
            "ACCOUNT_PLAN_CHECK_PROXY_MODE": "direct",
            "ACCOUNT_PLAN_CHECK_DRIVER": "protocol",
        }, revision=701)
        with (
            patch.object(plan_check_service, "get_config_snapshot", return_value=snapshot),
            patch.object(plan_check_service, "_captured_proxy_source", return_value="direct"),
        ):
            submitted = plan_check_service.enqueue_account_plan_check(
                account_id=account_id,
                email="snapshot-plan-execute@example.test",
                access_token="enqueue-token-must-not-be-used",
                trigger="manual",
            )

        seen: dict[str, object] = {}

        def check_plan(_token, **kwargs):
            seen.update(kwargs)
            return {
                "ok": True,
                "http_status": 200,
                "current_plan_type": "free",
                "plus_trial_eligible": False,
            }

        with (
            patch.object(plan_check_service.proxy_cfg, "PLAN_CHECK_TIMEOUT", 99.0),
            patch.object(plan_check_service.proxy_cfg, "PLAN_CHECK_MAX_ATTEMPTS", 4),
            patch.object(plan_check_service.proxy_cfg, "PLAN_CHECK_RETRY_DELAY", 22.0),
            patch.object(plan_check_service.proxy_cfg, "PLAN_CHECK_MIN_INTERVAL", 22.0),
            patch.object(plan_check_service.proxy_cfg, "PLAN_CHECK_JITTER", 22.0),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=_Route()) as acquire,
            patch.object(plan_check_service, "check_account_plan", side_effect=check_plan),
        ):
            result = self._run_native("plan_check", submitted["run_id"])

        self.assertEqual("success", result["status"])
        self.assertEqual(7.0, seen["timeout"])
        self.assertEqual(1, seen["max_attempts"])
        self.assertEqual(0.0, seen["retry_delay"])
        self.assertEqual("pool", acquire.call_args.kwargs["source"])
        self.assertEqual(701, operation.get_run(submitted["run_id"])["data"]["config_snapshot"]["config_snapshot_revision"])

    def test_deactivation_handler_uses_submission_lookback_after_global_mutation(self):
        account_id = self._account("snapshot-mail-execute@example.test", email_source="cloudflare")
        snapshot = _ConfigSnapshot({}, revision=703)
        with (
            patch.object(mail_settings, "get_config_snapshot", return_value=snapshot),
            patch.object(mail_settings, "_LOOKBACK_DAYS", 123),
        ):
            submitted = deactivation_mail_service.enqueue(account_id, trigger="manual")

        with (
            patch.object(mail_settings, "_LOOKBACK_DAYS", 1),
            patch.object(single_scan, "scan_cloudflare_deactivation", return_value={
                "ok": True,
                "detected": False,
                "checked_at": "2026-09-14T12:00:00Z",
                "confidence": "none",
            }) as scan,
        ):
            result = self._run_native("deactivation_mail", submitted["run_id"])

        self.assertEqual("success", result["status"])
        self.assertEqual(123, scan.call_args.kwargs["lookback_days"])
        self.assertEqual(703, operation.get_run(submitted["run_id"])["data"]["config_snapshot"]["config_snapshot_revision"])

    def test_live_enqueue_claims_native_run_and_writes_account_without_legacy_reporter(self):
        account_id = self._account("live-maintenance@example.test")
        route = _Route()
        with (
            patch.object(live_check_service, "_append_log"),
            patch.object(live_check_service, "resolve_driver", return_value="api"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(live_check_service, "run_probe", return_value={
                "ok": True,
                "http_status": 200,
                "current_plan_type": "free",
                "live_check_driver": "api",
            }),
            patch.object(live_check_service.account_task_store, "create_task", side_effect=AssertionError("legacy task")),
            patch.object(live_check_service, "TaskReporter", side_effect=AssertionError("legacy reporter")),
        ):
            submitted = live_check_service.enqueue_account_live_check(
                account_id=account_id,
                email="live-maintenance@example.test",
                trigger="manual",
            )

            self.assertTrue(submitted["accepted"])
            self.assertFalse(submitted["busy"])
            run = operation.get_run(submitted["run_id"])
            self.assertEqual("queued", run["status"])
            self.assertEqual("native_operations", run["source_system"])
            self.assertNotIn("access_token", run["data"])

            result = self._run_native("live_check", submitted["run_id"])

        self.assertEqual("success", result["status"])
        run = operation.get_run(submitted["run_id"])
        self.assertEqual("success", run["status"])
        account = db.get_account(account_id)
        self.assertEqual("live", account["live_check_status"])
        self.assertTrue(account["live_check_ok"])

    def test_plan_native_handler_reads_latest_token_and_persists_terminal_business_state(self):
        account_id = self._account("plan-maintenance@example.test")
        route = _Route()
        with (
            patch.object(plan_check_service, "get_config_snapshot", return_value=_ConfigSnapshot({
                "PLAN_CHECK_COUNTRIES": [], "ACCOUNT_PLAN_CHECK_PROXY_MODE": "direct",
            }, revision=702)),
            patch.object(plan_check_service, "_query_account_plan", return_value={
                "ok": True,
                "http_status": 200,
                "current_plan_type": "free",
                "plus_trial_eligible": False,
            }),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch.object(plan_check_service.account_task_store, "create_task", side_effect=AssertionError("legacy task")),
            patch.object(plan_check_service, "TaskReporter", side_effect=AssertionError("legacy reporter")),
        ):
            submitted = plan_check_service.enqueue_account_plan_check(
                account_id=account_id,
                email="plan-maintenance@example.test",
                access_token="enqueue-snapshot-must-not-be-used",
                trigger="manual",
            )
            self.assertTrue(submitted["accepted"])
            self.assertFalse(submitted["busy"])
            result = self._run_native("plan_check", submitted["run_id"])

        self.assertEqual("success", result["status"])
        self.assertEqual("success", operation.get_run(submitted["run_id"])["status"])
        account = db.get_account(account_id)
        self.assertEqual("success", account["plan_check_status"])
        self.assertTrue(account["plan_check_ok"])

    def test_deactivation_native_handler_scans_mailbox_and_never_uses_hme_consumer(self):
        account_id = self._account(
            "mail-maintenance@example.test",
            email_source="cloudflare",
        )
        with (
            patch.object(single_scan, "scan_cloudflare_deactivation", return_value={
                "detected": False,
                "checked_at": "2026-09-14T12:00:00+00:00",
                "confidence": "none",
            }),
            patch.object(deactivation_mail_service.account_task_store, "create_task", side_effect=AssertionError("legacy task")),
            patch.object(reporting, "TaskReporter", side_effect=AssertionError("legacy reporter")),
        ):
            submitted = deactivation_mail_service.enqueue(account_id, trigger="manual")
            self.assertTrue(submitted["accepted"])
            self.assertFalse(submitted.get("busy", False))
            result = self._run_native("deactivation_mail", submitted["run_id"])

        self.assertEqual("success", result["status"])
        self.assertEqual("success", operation.get_run(submitted["run_id"])["status"])
        self.assertEqual("success", db.get_account(account_id)["deactivation_mail_scan_status"])
