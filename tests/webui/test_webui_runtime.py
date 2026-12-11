# -*- coding: utf-8 -*-
import logging
import unittest
from contextlib import ExitStack
from types import MappingProxyType
from unittest.mock import patch


from core.accounts import operation_settings
from webui import runtime
from tests.webui.webui_runtime_fixture import WebUIRuntimeFixture


class WebUIRuntimeTests(WebUIRuntimeFixture, unittest.TestCase):
    def test_start_runtime_recovers_and_starts_periodic_workers_once(self):
        with ExitStack() as stack:
            start_settlement = stack.enter_context(patch.object(runtime, "_start_legacy_settlement"))
            init_sales_storage = stack.enter_context(patch("core.sales.store.init"))
            start_sub2api_sync = stack.enter_context(patch("core.integrations.sub2api.jobs.start_periodic_sync"))
            start_sub2api_monitor = stack.enter_context(patch("core.integrations.sub2api.monitor.start_periodic_monitor"))
            init_c2a_storage = stack.enter_context(patch("core.storage.c2a.init"))
            register_c2a_monitor = stack.enter_context(patch("core.integrations.c2a.monitor.register_handler"))
            start_c2a_monitor = stack.enter_context(patch("core.integrations.c2a.monitor.start_periodic_monitor"))
            recover_jobs = stack.enter_context(
                patch.object(runtime.db, "recover_interrupted_registration_jobs", return_value=2)
            )
            recover_accounts = stack.enter_context(
                patch.object(runtime.account_task_store, "recover_interrupted", return_value=1)
            )
            init_operations = stack.enter_context(patch.object(runtime.operation_task_store, "init"))
            init_bulk = stack.enter_context(patch("core.storage.operations.bulk.init"))
            start_bulk = stack.enter_context(patch("core.bulk_operations.service.start_workers"))
            start_proxy_pool = stack.enter_context(patch("core.proxy.pool.start"))
            start_projection = stack.enter_context(
                patch.object(runtime.operation_task_store, "start_projection_worker")
            )
            recover_operations = stack.enter_context(
                patch.object(runtime.operation_task_store, "recover_interrupted_runtime_runs", return_value=3)
            )
            repair_compatibility = stack.enter_context(
                patch.object(runtime.operation_task_store, "repair_stale_compatibility_projections", return_value=2)
            )
            recovery_exclusions = stack.enter_context(
                patch.object(
                    runtime.operation_task_store,
                    "list_active_runtime_recovery_exclusions",
                    return_value={"account_ids": [], "source_ids": []},
                )
            )
            start_dispatcher = stack.enter_context(
                patch.object(runtime.account_task_store, "start_dispatcher")
            )
            register_handlers = stack.enter_context(patch.object(runtime, "_register_runtime_handlers"))
            register_sales_handler = stack.enter_context(patch("core.sales.runtime.register_handler"))
            start_sales_sync = stack.enter_context(patch("core.sales.runtime.start_periodic_sync"))
            cleanup_roxy = stack.enter_context(
                patch("core.browser.roxy.client.cleanup_orphaned_profiles", return_value={"found": 0})
            )
            start_sms = stack.enter_context(patch.object(runtime.sms_provider, "start_cancel_worker"))
            recover_plans = stack.enter_context(
                patch.object(runtime.db, "recover_interrupted_plan_checks", return_value=4)
            )
            recover_live = stack.enter_context(
                patch.object(runtime.db, "recover_interrupted_live_checks", return_value=6)
            )
            backfill_proxy = stack.enter_context(
                patch.object(runtime.db, "backfill_account_registration_proxy_context")
            )
            resume_codex = stack.enter_context(
                patch.object(runtime.codex_operation_service, "resume_queued", return_value=8)
            )
            set_dependency_handler = stack.enter_context(
                patch.object(runtime.account_task_store, "set_dependency_ready_handler")
            )
            start_dependency_dispatcher = stack.enter_context(
                patch.object(runtime.account_task_store, "start_dependency_dispatcher")
            )
            drain_dependencies = stack.enter_context(
                patch.object(runtime.account_task_store, "drain_ready_dependencies", return_value=0)
            )
            start_risk_scan = stack.enter_context(
                patch("core.accounts.deactivation.mail_scan.start_periodic_scanner")
            )
            start_at_refresh = stack.enter_context(
                patch("core.accounts.token_refresh.start_periodic_refresher")
            )
            start_codex_refresh = stack.enter_context(
                patch("core.codex.token_refresh_service.start_periodic_refresher")
            )
            start_auth_context_cleanup = stack.enter_context(
                patch("core.accounts.auth_context_cleanup.start_periodic_cleanup")
            )
            start_task_center_cleanup = stack.enter_context(
                patch("core.operations.retention.start_periodic_cleanup")
            )
            startup_order = []
            recover_plans.side_effect = lambda **_kwargs: startup_order.append("recover_plans") or 4
            recover_live.side_effect = lambda **_kwargs: startup_order.append("recover_live") or 6
            start_dispatcher.side_effect = lambda: startup_order.append("start_dispatcher")
            runtime_logger = logging.getLogger("test-webui-runtime")
            with self.assertNoLogs(runtime_logger, level=logging.ERROR):
                self.assertTrue(runtime.start_runtime(runtime_logger))
                self.assertFalse(runtime.start_runtime(runtime_logger))
            self.assertLess(startup_order.index("recover_plans"), startup_order.index("start_dispatcher"))
            self.assertLess(startup_order.index("recover_live"), startup_order.index("start_dispatcher"))
            # Managed execution owns the deferred maintenance worker.
            backfill_proxy.assert_not_called()

        for mock in (
            start_settlement,
            init_sales_storage,
            start_sub2api_sync,
            start_sub2api_monitor,
            init_c2a_storage,
            register_c2a_monitor,
            start_c2a_monitor,
            init_bulk,
            start_bulk,
            recover_jobs,
            recover_accounts,
            start_projection,
            recover_operations,
            repair_compatibility,
            start_dispatcher,
            register_handlers,
            register_sales_handler,
            start_sales_sync,
            cleanup_roxy,
            start_sms,
            recover_plans,
            recover_live,
            resume_codex,
            set_dependency_handler,
            start_dependency_dispatcher,
            drain_dependencies,
            start_risk_scan,
            start_at_refresh,
            start_codex_refresh,
            start_auth_context_cleanup,
            start_task_center_cleanup,
        ):
            self.assertEqual(1, mock.call_count, getattr(mock, "_mock_name", "mock"))
        self.assertEqual(4, recovery_exclusions.call_count)
        self.assertTrue(any(
            set(call.kwargs.get("task_types") or ()) == {"live_check", "token_refresh"}
            for call in recovery_exclusions.call_args_list
        ))
        self.assertGreaterEqual(init_operations.call_count, 1)
        start_proxy_pool.assert_not_called()
        self.usage_worker.assert_called_once_with()
        self.service_sync_worker.assert_called_once_with()
        self.butler_recovery.assert_called_once_with()

    def test_runtime_status_is_read_only_and_contains_release_health_components(self):
        runtime._runtime_started = True
        runtime._runtime_started_at = 123.0
        with (
            patch.object(runtime._ACCOUNT_EXECUTOR, "status", return_value={"available": 2}),
            patch.object(runtime.codex_operation_service, "dispatcher_status", return_value={"alive": True}),
            patch.object(runtime.account_task_store, "dependency_dispatcher_status", return_value={"alive": True}),
            patch.object(runtime.operation_task_store, "projection_worker_status", return_value={"alive": True}),
            patch("core.email.email_butler.usage_reports.worker_status", return_value={"alive": True, "counts": {"pending": 2}}),
            patch('core.email.email_butler.service_facts.worker_status', return_value={'alive': True, 'counts': {'pending': 3}}),
        ):
            status = runtime.runtime_status()

        self.assertTrue(status["ready"])
        self.assertEqual(123.0, status["started_at"])
        self.assertEqual({"available": 2}, status["executor"])
        self.assertEqual({"alive": True}, status["dependency_dispatcher"])
        self.assertEqual({"alive": True, "counts": {"pending": 2}}, status["email_usage_reports"])
        self.assertEqual({'alive': True, 'counts': {'pending': 3}}, status['email_service_sync'])
        self.assertNotIn("email", status)

    def test_runtime_consumes_c_snapshot_uppercase_values_with_revision(self):
        class ConfigSnapshot:
            __slots__ = ("revision", "values", "sources")

            def __init__(self):
                self.revision = 77
                self.values = MappingProxyType({
                    "ACCOUNT_COMPLETION_PASSWORD_ENABLED": False,
                    "ACCOUNT_COMPLETION_PLAN_CHECK_ENABLED": True,
                    "ACCOUNT_COMPLETION_2FA_ENABLED": False,
                    "ACCOUNT_COMPLETION_CODEX_ENABLED": False,
                    "ACCOUNT_COMPLETION_REFRESH_AT_ENABLED": False,
                    "ACCOUNT_PASSWORD_RESET_ENABLED": False,
                    "ACCOUNT_PASSWORD_DRIVER": "roxy",
                    "ACCOUNT_PLAN_CHECK_DRIVER": "protocol",
                    "ACCOUNT_2FA_DRIVER": "protocol",
                    "ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED": False,
                    "ACCOUNT_2FA_PROTOCOL_REAUTH_ENABLED": True,
                    "ACCOUNT_CODEX_DRIVER": "same_as_registration",
                    "OPENAI_PROTOCOL_VERSION": "v2",
                    "UNRELATED_SECRET_LIKE_KEY": "not-persisted",
                })
                self.sources = MappingProxyType({"ACCOUNT_PASSWORD_DRIVER": "test"})

        fallback = {
            "password_enabled": True,
            "plan_check_enabled": False,
            "twofa_enabled": True,
            "codex_enabled": True,
            "refresh_at_enabled": True,
        }
        snapshot = ConfigSnapshot()
        with (
            patch.object(operation_settings, "runtime_config_snapshot", return_value=snapshot),
            patch("config.account.completion_settings", return_value=fallback),
        ):
            captured, allowlist, settings = runtime._runtime_execution_settings(fallback)

        self.assertIs(snapshot, captured)
        self.assertEqual(77, snapshot.revision)
        self.assertEqual(False, settings["password_enabled"])
        self.assertEqual(True, settings["plan_check_enabled"])
        self.assertEqual("v2", settings["protocol_version"])
        self.assertEqual("ACCOUNT_COMPLETION_PASSWORD_ENABLED", allowlist["password_enabled"])
        projected = runtime.task_gateway.normalize_config_snapshot(
            captured, allowlist=allowlist,
        )
        self.assertEqual(77, projected["config_snapshot_revision"])
        self.assertNotIn("UNRELATED_SECRET_LIKE_KEY", projected)
        self.assertNotIn("sources", projected)

    def test_legacy_recovery_is_skipped_when_durable_run_is_active(self):
        with patch.object(
            runtime.operation_task_store,
            "list_active_runtime_recovery_exclusions",
            return_value={"account_ids": [591], "source_ids": []},
        ) as recovery_exclusions:
            self.assertFalse(runtime._legacy_recovery_allowed({"live_check", "token_refresh"}))

        recovery_exclusions.assert_called_once_with(
            task_types=("live_check", "token_refresh"),
        )
