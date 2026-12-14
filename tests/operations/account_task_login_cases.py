"""账号操作登录上下文与会话回传回归。"""
import unittest
from unittest.mock import Mock, patch
from core.codex.roxy import oauth as roxy_codex_oauth


class AccountActionLoginTests(unittest.TestCase):
    def test_about_you_is_completed_and_session_is_passed_to_action(self):
        opened = Mock(profile_id="profile-1")
        driver = Mock(current_url="https://auth.openai.com/about-you")
        client = Mock()
        client.open_profile_for_account.return_value = opened
        data_saver = Mock()
        session = {"accessToken": "fresh-token", "expires": "2026-09-01T00:00:00Z"}
        action = Mock(return_value=True)
        stages = []
        with (
            patch.object(roxy_codex_oauth, "RoxyBrowserClient", return_value=client),
            patch.object(roxy_codex_oauth, "_build_driver", return_value=driver),
            patch.object(roxy_codex_oauth, "_detect_browser_kind", return_value="Roxy"),
            patch.object(roxy_codex_oauth, "_center_browser_window"),
            patch.object(roxy_codex_oauth, "clear_roxy_browser_auth_state"),
            patch.object(roxy_codex_oauth, "_fill_email_and_otp", side_effect=lambda *_args, **_kwargs: stages.append(("login", "entered"))),
            patch("core.auth.browser.selenium_auth.complete_profile_page", return_value=True) as complete_profile,
            patch("core.auth.browser.selenium_auth.fetch_chatgpt_session", return_value=session),
            patch("core.registration.profile_utils.generate_random_birthday", return_value="1995-01-02"),
            patch("core.browser.roxy.profile_binding.account_profile_id_by_email", return_value=""),
            patch("core.browser.roxy.profile_binding.persist_account_profile_id", return_value=True),
            patch("core.browser.flow_policy.install_for_flow", return_value=data_saver) as install_for_flow,
            patch("core.browser.traffic.bind_roxy_capture") as bind_capture,
            patch.object(roxy_codex_oauth._roxy_cfg, "ROXY_KEEP_BROWSER_OPEN", False),
        ):
            self.assertTrue(roxy_codex_oauth.run_roxy_chatgpt_account_action(
                "a@example.com", action=action,
                stage_reporter=lambda **event: stages.append((event["stage"], event["state"])),
            ))

        self.assertEqual(stages[:2], [("browser", "success"), ("login", "entered")])
        complete_profile.assert_called_once()
        action.assert_called_once_with(driver, session)
        client.open_profile_for_account.assert_called_once_with(
            profile_id=None, proxy_url=None, data_saver_flow="account_action"
        )
        bind_capture.assert_called_once_with(opened, purpose="account_action")
        install_for_flow.assert_called_once_with(
            "account_action", opened, driver, label="ChatGPT 账号操作"
        )
        data_saver.stop.assert_called_once_with()
        client.open_profile.assert_not_called()
        driver.quit.assert_called_once_with()
        client.cleanup_profile.assert_called_once_with(opened)

    def test_profile_open_failure_does_not_report_browser_started(self):
        client = Mock()
        client.open_profile_for_account.side_effect = RuntimeError("浏览器环境启动失败")
        stage_reporter = Mock()
        with (
            patch.object(roxy_codex_oauth, "RoxyBrowserClient", return_value=client),
            patch.object(roxy_codex_oauth, "_build_driver") as build_driver,
            patch("core.browser.roxy.profile_binding.account_profile_id_by_email", return_value=""),
        ):
            with self.assertRaisesRegex(RuntimeError, "浏览器环境启动失败"):
                roxy_codex_oauth.run_roxy_chatgpt_account_action(
                    "a@example.com", action=Mock(), stage_reporter=stage_reporter,
                )

        build_driver.assert_not_called()
        stage_reporter.assert_not_called()
