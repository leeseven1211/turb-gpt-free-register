# -*- coding: utf-8 -*-
"""失效邮箱的浏览器登录与密码优先路由，不连接真实账号或数据库。"""
from __future__ import annotations

from contextlib import ExitStack
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch


EMAIL = "fixture@example.test"


class InvalidEmailBrowserLoginTests(unittest.TestCase):
    def _browser_otp_entry(self, *, invalid: bool, challenge_state="advanced"):
        from core.accounts.liveness.roxy import flow as roxy_liveness

        driver = MagicMock()
        stack = ExitStack()
        self.addCleanup(stack.close)
        stack.enter_context(patch("core.accounts.credentials.account_email_is_invalid", return_value=invalid, create=True))
        stack.enter_context(patch.object(roxy_liveness, "account_email_is_invalid", return_value=invalid, create=True))
        stack.enter_context(patch.object(roxy_liveness, "_open_standard_password_login", return_value=False))
        for name, value in (
            ("_page_account_unusable_code", ""),
            ("_type_email_address", None),
            ("_submit_email_step", None),
            ("_wait_email_submit_next_state", "otp"),
            ("_has_access_token", False),
            ("_is_login_password_page", False),
            ("_is_email_verification_page", True),
        ):
            stack.enter_context(patch.object(roxy_liveness, name, return_value=value))
        challenge = stack.enter_context(patch(
            "core.codex.roxy.oauth.complete_openai_login_challenge", return_value=challenge_state,
        ))
        return driver, roxy_liveness, challenge

    def test_browser_initial_otp_tries_saved_password_for_invalid_email(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=True)

        result = roxy_liveness._enter_existing_account_otp(
            driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
        )

        self.assertEqual("logged_in", result)
        challenge.assert_called_once_with(driver, EMAIL, "fixture-password", "fixture-secret", timeout=45,
                                          page_classifier=roxy_liveness._classify_at_login_page)

    def test_browser_unmarked_email_uses_offered_saved_password_before_waiting_for_mail(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=False)

        result = roxy_liveness._enter_existing_account_otp(
            driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
        )

        self.assertEqual("logged_in", result)
        challenge.assert_called_once_with(driver, EMAIL, "fixture-password", "fixture-secret", timeout=45,
                                          page_classifier=roxy_liveness._classify_at_login_page)
        roxy_liveness._open_standard_password_login.assert_not_called()

    def test_browser_unmarked_email_returns_to_mail_if_shared_challenge_still_requires_it(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=False, challenge_state="email_otp")
        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")
        challenge.side_effect = ["email_otp", "email_otp"]
        roxy_liveness._open_standard_password_login.return_value = True

        result = roxy_liveness._enter_existing_account_otp(
            driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
        )

        self.assertEqual("otp", result)
        self.assertEqual(2, challenge.call_count)
        roxy_liveness._open_standard_password_login.assert_called_once_with(driver)

    def test_browser_unmarked_email_with_saved_password_tries_standard_route_after_email_challenge(self):
        """普通邮箱已有密码时，邮箱挑战后尝试标准密码入口并完成登录。"""
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=False, challenge_state="email_otp")
        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")
        challenge.side_effect = ["email_otp", "advanced"]
        roxy_liveness._open_standard_password_login.return_value = True

        result = roxy_liveness._enter_existing_account_otp(
            driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
        )

        self.assertEqual("logged_in", result)
        roxy_liveness._open_standard_password_login.assert_called_once_with(driver)
        self.assertEqual(2, challenge.call_count)

    def test_browser_unmarked_email_propagates_password_probe_navigation_failure(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=False, challenge_state="email_otp")
        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")
        roxy_liveness._open_standard_password_login.side_effect = RuntimeError("密码入口导航失败")

        with self.assertRaisesRegex(RuntimeError, "密码入口导航失败"):
            roxy_liveness._enter_existing_account_otp(
                driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
            )
        challenge.assert_called_once()

    def test_browser_unmarked_email_without_password_keeps_mail_flow(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=False)

        result = roxy_liveness._enter_existing_account_otp(driver, EMAIL)

        self.assertEqual("otp", result)
        challenge.assert_not_called()
        roxy_liveness._open_standard_password_login.assert_not_called()

    def test_browser_without_offered_link_tries_standard_password_route_once(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=True)
        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")
        challenge.side_effect = ["email_otp", "advanced"]
        roxy_liveness._open_standard_password_login.return_value = True

        result = roxy_liveness._enter_existing_account_otp(
            driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
        )

        self.assertEqual("logged_in", result)
        roxy_liveness._open_standard_password_login.assert_called_once_with(driver)
        self.assertEqual(2, challenge.call_count)

    def test_browser_standard_password_route_still_requiring_otp_does_not_loop(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=True, challenge_state="email_otp")
        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")
        roxy_liveness._open_standard_password_login.return_value = True

        with self.assertRaises(RuntimeError) as caught:
            roxy_liveness._enter_existing_account_otp(
                driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
            )

        self.assertEqual("password_login_unavailable", caught.exception.code)
        self.assertIs(caught.exception.not_submitted, True)
        roxy_liveness._open_standard_password_login.assert_called_once_with(driver)
        self.assertEqual(2, challenge.call_count)

    def test_browser_does_not_reopen_password_route_after_password_was_submitted(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=True)
        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")

        def password_then_email(*_args, **_kwargs):
            driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="password_submit")
            return "email_otp"

        challenge.side_effect = password_then_email
        with self.assertRaises(RuntimeError) as caught:
            roxy_liveness._enter_existing_account_otp(
                driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
            )

        self.assertEqual("email_verification_required", caught.exception.code)
        roxy_liveness._open_standard_password_login.assert_not_called()
        challenge.assert_called_once()

    def test_browser_standard_password_navigation_timeout_remains_not_submitted(self):
        from core.accounts.liveness.roxy import flow as roxy_module

        open_standard = roxy_module._open_standard_password_login
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=True, challenge_state="email_otp")
        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")
        roxy_liveness._open_standard_password_login.side_effect = open_standard
        with patch.object(roxy_liveness, "_safe_get", side_effect=TimeoutError("fixture-private-navigation")) as navigate:
            with self.assertRaisesRegex(TimeoutError, "fixture-private-navigation"):
                roxy_liveness._enter_existing_account_otp(
                    driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
                )

        navigate.assert_called_once()
        roxy_liveness._open_standard_password_login.assert_called_once_with(driver)
        challenge.assert_called_once()

    def test_browser_history_preserves_password_submission_after_otp_receipt_overwrites_current(self):
        driver, roxy_liveness, challenge = self._browser_otp_entry(invalid=True)
        initial = SimpleNamespace(endpoint_kind="email_submit")
        driver._browser_submission_receipt = initial
        driver._browser_submission_receipts = [initial]

        def password_then_otp(*_args, **_kwargs):
            # 当前回执可能被后续 OTP 覆盖，本轮历史仍能证明密码已经提交。
            password_receipt = SimpleNamespace(endpoint_kind="password_submit")
            otp_receipt = SimpleNamespace(endpoint_kind="otp_submit")
            driver._browser_submission_receipts.extend([password_receipt, otp_receipt])
            driver._browser_submission_receipt = otp_receipt
            return "email_otp"

        challenge.side_effect = password_then_otp
        with self.assertRaises(RuntimeError) as caught:
            roxy_liveness._enter_existing_account_otp(
                driver, EMAIL, password="fixture-password", totp_secret="fixture-secret",
            )

        self.assertEqual("email_verification_required", caught.exception.code)
        self.assertIs(caught.exception.not_submitted, False)
        roxy_liveness._open_standard_password_login.assert_not_called()
        challenge.assert_called_once()

    def test_browser_refresh_returns_fixed_code_without_password_or_when_mail_is_still_required(self):
        for password, initial_state, submitted_password, expected_code in (
            ("", "otp", False, "password_missing"),
            ("fixture-password", "otp", False, "password_login_unavailable"),
            ("fixture-password", "otp", True, "email_verification_required"),
            ("fixture-password", "login_password", True, "email_verification_required"),
        ):
            with self.subTest(initial_state=initial_state, expected_code=expected_code):
                driver, roxy_liveness, challenge = self._browser_otp_entry(
                    invalid=True, challenge_state="email_otp",
                )
                driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="email_submit")
                if submitted_password:
                    # 密码提交后仍需邮箱，与没有密码入口保留不同的外部原因码。
                    def complete_password(*_args, **_kwargs):
                        driver._browser_submission_receipt = SimpleNamespace(endpoint_kind="password_submit")
                        return "email_otp"

                    challenge.side_effect = complete_password
                opened = SimpleNamespace(profile_id="profile-fixture", account_bound=True)
                client = MagicMock()
                client.open_profile_for_account.return_value = opened
                with ExitStack() as stack:
                    for dependency in (
                        patch.object(roxy_liveness, "available", return_value=True),
                        patch.object(roxy_liveness, "RoxyBrowserClient", return_value=client),
                        patch.object(roxy_liveness, "_build_driver", return_value=driver),
                        patch.object(roxy_liveness, "_center_browser_window"),
                        patch.object(roxy_liveness, "_safe_get"),
                        patch.object(roxy_liveness, "_page_warmup"),
                        patch.object(roxy_liveness, "_maybe_accept"),
                        patch.object(roxy_liveness, "_wait_email_submit_next_state", return_value=initial_state),
                        patch.object(roxy_liveness, "_is_login_password_page", return_value=initial_state == "login_password"),
                        patch.object(roxy_liveness, "_quit_driver"),
                        patch("core.browser.roxy.profile_binding.account_profile_id_by_email", return_value="profile-fixture"),
                        patch("core.codex.roxy.oauth._account_login_credentials", return_value=(password, "fixture-secret")),
                        patch("core.browser.asset_policy.start_auth_asset_cache"),
                        patch("core.browser.asset_policy.stop_asset_cache"),
                        patch("core.browser.flow_policy.install_for_flow"),
                        patch("core.browser.traffic.finish_roxy_capture"),
                    ):
                        stack.enter_context(dependency)
                    complete_email = stack.enter_context(patch.object(roxy_liveness, "_complete_otp"))
                    fetch_session = stack.enter_context(patch.object(roxy_liveness, "_fetch_chatgpt_session"))
                    wait_for_mail = stack.enter_context(patch.object(roxy_liveness, "wait_for_otp"))

                    result = roxy_liveness.refresh_access_token(EMAIL, context_recorder=MagicMock())

                self.assertFalse(result["ok"])
                self.assertEqual("failed", result["status"])
                self.assertEqual(expected_code, result.get("error_code"))
                if not submitted_password:
                    self.assertIs(result["mutation_submitted"], False)
                    self.assertIs(result["action_dispatched"], False)
                complete_email.assert_not_called()
                wait_for_mail.assert_not_called()
                fetch_session.assert_not_called()
                if not password:
                    challenge.assert_not_called()
