# -*- coding: utf-8 -*-
import logging
import threading
import unittest
from contextlib import ExitStack
from types import MappingProxyType, SimpleNamespace
from unittest.mock import patch

from flask import Flask

from core.accounts import completion_execution, operation_handlers, operation_results, operation_settings
from webui import runtime


class WebUIRuntimeTests(unittest.TestCase):
    def setUp(self):
        runtime._runtime_started = False
        runtime._runtime_started_at = None
        operation_handlers._RUNTIME_HANDLERS_REGISTERED = False
        usage_worker = patch("core.email.email_butler.usage_reports.start_worker")
        self.usage_worker = usage_worker.start()
        self.addCleanup(usage_worker.stop)
        service_sync_worker = patch('core.email.email_butler.service_facts.start_worker')
        self.service_sync_worker = service_sync_worker.start()
        self.addCleanup(service_sync_worker.stop)
        butler_recovery = patch('core.email.email_butler.manual_import.reconcile_interrupted', return_value=1)
        self.butler_recovery = butler_recovery.start()
        self.addCleanup(butler_recovery.stop)
        registration_guard = patch("core.accounts.completion.active_registration_job", return_value=None, create=True)
        self.registration_guard = registration_guard.start()
        self.addCleanup(registration_guard.stop)
        dependency_write = patch.object(runtime.operation_task_store, "register_task_dependency")
        dependency_write.start()
        self.addCleanup(dependency_write.stop)
        permit_recovery = patch("core.operations.concurrency.recover_execution_permits", return_value={"released": 0, "alive": 0, "unverified": 0})
        permit_recovery.start()
        self.addCleanup(permit_recovery.stop)
        registration_dispatch = patch("core.registration.service.start_dispatcher")
        registration_dispatch.start()
        self.addCleanup(registration_dispatch.stop)

    def tearDown(self):
        runtime._runtime_started = False
        runtime._runtime_started_at = None
        # ``start_runtime`` owns the legacy settlement carrier even when the
        # rest of the periodic workers are patched in this unit suite.  Stop
        # that real carrier before the next native fixture starts; resetting
        # the flags alone leaves its thread alive across test methods.
        self.assertTrue(runtime._stop_legacy_settlement_if_idle(timeout=10))
        operation_handlers._RUNTIME_HANDLERS_REGISTERED = False

    def test_native_lifecycle_preserves_specific_error_with_pending_receipt(self):
        class Context:
            def finish(self, result):
                return result.as_dict()

        for status, summary in (
            ("attention_required", {}),
            ("failed", {"outcome": "request_unknown"}),
        ):
            with self.subTest(status=status):
                result = runtime._NativeTaskLifecycle(Context()).finish_task(
                    1, status=status, message="密码认证未完成",
                    error="password_sentinel_failed", result_summary=summary,
                )
                self.assertEqual("password_sentinel_failed", result["error"])
                self.assertTrue(result["result_summary"]["reconcile_required"])

    def test_safe_operation_result_preserves_specific_cause_without_private_payload(self):
        result = runtime._safe_operation_result({
            "status": "attention_required", "message": "密码认证未完成",
            "error": "password_sentinel_failed", "cause_code": "password_sentinel_failed",
            "auth_diagnostics": {"operation": "password_sentinel", "curl_error_code": 35, "cookie": "private"},
            "password": "private",
        })
        self.assertEqual("password_sentinel_failed", result.error)
        self.assertEqual("password_sentinel_failed", result.summary["cause_code"])
        self.assertEqual(35, result.summary["auth_diagnostics"]["curl_error_code"])
        self.assertNotIn("cookie", result.summary["auth_diagnostics"])
        self.assertNotIn("password", result.summary)

    def test_safe_operation_result_projects_failed_nested_password_reset_diagnostics(self):
        result = runtime._safe_operation_result({
            "status": "failed",
            "message": "重置密码发码请求未完成",
            "error": "password_reset_stage_failed",
            "password_setup": {
                "status": "failed",
                "error": "password_reset_stage_failed",
                "cause_code": "password_reset_request_failed",
                "stage": "email_otp",
                "mutation_submitted": False,
                "action_dispatched": False,
                "remote_receipt_state": "not_submitted",
                "cause_diagnostics": {
                    "operation": "email_otp_send",
                    "response_observed": False,
                    "method": "POST",
                    "endpoint": "password_reset_send_otp",
                    "native_wreq_error": True,
                    "private_artifact_written": True,
                    "exception_text": "private text must not pass",
                },
            },
        })

        self.assertEqual("password_reset_request_failed", result.summary["cause_code"])
        self.assertEqual("email_otp_send", result.summary["cause_diagnostics"]["operation"])
        self.assertFalse(result.summary["cause_diagnostics"]["response_observed"])
        self.assertNotIn("exception_text", result.summary["cause_diagnostics"])
        self.assertNotIn("exception_text", str(result.summary))

    def test_safe_operation_result_keeps_generic_cause_diagnostics(self):
        result = runtime._safe_operation_result({
            "status": "failed",
            "message": "密码前置校验失败",
            "error": "password_sentinel_failed",
            "cause_code": "password_sentinel_failed",
            "cause_diagnostics": {
                "operation": "password_sentinel",
                "failure_kind": "http_error",
                "http_status": 403,
                "curl_error_code": 35,
            },
        })

        self.assertEqual("password_sentinel", result.summary["cause_diagnostics"]["operation"])
        self.assertEqual(403, result.summary["cause_diagnostics"]["http_status"])
        self.assertEqual(35, result.summary["cause_diagnostics"]["curl_error_code"])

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
            resume_extract = stack.enter_context(patch("core.extract_link.service.resume_known_remote_jobs", return_value=0))
            cleanup_roxy = stack.enter_context(
                patch("core.browser.roxy.client.cleanup_orphaned_profiles", return_value={"found": 0})
            )
            start_sms = stack.enter_context(patch.object(runtime.sms_provider, "start_cancel_worker"))
            recover_plans = stack.enter_context(
                patch.object(runtime.db, "recover_interrupted_plan_checks", return_value=4)
            )
            recover_links = stack.enter_context(
                patch.object(runtime.db, "recover_interrupted_extract_links", return_value=5)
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
            resume_extract.side_effect = lambda: startup_order.append("resume_extract") or 0
            self.assertTrue(runtime.start_runtime(logging.getLogger("test-webui-runtime")))
            self.assertFalse(runtime.start_runtime(logging.getLogger("test-webui-runtime")))
            self.assertLess(startup_order.index("recover_plans"), startup_order.index("start_dispatcher"))
            self.assertLess(startup_order.index("recover_live"), startup_order.index("start_dispatcher"))
            self.assertLess(startup_order.index("recover_live"), startup_order.index("resume_extract"))
            self.assertLess(startup_order.index("recover_plans"), startup_order.index("resume_extract"))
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
            recover_links,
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
            start_proxy_pool,
        ):
            self.assertEqual(1, mock.call_count, getattr(mock, "_mock_name", "mock"))
        self.assertEqual(5, recovery_exclusions.call_count)
        self.assertTrue(any(
            set(call.kwargs.get("task_types") or ()) == {"live_check", "token_refresh", "account_inspection"}
            for call in recovery_exclusions.call_args_list
        ))
        self.assertGreaterEqual(init_operations.call_count, 1)
        start_proxy_pool.assert_called_once_with(prewarm=True)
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

    def test_native_account_setup_records_remote_intent_and_requires_local_proof(self):
        class FakeContext:
            task_type = "account_setup_retry"
            run = {
                "data": {
                    "steps": ["password"],
                    "task_trigger": "test-account-setup",
                },
                "trigger": "test-account-setup",
                "log_file": "",
            }
            run_id = 71
            task_id = 81
            account_id = 91
            execution_fence = {"run_id": 71, "execution_id": "fixture-execution", "lease_token": "fixture-lease"}
            email = "setup@example.test"
            config_snapshot = {
                "password_driver": "roxy",
                "plan_check_driver": "protocol",
                "twofa_driver": "protocol",
            }

            def __init__(self):
                self.finished = False
                self.last_result = None
                self.receipts = []

            def report(self, **_kwargs):
                return {}

            def lease(self, **_kwargs):
                class LeaseContext:
                    def __enter__(self_inner):
                        return self_inner

                    def __exit__(self_inner, _exc_type, _exc, _tb):
                        return False

                return LeaseContext()

            def remote_request_started(self, *args, **kwargs):
                self.started = (args, kwargs)
                return {}

            def remote_request_receipt(self, **kwargs):
                self.receipts.append(kwargs)
                return {}

            def finish(self, result):
                self.finished = True
                self.last_result = result
                return result.as_dict()

        context = FakeContext()
        with (
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={"status": "success", "ok": True, "message": "submitted"},
            ) as worker,
            patch.object(
                operation_results,
                "account_setup_receipt",
                return_value=(
                    "local_commit_required",
                    {
                        "remote_response_received": True,
                        "remote_result_confirmed": True,
                        "local_business_writeback_confirmed": False,
                        "local_readback_confirmed": False,
                        "local_readback_checks": {"password": False},
                    },
                ),
            ),
        ):
            result = runtime._handle_native_account_setup(context)

        self.assertTrue(context.finished)
        self.assertIsNotNone(result)
        self.assertEqual("request_unknown", result.status)
        self.assertEqual("account_setup_local_commit_failed", result.error)
        self.assertEqual("account_setup_local_commit_failed", result.summary["cause_code"])
        self.assertEqual("account_setup", context.started[0][0])
        self.assertEqual("remote_write", context.started[1]["intent_kind"])
        self.assertEqual("local_commit_required", context.receipts[0]["outcome"])
        self.assertEqual(0, worker.call_args.kwargs["task_id"])
        self.assertFalse(worker.call_args.kwargs["manage_task"])

        failed_context = FakeContext()
        with (
            patch.object(runtime.codex_retry_service, "run_twofa_worker", return_value={
                "status": "failed", "message": "密码认证未完成", "error": "password_sentinel_failed",
                "cause_code": "password_sentinel_failed",
                "auth_diagnostics": {"operation": "password_sentinel", "curl_error_code": 35},
            }),
            patch.object(operation_results, "account_setup_receipt", return_value=("unknown", {})),
        ):
            failed_result = runtime._handle_native_account_setup(failed_context)
        self.assertEqual("password_sentinel_failed", failed_result.error)
        self.assertEqual("password_sentinel_failed", failed_result.summary["cause_code"])
        self.assertEqual(35, failed_result.summary["auth_diagnostics"]["curl_error_code"])
        self.assertTrue(failed_result.summary["reconcile_required"])

    def test_completion_dependency_worker_uses_scanner_claim_without_reclaiming(self):
        dependency = {
            "id": 301,
            "parent_source_system": "webui_runtime",
            "parent_source_id": "401",
            "child_source_system": "live_check_service",
            "child_source_id": "child-1",
            "child_status": "success",
            "payload": {
                "remaining_steps": ["password"],
                "settings": {"password_enabled": True},
                "result_summary": {"awaiting_steps": ["refresh_at"]},
            },
        }
        with (
            patch.object(
                runtime.operation_task_store,
                "get_task",
                return_value={"id": 401, "status": "partial_success"},
            ),
            patch.object(
                runtime.operation_task_store,
                "retry_runtime_task",
                return_value={"id": 402},
            ) as retry,
            patch.object(runtime.operation_task_store, "complete_task_dependency") as complete,
            patch.object(runtime.operation_task_store, "claim_task_dependency") as claim,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            runtime._handle_ready_completion_dependency(dependency)

        claim.assert_not_called()
        retry.assert_called_once()
        self.assertEqual(401, retry.call_args.args[0])
        self.assertEqual("dependency_resume", retry.call_args.kwargs["trigger"])
        complete.assert_called_once_with(301, success=True)
        notify.assert_called_once()

    def test_completion_dependency_deactivated_child_does_not_offer_parent_retry(self):
        dependency = {
            "id": 302,
            "parent_source_system": "webui_runtime",
            "parent_source_id": "402",
            "child_status": "deactivated",
            "child_result": {"status": "deactivated", "message": "账号已废"},
            "payload": {},
        }
        with (
            patch.object(
                runtime.operation_task_store,
                "get_task",
                return_value={"id": 402, "status": "waiting"},
            ),
            patch.object(
                runtime.operation_task_store,
                "apply_task_dependency_result",
                return_value={"id": 402, "status": "deactivated", "next_actions": []},
            ) as apply_result,
            patch.object(runtime.operation_task_store, "complete_task_dependency") as complete,
            patch.object(runtime.operation_task_store, "retry_runtime_task") as retry,
        ):
            runtime._handle_ready_completion_dependency(dependency)

        apply_result.assert_called_once_with(
            parent_source_system="webui_runtime",
            parent_source_id="402",
            child_status="deactivated",
            child_result={"status": "deactivated", "message": "账号已废"},
        )
        complete.assert_called_once_with(302, success=True)
        retry.assert_not_called()

    def test_completion_dependency_failed_child_keeps_failure_context(self):
        dependency = {
            "id": 303,
            "parent_source_system": "account_action_tasks",
            "parent_source_id": "403",
            "child_source_id": "child-303",
            "child_status": "failed",
            "child_result": {
                "run_id": 1303,
                "failure_stage": "network",
                "failure_event_id": 2303,
                "error": "网络线路申请失败",
            },
            "payload": {"remaining_steps": ["plan_check"]},
        }
        with (
            patch.object(runtime.account_task_store, "append_event") as append_event,
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(runtime.operation_task_store, "complete_task_dependency") as complete,
        ):
            runtime._handle_ready_completion_dependency(dependency)

        append_event.assert_called_once()
        event_kwargs = append_event.call_args.kwargs
        self.assertEqual("failed", event_kwargs["state"])
        self.assertEqual(
            {
                "child_status": "failed",
                "child_task_id": "child-303",
                "child_run_id": 1303,
                "failure_stage": "network",
                "failure_event_id": 2303,
                "failure_message": "网络线路申请失败",
            },
            event_kwargs["detail"],
        )
        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])
        complete.assert_called_once_with(303, success=True)

    def test_completion_handler_dispatches_setup_child_without_interactive_parent_lease(self):
        class FakeContext:
            run = {
                "data": {"planned_steps": ["password", "codex"]},
                "trigger": "manual_account_completion",
                "log_file": "",
                "resource_family": "completion_coordinator",
            }
            run_id = 711
            task_id = 712
            account_id = 713
            email = "completion@example.test"
            resource_family = "completion_coordinator"
            config_snapshot = {
                "password_driver": "roxy",
                "twofa_driver": "protocol",
                "config_snapshot_revision": 19,
            }

            def __init__(self):
                self.finished = False
                self.last_result = None
                self.released = 0
                self._transition_lock = threading.RLock()
                self._settlement_intent = None
                self._settlement_obligations = {}

            add_settlement_obligation = runtime.task_gateway.OperationHandlerContext.add_settlement_obligation

            def report(self, **_kwargs):
                return {}

            def lease(self, *, resource_family):
                # 存储层会拒绝协调父任务申请不同资源类型的交互租约。
                raise runtime.task_gateway.OperationLeaseUnavailable(
                    f"账号 lease 不可用：account_id={self.account_id} resource_family={resource_family}"
                )

            def release_lease(self):
                self.released += 1
                return True

            def finish(self, result):
                self.finished = True
                self.last_result = result
                return result.as_dict()

        context = FakeContext()
        with (
            patch.object(runtime.db, "get_account", return_value={}),
            patch.object(
                runtime.account_task_store,
                "submit_durable_operation",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "task_id": 714,
                    "run_id": 715,
                    "source_system": "webui_runtime",
                    "source_id": "account-completion-setup:712:711",
                },
            ) as submit,
            patch.object(runtime.operation_task_store, "register_task_dependency") as register,
            patch.object(runtime.codex_retry_service, "run_twofa_worker") as setup_worker,
        ):
            result = runtime._handle_native_account_completion(context)
            # Native handoff records a typed tail; the handler does not write
            # the dependency before the parent's terminal receipt.
            register.assert_not_called()
            self.assertEqual(1, len(context._settlement_obligations))
            obligation = next(iter(context._settlement_obligations.values()))
            self.assertEqual("completion_dependency", obligation["action_kind"])
            self.assertFalse(obligation["blocks_permit"])
            register.return_value = {"status": "waiting"}
            parent = {"id": context.task_id, "last_run_id": context.run_id,
                      "status": "partial_success"}
            # Exercise the real local tail consumer independently using its
            # persisted-parent readback contract. Settlement scheduling is
            # covered by the native fixture integration tests.
            with (
                patch.object(runtime.operation_task_store, "get_task", side_effect=lambda task_id, **_kw:
                             parent if task_id == context.task_id else {"status": "queued"}),
                patch.object(runtime.operation_task_store, "mark_task_dependency_ready", return_value=[]),
            ):
                self.assertTrue(completion_execution.apply_settlement_dependency(obligation["payload"]))

        self.assertTrue(context.finished)
        self.assertEqual("partial_success", result.status)
        setup_worker.assert_not_called()
        submit.assert_called_once()
        self.assertEqual("account_setup_retry", submit.call_args.kwargs["task_type"])
        self.assertEqual("openai_interactive", submit.call_args.kwargs["resource_family"])
        self.assertEqual(["password"], submit.call_args.kwargs["data"]["steps"])
        self.assertEqual(context.config_snapshot, submit.call_args.kwargs["config_snapshot"])
        register.assert_called_once()
        self.assertEqual("webui_runtime", register.call_args.kwargs["child_source_system"])
        self.assertEqual(
            "714",
            register.call_args.kwargs["child_source_id"],
        )
        self.assertEqual(["codex"], register.call_args.kwargs["payload"]["remaining_steps"])
        self.assertGreaterEqual(context.released, 1)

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

    def test_completion_accepts_pending_registration_without_original_job(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        account = {
            "id": 591,
            "email": "pending@example.test",
            "access_token": "",
            "extra_json": '{"account_password":"Password!123"}',
        }
        account["registration_target_status"] = "email_verification_pending"
        settings = {
            "password_enabled": True, "plan_check_enabled": True,
            "twofa_enabled": True, "codex_enabled": False, "refresh_at_enabled": True,
        }
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(runtime, "_runtime_execution_settings", return_value=(settings, tuple(settings), settings)),
            patch.object(runtime, "_register_runtime_handlers"),
            patch.object(runtime.account_task_store, "submit_durable_operation", return_value={"accepted": True, "task_id": 861}) as submit,
            patch.object(runtime.db, "get_latest_registration_job_for_account", return_value=None),
            patch("core.registration.service.retry_job") as retry_job,
        ):
            result = context.enqueue_account_completion(591)

        self.assertTrue(result["accepted"])
        self.assertEqual(861, result["task_id"])
        self.assertEqual(["refresh_at", "password", "plan_check", "twofa"], submit.call_args.kwargs["data"]["planned_steps"])
        retry_job.assert_not_called()

    def test_completion_blocks_only_when_same_account_registration_is_active(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        account = {"id": 591, "email": "pending@example.test", "access_token": ""}
        self.registration_guard.return_value = {"id": 836, "status": "running", "job_type": "registration_resume"}
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(runtime.account_task_store, "submit_durable_operation") as submit,
            patch("core.registration.service.retry_job") as retry_job,
        ):
            result = context.enqueue_account_completion(591)
        self.assertFalse(result["accepted"])
        self.assertTrue(result["busy"])
        self.assertEqual("registration_in_progress", result["error_code"])
        submit.assert_not_called()
        retry_job.assert_not_called()

    def test_queued_completion_rechecks_registration_before_dispatch(self):
        from types import SimpleNamespace

        context = SimpleNamespace(account_id=591, email="pending@example.test", run={})
        self.registration_guard.return_value = {"id": 836, "status": "running"}
        with patch.object(completion_execution, "run_account_completion_worker") as worker:
            with self.assertRaises(runtime.task_gateway.OperationLeaseUnavailable):
                runtime._handle_native_account_completion(context)
        worker.assert_not_called()

    def test_completion_setup_child_rechecks_registration_before_remote_work(self):
        from contextlib import nullcontext
        from types import SimpleNamespace
        from unittest.mock import Mock

        context = SimpleNamespace(
            account_id=591, email="pending@example.test", task_id=999, run_id=1000,
            task_type="account_setup_retry",
            config_snapshot={}, run={"data": {"completion_auth": True, "steps": ["twofa"]}},
            lease=lambda **_kwargs: nullcontext(), report=Mock(),
            remote_request_started=Mock(), remote_request_receipt=Mock(),
        )
        self.registration_guard.return_value = {"id": 836, "status": "running"}
        with (
            patch.object(runtime.codex_retry_service, "run_twofa_worker", return_value={"ok": True, "status": "success"}) as worker,
            patch.object(operation_results, "account_setup_receipt", return_value=("confirmed", {})),
            patch.object(operation_results, "finish_native_context"),
        ):
            with self.assertRaises(runtime.task_gateway.OperationLeaseUnavailable):
                runtime._handle_native_account_setup(context)
        worker.assert_not_called()
        context.remote_request_started.assert_not_called()

    def test_pending_history_does_not_cancel_refresh_child(self):
        account = {
            "id": 591, "email": "pending@example.test", "access_token": "",
            "extra_json": '{"registration_checkpoint":"email_verification_pending","account_password":"Password!123"}',
        }
        settings = {"refresh_at_enabled": True, "password_enabled": False,
                    "plan_check_enabled": False, "twofa_enabled": False, "codex_enabled": False}
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value=settings),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value={"accepted": True, "task_id": 1001}) as enqueue,
            patch.object(runtime.operation_task_store, "register_task_dependency"),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                account["email"], account_id=591, task_id=999,
                task_trigger="manual_account_completion", planned_steps=["refresh_at"], settings=settings,
            )
        enqueue.assert_called_once()
        self.assertTrue(enqueue.call_args.kwargs["allow_missing_token"])
        self.assertEqual("partial_success", finish.call_args.kwargs["status"])

    def test_registration_resume_continues_when_remote_state_is_unknown(self):
        class FakeContext:
            run = {
                "data": {
                    "source_job_id": 836,
                    "remote_account_state": "request_unknown",
                },
                "trigger": "manual_account_completion",
                "log_file": "",
            }

            def __init__(self):
                self.finished = False
                self.last_result = None

            def report(self, **_kwargs):
                return {}

            def finish(self, result):
                self.finished = True
                self.last_result = result
                return result.as_dict()

        context = FakeContext()
        with patch(
            "core.registration.service.retry_job",
            return_value={
                "ok": True,
                "created": True,
                "message": "已继续原注册任务",
                "job": {"id": 861},
            },
        ) as retry_job:
            result = runtime._handle_native_registration_resume(context)

        self.assertTrue(context.finished)
        self.assertEqual("partial_success", result.status)
        self.assertTrue(result.summary["child_result_authoritative"])
        retry_job.assert_called_once_with(836)

    def test_registration_resume_retry_allows_unknown_attempt(self):
        task = {
            "id": 901,
            "task_type": "registration_resume",
            "source_system": "webui_runtime",
            "status": "attention_required",
            "result_summary": {"outcome": "request_unknown", "reconcile_required": True},
            "next_actions": [{"action": "reconcile"}],
        }
        with (
            patch.object(runtime.task_gateway, "operation_requires_reconciliation", return_value=True),
            patch.object(runtime.operation_task_store, "retry_runtime_task", return_value={"id": 902}) as retry,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            result = runtime._retry_native_runtime_task(task)

        self.assertTrue(result["accepted"])
        self.assertEqual(902, result["run_id"])
        retry.assert_called_once_with(
            901,
            trigger="manual_retry",
            data={"retry_action": "manual_retry"},
        )
        notify.assert_called_once()

    def test_account_completion_retry_allows_unknown_attempt(self):
        task = {
            "id": 903,
            "task_type": "account_completion",
            "source_system": "webui_runtime",
            "status": "attention_required",
            "result_summary": {"outcome": "request_unknown", "reconcile_required": True},
            "next_actions": [{"action": "reconcile"}],
        }
        with (
            patch.object(runtime.task_gateway, "operation_requires_reconciliation", return_value=True),
            patch.object(runtime.operation_task_store, "retry_runtime_task", return_value={"id": 904}) as retry,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            result = runtime._retry_native_runtime_task(task)

        self.assertTrue(result["accepted"])
        self.assertEqual(904, result["run_id"])
        retry.assert_called_once_with(
            903,
            trigger="manual_retry",
            data={"retry_action": "manual_retry"},
        )
        notify.assert_called_once()

    def test_queued_refresh_respects_frozen_switch_when_current_config_is_off(self):
        account = {
            "id": 591,
            "email": "pending@example.test",
            "access_token": "",
            "extra_json": '{"registration_checkpoint":"email_verification_pending","account_password":"Password!123"}',
        }
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value={
                "password_enabled": True,
                "plan_check_enabled": True,
                "twofa_enabled": True,
                "codex_enabled": False,
                "refresh_at_enabled": False,
            }),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value={"accepted": True, "task_id": 1001}) as enqueue_live,
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "pending@example.test",
                account_id=591,
                task_id=999,
                task_trigger="manual_account_completion",
                planned_steps=["refresh_at"],
                settings={"refresh_at_enabled": True},
            )

        enqueue_live.assert_called_once()
        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])

    def test_refresh_busy_without_child_returns_completion_to_queue(self):
        account = {"id": 591, "email": "pending@example.test", "access_token": ""}
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish,
            patch.object(runtime.operation_task_store, "register_task_dependency") as dependency,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value={"refresh_at_enabled": True}),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value={
                "accepted": False, "busy": True, "error_code": "registration_in_progress",
                "error": "该账号仍有注册任务正在执行",
            }),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            with self.assertRaises(runtime.task_gateway.OperationLeaseUnavailable):
                runtime._run_account_completion_worker(
                    account["email"], account_id=591, task_id=999,
                    task_trigger="manual_account_completion", planned_steps=["refresh_at"],
                    settings={"refresh_at_enabled": True},
                )
        finish.assert_not_called()
        dependency.assert_not_called()

    def test_refresh_submission_is_partial_until_child_finishes(self):
        account = {
            "id": 592,
            "email": "registered@example.test",
            "access_token": "",
            "extra_json": "{}",
        }
        queued = {"accepted": True, "busy": False, "task_id": 1001}
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(runtime.db, "get_account", return_value=account),
            patch("config.account.completion_settings", return_value={
                "password_enabled": False,
                "plan_check_enabled": False,
                "twofa_enabled": False,
                "codex_enabled": False,
                "refresh_at_enabled": True,
            }),
            patch.object(runtime.live_check_service, "enqueue_account_live_check", return_value=queued),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "registered@example.test",
                account_id=592,
                task_id=1000,
                task_trigger="manual_account_completion",
                planned_steps=["refresh_at"],
                settings={"refresh_at_enabled": True},
            )

        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])

    def test_ready_dependency_submission_uses_shared_budget_without_claiming(self):
        from core.operations.concurrency import ExecutionContext

        dependency = {"id": 901, "status": "running", "payload": {}}
        execution = ExecutionContext("fixture-permit", "fixture-execution", "operation_dependency:901", "account_setup_retry", dependency)
        claimed = {**dependency, "_execution_context": execution}
        with (
            patch.object(runtime._ACCOUNT_EXECUTOR, "try_submit", return_value=object()) as submit,
            patch.object(runtime.operation_task_store, "claim_task_dependency") as claim,
        ):
            result = runtime._submit_ready_completion_dependency(claimed)

        self.assertIsNotNone(result)
        claim.assert_not_called()
        self.assertEqual(1, submit.call_count)
        self.assertIs(runtime.task_gateway.execute_admitted, submit.call_args.args[0])
        self.assertIs(execution, submit.call_args.args[1])
        self.assertTrue(callable(submit.call_args.args[2]))

    def test_busy_ready_dependency_returns_to_durable_queue_without_timer(self):
        from core.operations import concurrency
        from core.storage.operations import dependency_handoffs

        execution = SimpleNamespace(
            execution_key="operation_dependency:902", permit_id="fixture-permit",
            execution_id="fixture-execution", claimed_run={"id": 902, "attempts": 1},
        )
        dependency = {"id": 902, "status": "running", "payload": {},
                      "_execution_context": execution}
        with (
            patch.object(runtime._ACCOUNT_EXECUTOR, "try_submit", return_value=None),
            patch.object(dependency_handoffs, "requeue_dependency", return_value=True) as requeue,
            patch.object(concurrency, "release_execution") as release,
            patch.object(runtime.task_gateway, "notify_dispatch") as notify,
        ):
            self.assertIsNone(runtime._submit_ready_completion_dependency(dependency))

        requeue.assert_called_once_with(
            902, permit_id="fixture-permit", execution_id="fixture-execution",
            attempts=1, reason="executor_submit_failed",
        )
        release.assert_called_once_with(execution, reason="executor_submit_failed")
        notify.assert_called_once_with()

    def test_stale_password_capability_does_not_block_completion(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        account = {
            "id": 593,
            "email": "mixed@example.test",
            "access_token": "at",
            "plan_check_status": "success",
            "totp_secret": "",
            "extra_json": '{"account_password_capability":{"eligible":false}}',
            "codex_status": "success",
        }
        settings = {
            "password_enabled": True,
            "plan_check_enabled": True,
            "twofa_enabled": True,
            "codex_enabled": False,
            "refresh_at_enabled": False,
        }
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch("core.storage.registration.get_latest_attempt_by_account", return_value=None),
            patch("config.account.completion_settings", return_value=settings),
            patch.object(
                runtime.account_task_store,
                "submit_durable_operation",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "reused": False,
                    "task_id": 1004,
                    "run_id": 1005,
                    "status": "queued",
                },
            ) as submit,
        ):
            result = context.enqueue_account_completion(593)

        self.assertTrue(result["accepted"])
        self.assertFalse(result["plan"]["blocked"])
        self.assertEqual(["password", "twofa"], result["plan"]["missing_steps"])
        submit.assert_called_once()
        self.assertEqual("account_completion", submit.call_args.kwargs["task_type"])
        self.assertEqual(
            ["password", "twofa"],
            submit.call_args.kwargs["data"]["planned_steps"],
        )

    def test_plan_check_failure_keeps_completed_account_steps_as_partial(self):
        # 终态按持久账号字段读回，模拟 2FA 已写入而套餐查询仍失败。
        account = {
            "id": 593, "email": "mixed@example.test", "access_token": "test-access-token",
            "totp_secret": "test-confirmed-totp", "plan_check_status": "failed",
        }
        settings = {
            "password_enabled": False, "plan_check_enabled": True, "twofa_enabled": True,
            "codex_enabled": False, "refresh_at_enabled": False,
        }
        plan_result = {"status": "failed", "ok": False, "message": "AT 已过期"}
        twofa_result = {"status": "success", "ok": True, "message": "Authenticator 2FA 已启用"}
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={
                    "status": "partial_success",
                    "ok": False,
                    "message": "AT 已过期",
                    "plan_check": plan_result,
                    "twofa_setup": twofa_result,
                    "step_results": {"plan_check": plan_result, "twofa": twofa_result},
                },
            ),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "mixed@example.test",
                account_id=593,
                task_id=1005,
                task_trigger="manual_account_completion",
                planned_steps=["plan_check", "twofa"],
                settings=settings,
            )

        self.assertEqual("partial_success", finish_task.call_args.kwargs["status"])
        self.assertEqual(["plan_check"], finish_task.call_args.kwargs["result_summary"]["pending_steps"])
        self.assertEqual(["twofa"], finish_task.call_args.kwargs["result_summary"]["completed_steps"])

    def test_unsupported_account_setup_finishes_parent_as_unsupported(self):
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={
                    "status": "unsupported",
                    "ok": False,
                    "message": "密码资格接口 eligible=false",
                },
            ),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "unsupported@example.test",
                account_id=591,
                task_id=1002,
                task_trigger="manual_account_completion",
                planned_steps=["password"],
                settings={},
            )

        self.assertEqual("unsupported", finish_task.call_args.kwargs["status"])
        self.assertIn("eligible=false", finish_task.call_args.kwargs["error"])

    def test_deactivated_account_setup_finishes_parent_as_deactivated(self):
        with (
            patch.object(runtime.account_task_store, "start_task"),
            patch.object(runtime.account_task_store, "append_event"),
            patch.object(runtime.account_task_store, "finish_task") as finish_task,
            patch.object(
                runtime.codex_retry_service,
                "run_twofa_worker",
                return_value={
                    "status": "deactivated",
                    "ok": False,
                    "message": "账号已废（account_deactivated）",
                    "account_status_persisted": True,
                },
            ),
            patch.object(runtime.codex_retry_service, "release"),
        ):
            runtime._run_account_completion_worker(
                "deactivated@example.test",
                account_id=591,
                task_id=1003,
                task_trigger="manual_account_completion",
                planned_steps=["password"],
                settings={},
            )

        self.assertEqual("deactivated", finish_task.call_args.kwargs["status"])
        self.assertIn("账号已废", finish_task.call_args.kwargs["message"])


if __name__ == "__main__":
    unittest.main()
