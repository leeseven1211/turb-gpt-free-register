import json
from unittest.mock import patch
from core.accounts.password_setup import reset

"""协议改密沿用已配置的刷新驱动，不因局部变量缺失而失败。"""




class LoginRequiredPasswordResetPrimeTestsCases1:
    def test_accepts_password_reset_required_on_same_session(self):
        session = self._Session(self._Response(401, {
            "error": {"code": "password_reset_required"},
        }))
        with (
            patch.object(reset, "request_sentinel_token", return_value={}),
            patch.object(reset, "build_sentinel_header", return_value=("sentinel", "")),
        ):
            reset._prime_login_required_reset(
                session,
                email="account@example.test",
                password="saved-password",
                landing="https://auth.openai.com/log-in/password",
            )
        self.assertEqual(session.posted[0], "https://auth.openai.com/api/accounts/password/verify")
        self.assertEqual(json.loads(session.posted[1]["data"]), {"password": "saved-password"})

    def test_does_not_treat_direct_login_success_as_reset(self):
        session = self._Session(self._Response(200, {"continue_url": "/"}))
        with (
            patch.object(reset, "request_sentinel_token", return_value={}),
            patch.object(reset, "build_sentinel_header", return_value=("sentinel", "")),
        ):
            with self.assertRaises(reset.ProtocolPasswordResetError) as raised:
                reset._prime_login_required_reset(
                    session,
                    email="account@example.test",
                    password="saved-password",
                    landing="https://auth.openai.com/log-in/password",
                )
        self.assertEqual(raised.exception.code, "password_reset_not_required")
