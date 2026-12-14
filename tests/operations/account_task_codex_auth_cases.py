"""账号补全的失败分支与会话保存回归。"""
import json
from unittest.mock import call, patch
from core.codex import retry_service as codex_retry_service
from core.auth.challenge import PasswordSetupUnsupportedError


class CodexAuthCases:
    def test_account_setup_continues_twofa_when_password_step_fails(self):
        secret = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
        account = {
            "id": 9,
            "email": "a@example.com",
            "access_token": "saved-token",
            "totp_secret": "",
            "extra_json": "{}",
        }
        setup_order = []

        def fail_password(_driver, _email, _password, **_kwargs):
            setup_order.append("password")
            raise RuntimeError("password page unavailable")

        def setup_twofa(_driver, _email, *, on_secret, existing_secret=None):
            setup_order.append("twofa")
            on_secret(secret)
            return secret

        with (
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.db, "update_account_totp_secret", return_value=True),
            patch.object(codex_retry_service.db, "update_account_twofa_status", return_value=True),
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch("config.twofa.get_twofa_driver", return_value="browser"),
            patch("core.auth.browser.selenium_auth.registration_password", return_value="AccountPassword!123"),
            patch("core.auth.browser.selenium_auth.set_login_password", side_effect=fail_password),
            patch("core.auth.browser.selenium_auth.setup_roxy_2fa", side_effect=setup_twofa),
        ):
            setup = codex_retry_service._build_roxy_account_setup("a@example.com", 101)
            with self.assertRaisesRegex(RuntimeError, "账号密码"):
                setup(object())

        self.assertEqual(setup_order, ["password", "twofa"])


    def test_account_setup_continues_twofa_when_password_is_unsupported(self):
        secret = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
        account = {
            "id": 9,
            "email": "a@example.com",
            "access_token": "saved-token",
            "totp_secret": "",
            "extra_json": "{}",
        }
        setup_order = []

        def unsupported_password(_driver, _email, _password, **_kwargs):
            setup_order.append("password")
            raise PasswordSetupUnsupportedError("eligible=false")

        def setup_twofa(_driver, _email, *, on_secret, existing_secret=None):
            setup_order.append("twofa")
            self.assertIsNone(existing_secret)
            on_secret(secret)
            return secret

        with (
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.db, "update_account_password_capability", return_value=True),
            patch.object(codex_retry_service.db, "update_account_totp_secret", return_value=True),
            patch.object(codex_retry_service.db, "update_account_twofa_status", return_value=True),
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch("config.twofa.get_twofa_driver", return_value="browser"),
            patch("core.auth.browser.selenium_auth.registration_password", return_value="AccountPassword!123"),
            patch("core.auth.browser.selenium_auth.set_login_password", side_effect=unsupported_password),
            patch("core.auth.browser.selenium_auth.setup_roxy_2fa", side_effect=setup_twofa),
        ):
            setup = codex_retry_service._build_roxy_account_setup("a@example.com", 101)
            self.assertTrue(setup(object()))

        self.assertEqual(setup_order, ["password", "twofa"])


    def test_missing_password_entry_is_unsupported_and_twofa_continues(self):
        secret = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
        account = {
            "id": 9,
            "email": "a@example.com",
            "access_token": "saved-token",
            "totp_secret": "",
            "extra_json": "{}",
        }
        setup_order = []

        def missing_password_entry(_driver, _email, _password, **_kwargs):
            setup_order.append("password")
            raise RuntimeError("账号设置中未找到“Add password/设置密码”入口")

        def setup_twofa(_driver, _email, *, on_secret, existing_secret=None):
            setup_order.append("twofa")
            self.assertIsNone(existing_secret)
            on_secret(secret)
            return secret

        with (
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.db, "update_account_password_capability", return_value=True) as save_capability,
            patch.object(codex_retry_service.db, "update_account_totp_secret", return_value=True),
            patch.object(codex_retry_service.db, "update_account_twofa_status", return_value=True),
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch("config.twofa.get_twofa_driver", return_value="browser"),
            patch("core.auth.browser.selenium_auth.registration_password", return_value="AccountPassword!123"),
            patch("core.auth.browser.selenium_auth.set_login_password", side_effect=missing_password_entry),
            patch("core.auth.browser.selenium_auth.setup_roxy_2fa", side_effect=setup_twofa),
        ):
            setup = codex_retry_service._build_roxy_account_setup("a@example.com", 101)
            self.assertTrue(setup(object()))

        save_capability.assert_called_once_with(
            "a@example.com",
            eligible=False,
            reason="password_settings_entry_unavailable",
            evidence="stable_settings_page",
        )
        self.assertEqual(setup_order, ["password", "twofa"])


    def test_account_setup_persists_fresh_session_before_reporting_success(self):
        pending = {
            "id": 9,
            "email": "a@example.com",
            "access_token": "",
            "totp_secret": "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP",
            "extra_json": json.dumps({
                "account_password": "saved-password",
                "registration_checkpoint": "email_verification_pending",
            }),
        }
        completed = {**pending, "access_token": "fresh-chatgpt-token"}
        with (
            patch.object(codex_retry_service.db, "get_account_by_email", side_effect=[pending, completed]),
            patch.object(codex_retry_service.db, "update_account_session", return_value=True) as save_session,
            patch.object(codex_retry_service.account_task_store, "append_event") as append_event,
            patch("config.twofa.get_twofa_driver", return_value="browser"),
            patch("core.auth.browser.selenium_auth.set_login_password") as set_password,
        ):
            setup = codex_retry_service._build_roxy_account_setup("a@example.com", 101, include_password=False)
            self.assertFalse(setup(object(), {
                "accessToken": "fresh-chatgpt-token",
                "expires": "2026-09-01T00:00:00Z",
            }))

        save_session.assert_called_once_with(
            "a@example.com",
            "fresh-chatgpt-token",
            expires_at="2026-09-01T00:00:00Z",
            chatgpt_session={
                "accessToken": "fresh-chatgpt-token",
                "expires": "2026-09-01T00:00:00Z",
            },
        )
        self.assertTrue(any(call.kwargs.get("stage") == "token" for call in append_event.call_args_list))
        set_password.assert_not_called()
