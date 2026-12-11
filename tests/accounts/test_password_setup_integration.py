"""纯协议补密码的执行、准入和持久任务接入。"""

import os
import unittest
from unittest.mock import patch

from core.accounts.completion import completion_plan
from core.operations.stages import flow_for
from core.runtime.capabilities import account_setup_unavailable
from webui import runtime
from tests.accounts.password_setup_fixture import PasswordSetupFixture


class PasswordSetupIntegrationTests(PasswordSetupFixture, unittest.TestCase):
    def test_native_password_worker_writes_each_log_record_once(self):
        records = []
        result, *_ = self.run_setup(log_records=records)
        self.assertTrue(result["ok"], result)
        notices = [row for row in records if row.get("message") == "fixture wait notice"]
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["task_id"], 81)
        self.assertEqual(notices[0]["run_id"], 51)

    def test_protocol_password_setup_completes_without_browser_and_passes_fence(self):
        result, actions, account, fence = self.run_setup()
        self.assertTrue(result["ok"], result)
        self.assertFalse(result["browser_opened"])
        self.assertEqual("protocol", result["password_driver"])
        self.assertEqual([("password", "fixture@example.test", "http://fixture.proxy:8080", fence)], actions)
        self.assertEqual("fixture-password", account["extra_json"]["account_password"])

    def test_protocol_password_precedes_twofa_with_refreshed_token(self):
        result, actions, _account, _fence = self.run_setup(steps={"password", "twofa"})
        self.assertTrue(result["ok"], result)
        self.assertEqual(["password", "twofa"], [item[0] for item in actions])
        self.assertEqual("fixture-new-at", actions[1][1])
        self.assertTrue(result["password_setup"]["ok"])
        self.assertTrue(result["twofa_setup"]["ok"])
        self.assertFalse(result["browser_opened"])

    def test_plan_plus_protocol_twofa_keeps_protocol_route(self):
        result, actions, _account, _fence = self.run_setup(steps={"plan_check", "twofa"})
        self.assertEqual(["plan", "twofa"], [item[0] for item in actions])
        self.assertTrue(result["ok"], result)
        self.assertFalse(result["browser_opened"])

    def test_completion_accepts_historical_password_and_plan_driver_aliases(self):
        for password_driver, plan_driver in ((" roxybrowser ", " API "), ("BROWSER", "http")):
            with self.subTest(password_driver=password_driver, plan_driver=plan_driver):
                result, actions, *_ = self.run_setup(
                    steps={"password", "plan_check"},
                    password_driver=password_driver,
                    plan_driver=plan_driver,
                )
                self.assertTrue(result["ok"], result)
                self.assertEqual([("plan",), ("browser",)], actions)

    def test_plan_failure_keeps_password_and_twofa_results(self):
        result, actions, _account, _fence = self.run_setup(steps={"plan_check", "password", "twofa"}, plan_ok=False)
        self.assertEqual(["plan", "password", "twofa"], [item[0] for item in actions])
        self.assertEqual("partial_success", result["status"])
        self.assertFalse(result["plan_check"]["ok"])
        self.assertTrue(result["password_setup"]["ok"])
        self.assertTrue(result["twofa_setup"]["ok"])

    def test_password_rejection_keeps_completed_twofa_visible(self):
        result, actions, _account, _fence = self.run_setup(steps={"password", "twofa"}, password_ok=False)
        self.assertEqual(["password", "twofa"], [item[0] for item in actions])
        self.assertFalse(result["ok"])
        self.assertEqual("partial_success", result["status"])
        self.assertFalse(result["password_setup"]["ok"])
        self.assertTrue(result["twofa_setup"]["ok"])

    def test_confirmed_deactivation_is_saved_before_stopping_twofa(self):
        result, actions, account, _fence = self.run_setup(
            steps={"password", "twofa"},
            password_ok=False,
            password_status="deactivated",
        )
        self.assertEqual(["password"], [item[0] for item in actions])
        self.assertEqual("deactivated", result["status"])
        self.assertTrue(result["account_status_persisted"])
        self.assertEqual("deactivated", account["account_status"])
        self.assertEqual("not_executed", result["twofa_setup"]["status"])
        state, _detail = runtime._account_setup_receipt(42, "fixture@example.test", {"password", "twofa"}, result)
        self.assertEqual("not_submitted", state)

    def test_stop_after_password_commit_keeps_confirmed_password_and_skips_twofa(self):
        result, actions, account, _fence = self.run_setup(steps={"password", "twofa"}, stop_after_password=True)
        self.assertEqual(["password"], [item[0] for item in actions])
        self.assertEqual("partial_success", result["status"])
        self.assertTrue(result["password_setup"]["ok"])
        self.assertEqual("confirmed", result["password_setup"]["remote_receipt_state"])
        self.assertEqual("not_executed", result["twofa_setup"]["status"])
        with patch.object(runtime.db, "get_account", return_value=account):
            state, _detail = runtime._account_setup_receipt(42, "fixture@example.test", {"password", "twofa"}, result)
        self.assertEqual("confirmed", state)

    def test_password_only_stop_after_commit_keeps_confirmed_success(self):
        result, actions, _account, _fence = self.run_setup(stop_after_password=True)
        self.assertEqual(["password"], [item[0] for item in actions])
        self.assertTrue(result["ok"])
        self.assertTrue(result["stop_requested"])
        self.assertEqual("success", result["status"])

    def test_password_rejection_keeps_failed_status_and_successful_plan(self):
        result, actions, _account, _fence = self.run_setup(steps={"plan_check", "password"}, password_ok=False)
        self.assertEqual(["plan", "password"], [item[0] for item in actions])
        self.assertEqual("failed", result["status"])
        self.assertTrue(result["plan_check"]["ok"])
        self.assertFalse(result["password_setup"]["ok"])

    def test_twofa_failure_keeps_completed_password_visible(self):
        result, actions, account, _fence = self.run_setup(steps={"password", "twofa"}, twofa_ok=False)
        self.assertEqual(["password", "twofa"], [item[0] for item in actions])
        self.assertFalse(result["ok"])
        self.assertEqual("failed", result["status"])
        self.assertTrue(result["password_setup"]["ok"])
        self.assertFalse(result["twofa_setup"]["ok"])
        self.assertIn("account_password", account["extra_json"])

    def test_twofa_browser_fallback_respects_existing_switch(self):
        result, actions, _account, _fence = self.run_setup(steps={"password", "twofa"}, twofa_ok=False, fallback=True)
        self.assertEqual(["password", "twofa", "browser"], [item[0] for item in actions])
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["browser_opened"])
        self.assertTrue(result["password_setup"]["ok"])

    def test_twofa_browser_fallback_does_not_repeat_protocol_password_work(self):
        result, actions, _account, _fence = self.run_setup(
            steps={"password", "twofa"},
            password_ok=False,
            twofa_ok=False,
            fallback=True,
            reset_enabled=True,
        )
        self.assertEqual(["password", "twofa", "browser"], [item[0] for item in actions])
        self.assertEqual("partial_success", result["status"])

    def test_protocol_password_admission_works_without_browser(self):
        with (
            patch.dict(os.environ, {"TURB_BROWSER_ENABLED": "false"}),
            patch(
                "config.account.ACCOUNT_2FA_BROWSER_FALLBACK_ENABLED",
                False,
            ),
        ):
            self.assertIsNone(account_setup_unavailable({"password"}, {"password_driver": "protocol"}))
            self.assertIsNone(
                account_setup_unavailable(
                    {"password", "twofa"},
                    {"password_driver": "protocol", "twofa_driver": "protocol"},
                )
            )
            self.assertIsNotNone(account_setup_unavailable({"password"}, {"password_driver": "roxy"}))
            self.assertIsNone(
                account_setup_unavailable(
                    {"password"},
                    {"password_driver": "protocol"},
                    force_password_reset=True,
                )
            )

    def test_forced_password_change_uses_protocol_reset_without_browser(self):
        result, actions, _account, _fence = self.run_setup(force_reset=True)
        self.assertTrue(result["ok"], result)
        self.assertFalse(result["browser_opened"])
        self.assertEqual("confirmed", result["password_reset"])
        self.assertEqual("protocol", result["password_driver"])
        self.assertEqual(
            [("password_reset", "fixture@example.test", "http://fixture.proxy:8080", _fence, False)],
            actions,
        )

    def test_forced_password_change_keeps_browser_path_for_roxy(self):
        result, actions, _account, _fence = self.run_setup(
            force_reset=True,
            password_driver="roxy",
        )
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["browser_opened"])
        self.assertEqual([("browser",)], actions)

    def test_browser_missing_entry_cache_does_not_block_protocol_password(self):
        account = {
            "access_token": "fixture-at",
            "extra_json": {
                "account_password_capability": {
                    "reason": "password_settings_entry_unavailable",
                    "evidence": "stable_settings_page",
                }
            },
        }
        settings = {
            "password_enabled": True,
            "password_driver": "protocol",
            "twofa_enabled": False,
            "plan_check_enabled": False,
            "codex_enabled": False,
        }
        plan = completion_plan(account, settings)
        self.assertEqual(["password"], plan["missing_steps"])
        self.assertEqual([], plan["blocked"])

    def test_mailbox_password_is_not_openai_password_in_planning_or_receipt(self):
        account = {"access_token": "fixture-at", "password": "fixture-mailbox-password"}
        plan = completion_plan(
            account,
            {
                "password_driver": "protocol",
                "password_enabled": True,
                "plan_check_enabled": False,
                "twofa_enabled": False,
                "codex_enabled": False,
            },
        )
        self.assertEqual(["password"], plan["missing_steps"])
        with patch.object(runtime.db, "get_account", return_value=account):
            confirmed, checks = runtime._account_setup_readback(42, "fixture@example.test", {"password"}, {})
        self.assertFalse(confirmed)
        self.assertEqual({"password": False}, checks)

    def test_protocol_password_progress_omits_browser_but_keeps_authentication(self):
        flow = flow_for("password_setup", {"data": {"config_snapshot": {"password_driver": "protocol"}}})
        self.assertEqual(["network", "authenticate", "set_password", "result"], [item["id"] for item in flow])
