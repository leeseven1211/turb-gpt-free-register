from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.accounts.password_setup import reset
from tests.accounts.password_reset_samples import _Response, _ResetSession

"""协议改密沿用已配置的刷新驱动，不因局部变量缺失而失败。"""




class ProtocolPasswordResetRefreshTestsCases2:
    def test_confirm_requires_explicit_password_authentication_and_avoids_legacy_write(self):
        recovery = Mock()
        recovery.checkpoint = SimpleNamespace(state="prepared", password="Candidate-pass-42")
        recovery.prepare.return_value = "Candidate-pass-42"
        recovery.confirm.side_effect = lambda _confirmation, **_kwargs: (
            setattr(recovery.checkpoint, "state", "confirmed") or "Candidate-pass-42"
        )
        recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")
        session = _ResetSession(
            post_responses=[
                _Response(200, {"page": {"type": "new_password"}}),
                _Response(200),
            ],
        )
        account = {"id": 42, "email": "password-reset@example.test", "access_token": "fixture-access"}
        with (
            patch("core.db.get_account_by_email", return_value=account),
            patch.object(reset, "_session_stale", return_value=False),
            patch.object(reset, "_send_reset_otp"),
            patch.object(reset, "_wait_reset_otp", return_value="123456"),
            patch.object(reset, "_check_reset_mailbox"),
            patch.object(reset, "request_sentinel_token", return_value="sentinel"),
            patch.object(reset, "build_sentinel_header", return_value=("sentinel", "")),
            patch.object(reset, "_network_preflight_with_retry", return_value=(session, "https://auth.example.test/authorize")),
            patch.object(reset, "_run_password_verification", return_value={
                "ok": True, "password_auth_status": "verified", "auth_method": "password",
                "access_token": "fresh-token", "session": {
                    "accessToken": "fresh-token", "user": {"email": account["email"], "id": "fixture-user"},
                    "account": {"id": "fixture-account"},
                },
            }),
            patch.object(reset, "_complete_reset", return_value={"ok": True, "status": "success"}),
            patch("core.auth.browser.password_recovery.PasswordRecoverySession", return_value=recovery),
            patch("core.storage.accounts.protocol_sessions.load_session", return_value={}),
            patch("core.storage.accounts.protocol_sessions.save_session"),
            patch("core.storage.accounts.protocol_sessions.invalidate_session"),
            patch("core.storage.accounts.device_profiles.load_profile", return_value={}),
            patch("core.storage.accounts.device_profiles.remember_session"),
            patch("core.db.update_account_login_password") as legacy_write,
        ):
            result = reset.run_protocol_password_reset(
                account["email"],
                execution_fence={"run_id": 7, "execution_id": "worker", "lease_token": "lease"},
                refresh_before_reset=False,
            )

        self.assertTrue(result["ok"])
        self.assertEqual(2, recovery.prepare.call_count)
        recovery.confirm.assert_called_once_with("password_change_response", completion_pending=True)
        legacy_write.assert_not_called()
