# -*- coding: utf-8 -*-
import logging
import tempfile
import unittest
from contextlib import nullcontext
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from flask import Flask

from core.accounts import operation_results, operation_settings
from core.codex.roxy import oauth as roxy_codex_oauth
from core.codex import retry_service
from core.operations import progress as task_progress
from core.registration import roxy as roxy_registration
from webui import runtime


class AccountChangeActionTests(unittest.TestCase):
    def test_password_change_compatible_checkpoint_forces_protocol_reset(self):
        account = {"id": 17, "email": "account@example.com"}
        with patch(
            "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
            return_value=True,
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "compatible"},
                force_password_reset=True,
            )

        self.assertEqual("protocol", routed["password_driver"])
        self.assertEqual("manual_password_change_checkpoint_present", routed["selection"]["reason"])
        self.assertEqual("compatible", routed["pass_replay_mode"])

    def test_password_change_auto_checkpoint_forces_protocol_reset_before_snapshot_fallback(self):
        account = {"id": 17, "email": "account@example.com"}
        with (
            patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=True,
            ),
            patch("core.accounts.password_setup.replay.select_replay_context") as select_context,
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "auto"},
                force_password_reset=True,
            )

        self.assertEqual("protocol", routed["password_driver"])
        self.assertEqual("manual_password_change_checkpoint_present", routed["selection"]["reason"])
        select_context.assert_not_called()

    def test_password_change_compatible_without_checkpoint_keeps_configured_roxy_driver(self):
        account = {"id": 17, "email": "account@example.com"}
        with patch(
            "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
            return_value=False,
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "compatible"},
                force_password_reset=True,
            )

        self.assertEqual("roxy", routed["password_driver"])
        self.assertIsNone(routed["pass_replay_mode"])

    def test_password_change_checkpoint_lookup_failure_forces_protocol_reset(self):
        account = {"id": 17, "email": "account@example.com"}
        with patch(
            "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
            side_effect=RuntimeError("database unavailable"),
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "auto"},
                force_password_reset=True,
            )

        self.assertEqual("protocol", routed["password_driver"])
        self.assertEqual("manual_password_change_checkpoint_read_failed", routed["selection"]["reason"])

    def test_password_change_auto_promotes_trusted_replay_source_to_protocol(self):
        account = {"id": 17, "email": "account@example.com"}
        selection = {
            "mode": "auto", "status": "source_bound", "driver": "sentinel_rs",
            "snapshot": {"id": 88}, "reason": "",
        }
        with (
            patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=False,
            ),
            patch("core.accounts.password_setup.replay.select_replay_context",
                  return_value=selection),
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "auto"},
                force_password_reset=True,
            )

        self.assertEqual("protocol", routed["password_driver"])
        self.assertEqual("source_bound", routed["selection"]["status"])
        self.assertIsNone(routed["pass_replay_mode"])

    def test_password_change_compatible_keeps_configured_roxy_driver(self):
        account = {"id": 17, "email": "account@example.com"}
        selection = {
            "mode": "compatible", "status": "compatible", "driver": "",
            "snapshot": None, "reason": "",
        }
        with (
            patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=False,
            ),
            patch("core.accounts.password_setup.replay.select_replay_context",
                  return_value=selection),
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "compatible"},
                force_password_reset=True,
            )

        self.assertEqual("roxy", routed["password_driver"])
        self.assertEqual("compatible", routed["selection"]["status"])
        self.assertIsNone(routed["pass_replay_mode"])

    def test_password_change_auto_without_snapshot_keeps_configured_roxy_driver(self):
        account = {"id": 17, "email": "account@example.com"}
        selection = {
            "mode": "auto", "status": "unavailable", "driver": "",
            "snapshot": None, "reason": "registration_snapshot_missing",
        }
        with (
            patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=False,
            ),
            patch("core.accounts.password_setup.replay.select_replay_context",
                  return_value=selection),
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "auto"},
                force_password_reset=True,
            )

        self.assertEqual("roxy", routed["password_driver"])
        self.assertEqual("registration_snapshot_missing", routed["selection"]["reason"])

    def test_password_change_auto_snapshot_read_failure_stays_in_protocol_entry(self):
        account = {"id": 17, "email": "account@example.com"}
        with (
            patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=False,
            ),
            patch(
                "core.accounts.password_setup.replay.select_replay_context",
                side_effect=OSError("database unavailable"),
            ),
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "auto"},
                force_password_reset=True,
            )

        self.assertEqual("protocol", routed["password_driver"])
        self.assertEqual("registration_snapshot_read_failed", routed["selection"]["reason"])

    def test_password_change_strict_defers_selection_to_reset_entry(self):
        account = {"id": 17, "email": "account@example.com"}
        with patch(
            "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
            return_value=False,
        ):
            routed = retry_service._select_password_replay_route(
                account,
                password_driver="roxy",
                execution_settings={"replay_mode": "strict"},
                force_password_reset=True,
            )

        self.assertEqual("protocol", routed["password_driver"])
        self.assertEqual("deferred", routed["selection"]["status"])
        self.assertEqual("strict", routed["pass_replay_mode"])

    def test_worker_strict_replay_enters_reset_without_roxy_mutation(self):
        account = {"id": 17, "email": "account@example.com", "registration_driver": "sentinel_rs"}
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(retry_service.db, "get_account_by_email", return_value=account),
            patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=False,
            ),
            patch.object(retry_service.account_task_store, "get_task", return_value={}),
            patch.object(retry_service, "check_stop_requested"),
            patch("config.reload_all"),
            patch("core.proxy.account_routes.acquire_account_proxy") as acquire_route,
            patch(
                "core.accounts.password_setup.reset.run_protocol_password_reset",
                return_value={
                    "ok": False, "status": "failed",
                    "message": "缺少严格重放所需的注册设备证据",
                    "error_code": "registration_snapshot_missing",
                    "cause_code": "registration_snapshot_missing",
                    "mutation_submitted": False,
                    "replay_mode": "strict", "replay_status": "unavailable",
                },
            ) as reset,
            patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action") as roxy_action,
        ):
            result = retry_service.run_twofa_worker(
                "account@example.com",
                target_log_path=Path(directory) / "action.log",
                task_id=0,
                steps={"password"},
                manage_task=False,
                password_driver_override="roxy",
                force_password_reset=True,
                execution_settings={"replay_mode": "strict"},
            )

        self.assertEqual("registration_snapshot_missing", result["error_code"])
        self.assertFalse(result["mutation_submitted"])
        self.assertEqual("registration_snapshot_missing", result["password_setup"]["error_code"])
        reset.assert_called_once()
        self.assertEqual("strict", reset.call_args.kwargs["replay_mode"])
        acquire_route.assert_called_once()
        roxy_action.assert_not_called()

    def test_worker_auto_trusted_replay_enters_protocol_reset_when_global_driver_is_roxy(self):
        account = {"id": 17, "email": "account@example.com", "registration_driver": "sentinel_rs"}
        route = Mock(proxy_url="http://proxy.example", provider="unit", region="JP", mode="pool")
        route.public_dict.return_value = {"network_route": "proxy"}
        selection = {
            "mode": "auto", "status": "source_bound", "driver": "sentinel_rs",
            "snapshot": {"id": 88}, "reason": "",
        }
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(retry_service.db, "get_account_by_email", return_value=account),
            patch(
                "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                return_value=False,
            ),
            patch.object(retry_service.account_task_store, "get_task", return_value={}),
            patch.object(retry_service.account_task_store, "append_event"),
            patch.object(retry_service, "check_stop_requested"),
            patch("config.reload_all"),
            patch(
                "core.accounts.password_setup.replay.select_replay_context",
                return_value=selection,
            ),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch(
                "core.accounts.password_setup.reset.run_protocol_password_reset",
                return_value={
                    "ok": True, "status": "success", "message": "改密成功",
                    "mutation_submitted": True, "remote_receipt_state": "confirmed",
                    "replay_mode": "auto", "replay_status": "source_bound",
                    "replay_driver": "sentinel_rs", "replay_snapshot_id": 88,
                },
            ) as reset,
            patch("core.codex.roxy.oauth.run_roxy_chatgpt_account_action") as roxy_action,
        ):
            result = retry_service.run_twofa_worker(
                "account@example.com",
                target_log_path=Path(directory) / "action.log",
                task_id=0,
                steps={"password"},
                manage_task=False,
                password_driver_override="roxy",
                force_password_reset=True,
                execution_settings={"replay_mode": "auto", "password_change_refresh_before_reset": False},
            )

        reset.assert_called_once()
        self.assertNotIn("replay_mode", reset.call_args.kwargs)
        self.assertEqual("source_bound", result["replay_status"])
        self.assertEqual(88, result["replay_snapshot_id"])
        roxy_action.assert_not_called()

    def test_manual_worker_reuses_private_session_and_requires_confirmation(self):
        from core.auth.browser import password_recovery

        for confirmed, saved in ((False, False), (True, False), (True, True)):
            with self.subTest(confirmed=confirmed, saved=saved):
                session = SimpleNamespace(resume=Mock(return_value=True), checkpoint=SimpleNamespace(state="unknown"))
                account = {"id": 17, "email": "account@example.com", "extra_json": {"account_password": "original-password"}}
                route = Mock(proxy_url="http://proxy.example", provider="unit", region="JP", mode="pool")
                route.public_dict.return_value = {"network_route": "proxy"}
                def browser_action(_email, **kwargs):
                    self.assertIs(session, kwargs["password_recovery"])
                    if confirmed:
                        session.checkpoint = SimpleNamespace(state="confirmed", password="private-candidate")
                    if saved:
                        account.update(access_token="fixture-at", extra_json={
                            "account_password": "private-candidate", "account_password_state": "confirmed",
                        })
                    # The real browser invokes the setup action after login;
                    # a checkpoint alone is not a completed password step.
                    kwargs["action"](Mock(), {})
                with (
                    tempfile.TemporaryDirectory() as directory,
                    patch.object(retry_service.db, "get_account_by_email", return_value=account),
                    patch(
                        "core.storage.accounts.password_recovery.has_manual_password_change_checkpoint",
                        return_value=False,
                    ),
                    patch.object(retry_service.db, "update_account_login_password") as legacy_write,
                    patch.object(retry_service.account_task_store, "get_task", return_value={}),
                    patch.object(retry_service.account_task_store, "append_event"),
                    patch.object(retry_service, "check_stop_requested"),
                    patch("config.reload_all"),
                    patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
                    patch.object(password_recovery, "PasswordRecoverySession", return_value=session) as factory,
                    patch.object(roxy_codex_oauth, "run_roxy_chatgpt_account_action", side_effect=browser_action),
                ):
                    result = retry_service.run_twofa_worker(
                        "account@example.com", target_log_path=Path(directory) / "action.log", task_id=0,
                        steps={"password"}, manage_task=False, clear_log=False, force_password_reset=True,
                        execution_fence={"run_id": 702, "execution_id": "current-worker", "lease_token": "current-lease"},
                    )
                self.assertEqual(confirmed and saved, result["ok"])
                self.assertEqual(confirmed and saved, result["step_results"]["password"]["ok"])
                self.assertEqual("current-lease", factory.call_args.kwargs["operation_lease_token"])
                session.resume.assert_called_once()
                legacy_write.assert_not_called()

    def test_manual_recovery_owner_requires_current_operation_lease(self):
        fence = {"run_id": 702, "execution_id": "current-worker", "lease_token": "current-lease"}
        owner = retry_service._manual_password_recovery_owner("account@example.com", 17, fence)
        self.assertEqual({
            "email": "account@example.com", "account_id": 17, "purpose": "manual",
            "operation_run_id": 702, "operation_execution_id": "current-worker",
            "operation_lease_token": "current-lease", "attempt_id": None,
            "registration_run_id": None, "registration_execution_id": None,
        }, owner)
        with self.assertRaisesRegex(RuntimeError, "password_recovery_owner_missing"):
            retry_service._manual_password_recovery_owner(
                "account@example.com", 17, {"run_id": 702, "execution_id": "current-worker"},
            )

    def test_manual_change_handler_passes_real_execution_fence_to_worker(self):
        fence = {"run_id": 702, "execution_id": "current-worker", "lease_token": "current-lease"}
        settings = {"password_change_refresh_before_reset": False}
        context = SimpleNamespace(
            run={"data": {"steps": ["password"]}}, task_type="password_change", config_snapshot={},
            account_id=17, task_id=701, run_id=702, email="account@example.com",
            report=Mock(), finished=False, last_result=None, execution_fence=fence,
            lease=Mock(return_value=nullcontext()), remote_request_started=Mock(),
            remote_request_receipt=Mock(), finish=Mock(),
        )
        with (
            patch.object(operation_settings, "completion_settings_from_snapshot", return_value=settings),
            patch.object(runtime.codex_retry_service, "run_twofa_worker", return_value={
                "ok": True, "status": "success",
            }) as worker,
            patch.object(operation_results, "account_setup_receipt", return_value=("confirmed", {})),
        ):
            result = runtime._handle_native_account_setup(context)
        self.assertEqual("success", result.status)
        self.assertEqual(fence, worker.call_args.kwargs["execution_fence"])
        self.assertEqual(settings, worker.call_args.kwargs["execution_settings"])

    def test_manual_change_handler_passes_frozen_replay_mode_to_worker_settings(self):
        fence = {"run_id": 702, "execution_id": "current-worker", "lease_token": "current-lease"}
        context = SimpleNamespace(
            run={"data": {"steps": ["password"], "replay_mode": "strict"}},
            task_type="password_change", config_snapshot={},
            account_id=17, task_id=701, run_id=702, email="account@example.com",
            report=Mock(), finished=False, last_result=None, execution_fence=fence,
            lease=Mock(return_value=nullcontext()), remote_request_started=Mock(),
            remote_request_receipt=Mock(), finish=Mock(),
        )
        with (
            patch.object(operation_settings, "completion_settings_from_snapshot", return_value={}),
            patch.object(runtime.codex_retry_service, "run_twofa_worker", return_value={
                "ok": True, "status": "success",
            }) as worker,
            patch.object(operation_results, "account_setup_receipt", return_value=("confirmed", {})),
        ):
            runtime._handle_native_account_setup(context)
        self.assertEqual("strict", worker.call_args.kwargs["execution_settings"]["replay_mode"])

    def test_password_reset_calls_confirmed_checkpoint_only_after_relogin(self):
        driver = Mock()
        target = object()
        continue_target = object()
        confirmed = Mock()
        with (
            patch.object(roxy_codex_oauth, "_forgot_password_target", return_value=target),
            patch.object(roxy_codex_oauth, "_human_click"),
            patch.object(roxy_codex_oauth, "_wait_for_reset_route", return_value=True),
            patch.object(roxy_codex_oauth, "_reset_continue_target", return_value=continue_target),
            patch.object(roxy_codex_oauth, "_wait_for_reset_otp_page", return_value=True),
            patch.object(roxy_codex_oauth, "_wait_for_fresh_email_otp", return_value="123456"),
            patch.object(roxy_codex_oauth, "_wait_for_otp_input"),
            patch.object(roxy_codex_oauth, "_clear_otp_inputs"),
            patch.object(roxy_codex_oauth, "_type_otp"),
            patch.object(roxy_codex_oauth, "_click_if_present", return_value=True),
            patch.object(roxy_codex_oauth, "_wait_for_reset_password_form", return_value="accepted"),
            patch.object(roxy_codex_oauth, "_submit_reset_password_and_wait"),
            patch.object(roxy_codex_oauth, "_relogin_after_password_reset"),
            patch.object(roxy_codex_oauth, "human_delay"),
            patch("core.auth.browser.selenium_auth.registration_password", return_value="New!Password123"),
        ):
            self.assertTrue(
                roxy_codex_oauth._reset_password_via_email(
                    driver,
                    "account@example.com",
                    Mock(),
                    on_password_confirmed=confirmed,
                )
            )

        confirmed.assert_called_once_with("New!Password123")

    def test_force_password_login_enters_reset_even_when_local_password_exists(self):
        driver = Mock()
        with (
            patch.object(roxy_codex_oauth, "_login_challenge_state", return_value={"url": "https://auth.openai.com/log-in/password", "inputs": [], "errors": []}),
            patch.object(roxy_codex_oauth, "_is_login_password_page", return_value=True),
            patch.object(roxy_codex_oauth, "_reset_password_via_email", return_value=True) as reset,
        ):
            result = roxy_codex_oauth.complete_openai_login_challenge(
                driver,
                "account@example.com",
                "old-password",
                "",
                timeout=2,
                otp_provider=Mock(),
                force_password_reset=True,
            )

        self.assertEqual("advanced", result)
        reset.assert_called_once()

    def test_change_queue_uses_distinct_task_type_and_force_flag(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        account = {"id": 17, "email": "account@example.com", "account_status": "active"}
        with (
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(
                runtime.account_task_store,
                "submit_durable_operation",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "reused": False,
                    "task_id": 701,
                    "run_id": 702,
                    "status": "queued",
                },
            ) as submit,
        ):
            result = context.enqueue_account_setup(
                17,
                trigger="manual_account_password_change",
                steps={"password"},
                task_type="password_change",
                operation="password_change",
            )

        self.assertTrue(result["accepted"])
        self.assertEqual("password_change", submit.call_args.kwargs["task_type"])
        self.assertTrue(submit.call_args.kwargs["data"]["force_password_reset"])
        self.assertFalse(submit.call_args.kwargs["data"]["force_twofa_change"])

    def test_change_queue_freezes_replay_mode(self):
        from core.accounts import operation_coordinator

        account = {"id": 17, "email": "account@example.com", "account_status": "active"}
        with (
            patch.object(operation_coordinator.db, "get_account", return_value=account),
            patch.object(operation_coordinator.db, "account_is_deactivated", return_value=False),
            patch.object(operation_coordinator, "_runtime_execution_settings",
                         return_value=({}, (), {"password_driver": "protocol"})),
            patch("core.runtime.capabilities.account_setup_unavailable", return_value=None),
            patch.object(
                operation_coordinator.account_task_store,
                "submit_durable_operation",
                return_value={"accepted": True, "task_id": 701, "run_id": 702, "status": "queued"},
            ) as submit,
        ):
            result = operation_coordinator.enqueue_account_setup(
                17, steps={"password"}, task_type="password_change",
                operation="password_change", replay_mode="strict",
            )

        self.assertTrue(result["accepted"])
        self.assertEqual("strict", submit.call_args.kwargs["data"]["replay_mode"])

    def test_runtime_forwards_only_explicit_non_auto_replay_mode(self):
        context = runtime.WebUIContext(Flask("test-runtime-replay"), logging.getLogger("test-runtime-replay"))
        with (
            patch("config.account.completion_settings", return_value={}),
            patch.object(runtime, "_runtime_execution_settings", return_value=({}, (), {})),
            patch.object(runtime, "_register_runtime_handlers"),
            patch("core.accounts.operation_coordinator.enqueue_account_setup", return_value={"accepted": True}) as enqueue,
        ):
            context.enqueue_account_setup(
                17, steps={"password"}, task_type="password_change",
                operation="password_change", replay_mode="auto",
            )
            self.assertNotIn("replay_mode", enqueue.call_args.kwargs)
            context.enqueue_account_setup(
                17, steps={"password"}, task_type="password_change",
                operation="password_change", replay_mode="strict",
            )
            self.assertEqual("strict", enqueue.call_args.kwargs["replay_mode"])

    def test_action_route_rejects_replay_mode_for_non_password_change(self):
        from webui.routes.accounts import create_accounts_blueprint

        app = Flask("test-replay-mode-route")
        context = runtime.WebUIContext(app, logging.getLogger("test-replay-mode-route"))
        context.enqueue_account_setup = Mock()
        app.register_blueprint(create_accounts_blueprint(context))
        response = app.test_client().post(
            "/api/accounts/17/action",
            json={"action": "twofa_change", "replay_mode": "strict"},
        )

        self.assertEqual(400, response.status_code)
        context.enqueue_account_setup.assert_not_called()

    def test_change_task_types_have_progress_templates(self):
        self.assertEqual(
            ["network", "browser", "authenticate", "set_password", "password_completion", "result"],
            [step["id"] for step in task_progress._template("password_change")],
        )
        self.assertEqual(
            ["network", "browser", "authenticate", "set_twofa", "result"],
            [step["id"] for step in task_progress._template("twofa_change")],
        )
        self.assertEqual(
            ["network", "browser", "authenticate", "set_twofa", "result"],
            [
                step["id"]
                for step in task_progress._template(
                    "twofa_change",
                    {"result_summary": {"planned_steps": ["twofa"]}},
                )
            ],
        )

    def test_historical_change_task_retries_same_force_operation(self):
        context = runtime.WebUIContext(Flask("test-runtime"), logging.getLogger("test-runtime"))
        task = {"id": 701, "status": "failed", "task_type": "twofa_change", "account_id": 17}
        account = {"id": 17, "email": "account@example.com", "account_status": "active"}
        with (
            patch.object(runtime.account_task_store, "get_task", return_value=task),
            patch.object(runtime.db, "get_account", return_value=account),
            patch.object(
                runtime.account_task_store,
                "submit_durable_operation",
                return_value={
                    "accepted": True,
                    "busy": False,
                    "reused": False,
                    "task_id": 702,
                    "run_id": 703,
                    "status": "queued",
                },
            ) as submit,
        ):
            result = context.retry_account_task_result(701)

        self.assertEqual(202, result[1])
        self.assertTrue(submit.call_args.kwargs["data"]["force_twofa_change"])
        self.assertFalse(submit.call_args.kwargs["data"]["force_password_reset"])

    def test_change_bulk_submits_the_full_selection_without_a_count_limit(self):
        from core.accounts import bulk_submission
        from webui.routes.accounts import create_accounts_blueprint

        app = Flask("test-account-change-route")
        context = runtime.WebUIContext(app, logging.getLogger("test-account-change-route"))
        app.register_blueprint(create_accounts_blueprint(context))
        for action in ("password_change", "password_reset", "twofa_change"):
            for count in (21, 501):
                ids = list(range(1, count + 1))
                with self.subTest(action=action, count=count), patch.object(
                    bulk_submission, "submit_accounts", return_value={
                        "accepted": True, "started_count": count, "skipped": [],
                    },
                ) as submit:
                    response = app.test_client().post(
                        "/api/accounts/action-bulk", json={"action": action, "account_ids": ids},
                    )

                    self.assertEqual(202, response.status_code)
                    self.assertEqual(count, response.get_json()["started_count"])
                    submit.assert_called_once_with(
                        ids, operation=action, trigger=f"manual_account_{action}_bulk",
                    )

    def test_force_twofa_reconfigure_disables_existing_toggle_before_enrollment(self):
        driver = Mock()
        enabled_toggle = Mock()
        enabled_toggle.get_attribute.return_value = "true"
        disabled_toggle = Mock()
        disabled_toggle.get_attribute.return_value = "false"
        totp_field = Mock()
        verify_button = Mock()
        disabled = Mock()
        secret = "JBSWY3DPEHPK3PXP"
        with (
            patch.object(roxy_registration, "_open_chatgpt_security_settings", return_value=enabled_toggle),
            patch.object(roxy_registration, "_disable_roxy_2fa") as disable,
            patch.object(
                roxy_registration,
                "_first_visible_css",
                side_effect=lambda _driver, selector: enabled_toggle if selector == '[data-testid="mfa-authenticator-toggle"]' else None,
            ),
            patch.object(roxy_registration, "_wait_mfa_enrollment_step", return_value=("totp", totp_field)),
            patch.object(roxy_registration, "_manual_totp_secret", return_value=secret),
            patch.object(roxy_registration, "_human_type_text"),
            patch.object(roxy_registration, "_button_after_input", return_value=verify_button),
            patch.object(roxy_registration, "_human_click"),
            patch.object(roxy_registration, "_check_manual_stop"),
            patch.object(roxy_registration.time, "sleep"),
        ):
            result = roxy_registration.setup_roxy_2fa(
                driver,
                "account@example.com",
                existing_secret="OLDSECRET123",
                force_reconfigure=True,
                on_disabled=disabled,
            )

        self.assertEqual(secret, result)
        disable.assert_called_once_with(driver, enabled_toggle)
        disabled.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
