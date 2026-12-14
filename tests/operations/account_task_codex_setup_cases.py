"""Roxy 密码及 2FA 补全顺序回归。"""
import tempfile
from pathlib import Path
from unittest.mock import Mock, call, patch
from core.codex import retry_service as codex_retry_service


class CodexSetupCases:
    def test_roxy_retry_sets_missing_twofa_before_continuing_oauth(self):
        order = []
        secret = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
        account = {"id": 9, "email": "a@example.com", "totp_secret": ""}
        route = Mock(
            proxy_url="http://proxy.example",
            provider="test",
            region="AR",
            mode="pool",
        )
        route.public_dict.return_value = {
            "network_route": "test-route",
            "proxy_used": "http://proxy.example",
        }

        def setup_twofa(_driver, _email, *, on_secret, existing_secret=None):
            order.append("twofa")
            self.assertIsNone(existing_secret)
            on_secret(secret)
            return secret

        def run_roxy(_email, **kwargs):
            order.append("login")
            kwargs["before_oauth_setup"](object())
            order.append("oauth")
            return {"ok": True, "status": "success", "file_path": "/tmp/credential.json"}

        with (
            tempfile.TemporaryDirectory() as tempdir,
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.db, "update_account_session", return_value=True),
            patch.object(codex_retry_service.db, "update_account_totp_secret", return_value=True) as save_totp,
            patch.object(codex_retry_service.db, "update_account_twofa_status", return_value=True) as save_twofa_status,
            patch.object(codex_retry_service.db, "update_account_codex_status"),
            patch.object(codex_retry_service.account_task_store, "start_task"),
            patch.object(codex_retry_service.account_task_store, "get_task", return_value={}),
            patch.object(codex_retry_service.account_task_store, "append_event") as append_event,
            patch.object(codex_retry_service.account_task_store, "finish_task"),
            patch("config.reload_all"),
            patch("config.codex.CODEX_OAUTH_DRIVER", "roxy"),
            patch("config.twofa.get_twofa_driver", return_value="browser"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route) as acquire,
            patch("core.auth.browser.selenium_auth.setup_roxy_2fa", side_effect=setup_twofa),
            patch("core.codex.roxy.oauth.run_roxy_codex_oauth", side_effect=run_roxy),
        ):
            result = codex_retry_service._run_worker_legacy(
                "a@example.com",
                target_log_path=Path(tempdir) / "codex.log",
                task_id=101,
                task_trigger="manual",
            )

        self.assertTrue(result["ok"])
        self.assertEqual(order, ["login", "twofa", "oauth"])
        self.assertEqual(
            [item.kwargs["purpose"] for item in acquire.call_args_list],
            ["plan-check", "codex-oauth"],
        )
        self.assertEqual(
            save_totp.call_args_list,
            [
                call("a@example.com", secret, setup_pending=True),
                call("a@example.com", secret, setup_pending=False),
            ],
        )
        self.assertTrue(any(call.kwargs.get("stage") == "twofa_result" for call in append_event.call_args_list))
        save_twofa_status.assert_called_once_with("a@example.com", "success", "Authenticator 2FA 已启用")
        self.assertEqual(route.release.call_count, 2)
        route.release.assert_has_calls([
            call(reason="plan-check-a@example.com"),
            call(reason="codex-oauth-a@example.com"),
        ])


    def test_roxy_retry_uses_protocol_twofa_when_configured(self):
        secret = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
        account = {"id": 9, "email": "a@example.com", "totp_secret": ""}
        route = Mock(proxy_url="http://proxy.example", provider="test", region="AR", mode="pool")
        route.public_dict.return_value = {
            "network_route": "test-route",
            "proxy_used": "http://proxy.example",
        }

        def setup_protocol(_driver, _email, _session, access_token, *, on_secret, existing_secret=None):
            self.assertEqual(access_token, "fresh-chatgpt-token")
            self.assertIsNone(existing_secret)
            on_secret(secret)
            return secret, False

        def run_roxy(_email, **kwargs):
            kwargs["before_oauth_setup"](object())
            return {"ok": True, "status": "success", "file_path": "/tmp/credential.json"}

        with (
            tempfile.TemporaryDirectory() as tempdir,
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.db, "update_account_session", return_value=True),
            patch.object(codex_retry_service.db, "update_account_totp_secret", return_value=True) as save_totp,
            patch.object(codex_retry_service.db, "update_account_twofa_status", return_value=True),
            patch.object(codex_retry_service.db, "update_account_codex_status"),
            patch.object(codex_retry_service.account_task_store, "start_task"),
            patch.object(codex_retry_service.account_task_store, "get_task", return_value={}),
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch.object(codex_retry_service.account_task_store, "finish_task"),
            patch("config.reload_all"),
            patch("config.codex.CODEX_OAUTH_DRIVER", "roxy"),
            patch("config.twofa.get_twofa_driver", return_value="protocol"),
            patch("core.proxy.account_routes.acquire_account_proxy", return_value=route),
            patch("core.auth.browser.selenium_auth.fetch_chatgpt_session", return_value={"accessToken": "fresh-chatgpt-token"}),
            patch("core.auth.protocol.session.BrowserSession"),
            patch("core.auth.browser.selenium_auth.setup_protocol_2fa_with_browser_fallback", side_effect=setup_protocol),
            patch("core.codex.roxy.oauth.run_roxy_codex_oauth", side_effect=run_roxy),
        ):
            result = codex_retry_service._run_worker_legacy(
                "a@example.com",
                target_log_path=Path(tempdir) / "codex.log",
                task_id=101,
                task_trigger="manual",
            )

        self.assertTrue(result["ok"])
        self.assertEqual(
            save_totp.call_args_list,
            [
                call("a@example.com", secret, setup_pending=True),
                call("a@example.com", secret, setup_pending=False),
            ],
        )


    def test_account_setup_runs_password_and_protocol_twofa_serially_on_shared_browser(self):
        secret = "JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP"
        account = {
            "id": 9,
            "email": "a@example.com",
            "access_token": "saved-token",
            "totp_secret": "",
            "extra_json": "{}",
        }
        setup_order = []

        def set_password(_driver, _email, _password, *, on_password_prepared=None, on_password_submitted=None):
            setup_order.append("password")
            if on_password_prepared is not None:
                on_password_prepared(_password)
            if on_password_submitted is not None:
                on_password_submitted(_password)

        def setup_protocol(_driver, _email, _session, access_token, *, on_secret, existing_secret=None):
            self.assertEqual(access_token, "fresh-chatgpt-token")
            self.assertIsNone(existing_secret)
            setup_order.append("twofa")
            on_secret(secret)
            return secret, False

        with (
            patch.object(codex_retry_service.db, "get_account_by_email", return_value=account),
            patch.object(codex_retry_service.db, "update_account_session", return_value=True),
            patch.object(codex_retry_service.db, "update_account_login_password", return_value=True),
            patch.object(codex_retry_service.db, "update_account_password_capability", return_value=True),
            patch.object(codex_retry_service.db, "update_account_totp_secret", return_value=True) as save_totp,
            patch.object(codex_retry_service.db, "update_account_twofa_status", return_value=True),
            patch.object(codex_retry_service.account_task_store, "append_event"),
            patch("config.twofa.get_twofa_driver", return_value="protocol"),
            patch("core.auth.browser.selenium_auth.registration_password", return_value="AccountPassword!123"),
            patch("core.auth.browser.selenium_auth.set_login_password", side_effect=set_password),
            patch("core.auth.browser.selenium_auth.fetch_chatgpt_session", return_value={"accessToken": "fresh-chatgpt-token"}),
            patch("core.auth.protocol.session.BrowserSession"),
            patch("core.auth.browser.selenium_auth.setup_protocol_2fa_with_browser_fallback", side_effect=setup_protocol),
        ):
            setup = codex_retry_service._build_roxy_account_setup(
                "a@example.com", 101, proxy="http://proxy.example"
            )
            self.assertTrue(setup(object()))

        self.assertEqual(
            save_totp.call_args_list,
            [
                call("a@example.com", secret, setup_pending=True),
                call("a@example.com", secret, setup_pending=False),
            ],
        )
        self.assertEqual(setup_order, ["password", "twofa"])
