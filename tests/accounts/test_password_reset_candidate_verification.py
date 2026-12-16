"""协议改密的恢复分支、发码时间和新会话交接。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.accounts.password_setup import reset
from core.codex.auth_page import AuthPageResponseHeadersError
from tests.accounts.test_password_reset_protocol import _ResetSession, _Response

from tests.accounts._password_reset_p1_support import PasswordResetP1Case


class PasswordResetCandidateVerificationTests(PasswordResetP1Case):
    def test_rust_http_rejection_does_not_prove_candidate_password_is_wrong(self):
        self.assertFalse(reset._candidate_explicitly_rejected({
            "error": "password_rejected", "live_check_driver": "rust",
            "auth_diagnostics": {"detail": '{"error":{"code":"invalid_auth_step"}}'},
        }))
        self.assertTrue(reset._candidate_explicitly_rejected({
            "error": "password_rejected", "live_check_driver": "rust",
            "auth_diagnostics": {"detail": '{"error":{"code":"incorrect_password"}}'},
        }))

    def test_legacy_refresh_choice_uses_unified_password_verification(self):
        chosen = []

        def choose(driver):
            chosen.append(driver)
            return lambda *_args, **_kwargs: {
                "ok": True, "password_auth_status": "verified", "auth_method": "password",
            }

        with patch("core.accounts.liveness.service._refresh_execution_runner", side_effect=choose):
            result = reset._run_password_verification(
                self.email, "Candidate-password-42", account=self.account, proxy=None,
                proxy_supplier=None, refresh_driver="legacy",
            )
        self.assertEqual(["protocol"], chosen)
        self.assertTrue(result["ok"])

    def test_roxy_verification_accepts_only_supported_runner_arguments(self):
        def browser_runner(email, *, proxy=None, on_authenticated=None):
            return {"ok": True, "password_auth_status": "verified", "auth_method": "roxy_browser"}

        with patch("core.accounts.liveness.service._refresh_execution_runner", return_value=browser_runner):
            result = reset._run_password_verification(
                self.email, "Candidate-password-42", account=self.account,
                proxy="http://fixture.proxy:8080", proxy_supplier=None, refresh_driver="browser_roxy",
            )
        self.assertTrue(result["ok"])

    def test_password_login_captures_private_cookies_and_keeps_selected_device(self):
        identity = {"device_id": "retained-device", "browser_profile": {"impersonate": "chrome149"}}
        cache = {"device_id": "retained-device", "cookies": [{"name": "session", "value": "new"}]}
        auth = {"ok": True, "password_auth_status": "verified", "auth_method": "password",
                "session": {"accessToken": "new-token"}, "access_token": "new-token"}
        seen = {}
        active_session = SimpleNamespace(device_id="retained-device")

        def runner(email, **kwargs):
            seen.update(kwargs)
            callback = kwargs.get("on_authenticated")
            return callback(auth, active_session) if callback else auth

        with (
            patch("core.accounts.liveness.service._resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.accounts.liveness.service._refresh_execution_runner", return_value=runner),
            patch("core.auth.protocol.session_state_steps._cookie_payload", return_value=cache),
        ):
            result = reset._run_password_verification(
                self.email, "Candidate-password-42", account=self.account,
                proxy="http://fixture.proxy:8080", proxy_supplier=None, identity=identity,
                refresh_driver="protocol_v2",
            )
        self.assertEqual(identity, seen["identity"])
        self.assertEqual(cache, result["_protocol_session"])
        self.assertEqual("new-token", result["access_token"])
