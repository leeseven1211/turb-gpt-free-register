"""Roxy 刷新 AT 用例共用的离线浏览器和账号夹具。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from core.accounts.liveness.roxy import flow as roxy_liveness

EMAIL = "fixture@example.test"


class RoxyRefreshContextFixture:
    def _context(self, *, mode=None, failure=None):
        stack = ExitStack()
        self.addCleanup(stack.close)
        events = []
        driver = MagicMock()
        opened = SimpleNamespace(profile_id="profile-fixture", account_bound=True, debugger_address="127.0.0.1:9999")
        client = MagicMock()
        client.open_profile_for_account.return_value = opened
        debug_session = None if mode is None else SimpleNamespace(capture_mode=mode)
        for item in (
            patch.object(roxy_liveness, "available", return_value=True),
            patch.object(roxy_liveness, "check_cancelled"),
            patch.object(roxy_liveness, "RoxyBrowserClient", return_value=client),
            patch.object(roxy_liveness, "_build_driver", side_effect=lambda _opened: events.append("build") or driver),
            patch.object(roxy_liveness, "_center_browser_window"),
            patch.object(roxy_liveness, "_safe_get", side_effect=lambda *_a, **_kw: events.append("navigate")),
            patch.object(roxy_liveness, "_page_warmup"),
            patch.object(roxy_liveness, "_maybe_accept"),
            patch.object(roxy_liveness, "_page_account_unusable_code", return_value=""),
            patch.object(roxy_liveness, "_enter_existing_account_otp", side_effect=lambda *_a, **_kw: events.append("login") or "logged_in"),
            patch.object(roxy_liveness, "_fetch_chatgpt_session", side_effect=failure,
                         return_value={"accessToken": "fixture-fresh", "account": {"planType": "free"}}),
            patch.object(roxy_liveness, "_quit_driver", side_effect=lambda _driver: events.append("quit")),
            patch.object(roxy_liveness.cfg, "ROXY_KEEP_BROWSER_OPEN", False),
            patch("core.browser.roxy.profile_binding.account_profile_id_by_email", return_value="profile-fixture"),
            patch("core.codex.roxy.oauth._account_login_credentials", return_value=("fixture-password", "fixture-secret")),
            patch("core.browser.flow_policy.install_for_flow"),
            patch("core.browser.asset_policy.start_auth_asset_cache"),
            patch("core.browser.asset_policy.stop_asset_cache"),
            patch("core.browser.traffic.finish_roxy_capture"),
            patch("core.registration.debug.current_session", return_value=debug_session),
        ):
            stack.enter_context(item)
        attach = stack.enter_context(patch("core.registration.debug.attach_current_roxy", side_effect=lambda *_a: events.append("attach")))
        capture = stack.enter_context(patch("core.registration.debug.capture_current_failure", side_effect=lambda *_a: events.append("capture")))
        return driver, opened, client, events, attach, capture
