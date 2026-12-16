"""Team 认证恢复的分组回归用例。"""
import json
from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.teams.auth import TeamAuthenticator, TeamRemoteError
from tests.teams.auth_recovery_fixture import HttpSession, response, session_info, token


class AuthRecoveryEvidenceCases:
    def test_http_200_without_accounts_is_not_an_authenticated_token_probe(self):
        self.account["access_token"] = token()
        self.sessions = [HttpSession([response({"page": "login"})])]
        with self.assertRaises(TeamRemoteError) as raised:
            with TeamAuthenticator().open(7):
                self.fail("认证壳不能作为AT有效证据")
        self.assertEqual(raised.exception.code, "team_auth_response_invalid")

    def test_account_material_read_failure_has_safe_public_summary(self):
        auth = TeamAuthenticator(account_loader=Mock(side_effect=RuntimeError("私有DSN和Cookie")))
        with self.assertRaises(TeamRemoteError) as raised:
            with auth.open(7):
                pass
        self.assertEqual(raised.exception.code, "team_auth_context_invalid")
        self.assertNotIn("DSN", str(raised.exception))

    def test_token_probe_failure_keeps_request_and_transport_diagnostics(self):
        """认证包装不能丢掉实际失败请求及诊断错误码。"""
        import wreq
        from core.teams.execution import _failure

        self.account["access_token"] = token()
        self.sessions = [HttpSession([wreq.exceptions.TimeoutError("私有代理凭据和Cookie")])
                         for _ in range(2)]
        with self.assertRaises(TeamRemoteError) as raised:
            with TeamAuthenticator().open(7, "team-a"):
                self.fail("失败请求不能继续认证")
        error = raised.exception
        self.assertEqual("team_auth_network_failed", error.code)
        expected = {
            "request_method": "GET",
            "request_path": "/backend-api/accounts/check/v4-2023-04-27",
            "failure_kind": "transport_error",
            "response_observed": False,
            "exception_type": "TimeoutError",
            "curl_error_code": 28,
        }
        self.assertEqual(expected, {key: error.details[key] for key in expected})
        self.assertEqual("token_probe", error.details["auth_stage"])
        self.assertEqual("account", error.details["auth_diagnostics"]["source"])
        context = SimpleNamespace(report=Mock())
        result = _failure(context, error, "state_check")
        self.assertEqual(expected, result.summary["error_info"]["request_diagnostics"])
        self.assertEqual(expected, context.report.call_args.kwargs["detail"]["request_diagnostics"])
        self.assertNotIn("私有", json.dumps(dict(result.summary), ensure_ascii=False))
        self.authenticate.assert_not_called()

    def test_existing_login_kernel_completes_password_otp_and_totp_in_same_session(self):
        self.sessions = [HttpSession()]
        fresh = self.login_boundary()
        self.authenticate.side_effect = self.original_authenticate
        self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._follow",
            side_effect=lambda _session, url, **_kwargs: url))
        self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._client_auth_context", return_value={}))
        self.stack.enter_context(patch("core.accounts.liveness.protocol.v3.account_email_is_invalid", return_value=False))
        password = self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._password_verify",
            return_value={"continue_url": "https://auth.openai.com/email-verification"}))
        send = self.stack.enter_context(patch("core.accounts.liveness.protocol.v3.send_email_otp"))
        otp = self.stack.enter_context(patch("core.accounts.liveness.protocol.v3.wait_for_otp",
                                             return_value="测试OTP"))
        post = self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._post_json",
            return_value={"continue_url": "https://auth.openai.com/mfa-challenge"}))
        self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._factor", return_value="factor"))
        issue = self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._mfa_issue_challenge"))
        self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._totp_code", return_value="测试动态码"))
        mfa = self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._mfa_verify",
            return_value={"continue_url": "https://chatgpt.com/api/auth/callback/openai"}))
        self.stack.enter_context(patch("core.accounts.liveness.protocol.v3._read_session",
                                      return_value=session_info()))
        with TeamAuthenticator().open(7, "not-joined-yet") as authentication:
            self.assertIs(authentication.session, fresh)
        password.assert_called_once_with(fresh, "测试密码")
        send.assert_called_once_with(fresh)
        self.assertEqual(otp.call_args.args, ("member@example.test",))
        self.assertEqual(post.call_args.kwargs["payload"], {"code": "测试OTP"})
        issue.assert_called_once_with(fresh, "factor")
        mfa.assert_called_once_with(fresh, "factor", "测试动态码")
        self.cache_save.assert_not_called()
