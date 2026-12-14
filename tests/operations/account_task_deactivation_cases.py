"""已确认账号废号与异常传播回归。"""
import unittest
from unittest.mock import patch
from core.codex import retry_service as codex_retry_service
from core.auth.protocol.openai_auth import AccountUnusableError


class AccountCompletionDeactivationTests(unittest.TestCase):
    def test_confirmed_unusable_account_is_persisted_as_deactivated(self):
        with (
            patch.object(
                codex_retry_service.db,
                "get_account_by_email",
                return_value={"id": 192},
            ),
            patch.object(
                codex_retry_service.db,
                "mark_account_deactivated",
                return_value=True,
            ) as mark_deactivated,
        ):
            result = codex_retry_service._persist_account_deactivated(
                "account@example.com",
                AccountUnusableError("账号已废", error_code="account_deactivated"),
            )

        self.assertTrue(result)
        mark_deactivated.assert_called_once_with(
            192,
            reason="account_deactivated",
            source="account_setup",
        )

    def test_account_setup_preserves_confirmed_unusable_error(self):
        account = {
            "id": 192,
            "email": "account@example.com",
            "access_token": "saved-token",
            "totp_secret": "existing-totp",
            "extra_json": "{}",
        }
        dead = AccountUnusableError("账号已废", error_code="account_deactivated")
        with (
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch("config.twofa.get_twofa_driver", return_value="browser"),
            patch("core.auth.browser.selenium_auth.registration_password", return_value="Password!123"),
            patch("core.auth.browser.selenium_auth.set_login_password", side_effect=dead),
        ):
            setup = codex_retry_service._build_roxy_account_setup(
                "account@example.com", 101, include_twofa=False,
            )
            with self.assertRaises(AccountUnusableError):
                setup(object())

    def test_deactivated_operation_result_uses_stable_reason_code(self):
        with (
            patch.object(
                codex_retry_service.db,
                "get_account_by_email",
                return_value={"id": 192},
            ),
            patch.object(
                codex_retry_service.db,
                "mark_account_deactivated",
                return_value=True,
            ) as mark_deactivated,
        ):
            self.assertTrue(codex_retry_service._persist_account_deactivated_result(
                "account@example.com",
                {"status": "deactivated", "message": "账号已废（account_deactivated）"},
                source="codex_retry",
            ))

        mark_deactivated.assert_called_once_with(
            192,
            reason="account_deactivated",
            source="codex_retry",
        )

    def test_twofa_setup_preserves_confirmed_unusable_error(self):
        account = {
            "id": 192,
            "email": "account@example.com",
            "access_token": "saved-token",
            "totp_secret": "",
            "extra_json": "{}",
        }
        dead = AccountUnusableError("账号已废", error_code="account_deactivated")
        with (
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.db, "update_account_twofa_status", return_value=True),
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch("config.twofa.get_twofa_driver", return_value="browser"),
            patch("core.auth.browser.selenium_auth.setup_roxy_2fa", side_effect=dead),
        ):
            setup = codex_retry_service._build_roxy_twofa_setup(
                "account@example.com", 101, twofa_driver="browser",
            )
            with self.assertRaises(AccountUnusableError):
                setup(object())

    def test_protocol_mailbox_failure_does_not_fall_back_to_browser(self):
        self.assertFalse(
            codex_retry_service._should_browser_fallback_after_protocol_error(
                RuntimeError("ForwardIMAPError: 等待新的邮箱验证码超时")
            )
        )

    def test_other_protocol_failure_can_still_use_configured_browser_fallback(self):
        self.assertTrue(
            codex_retry_service._should_browser_fallback_after_protocol_error(
                RuntimeError("ProtocolV2AuthError: mfa_enroll_unauthorized")
            )
        )
