"""Team 认证恢复的分组回归用例。"""
from contextlib import nullcontext
from unittest.mock import patch
from core.teams.auth import TeamAuthenticator, TeamRemoteError
from tests.teams.auth_recovery_fixture import HttpSession, response, session_info, token, _LOAD_CONTEXT


class AuthRecoveryIdentityCases:
    def test_valid_target_context_is_preferred_and_not_saved_to_personal_account(self):
        preferred = token(workspace="team-a")
        self.account["access_token"] = token(workspace="personal")
        context = {
            "account_id": 7, "email": self.account["email"], "workspace_id": "team-a",
            "access_token": preferred, "session": session_info(preferred, workspace="team-a"),
        }
        self.stack.enter_context(patch.object(TeamAuthenticator, "_load_context", return_value=context))
        self.sessions = [HttpSession([response({"accounts": {}})])]
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertEqual(authentication.access_token, preferred)
            saved = authentication.context("team-a")
            self.assertEqual(saved["account_id"], 7)
            self.assertEqual(saved["workspace_id"], "team-a")
        self.authenticate.assert_not_called()

    def test_expired_target_context_can_reuse_valid_personal_token(self):
        personal = token()
        self.account["access_token"] = personal
        self.stack.enter_context(patch.object(TeamAuthenticator, "_load_context", return_value={
            "access_token": token(workspace="team-a", expired=True),
            "session": {"user": {"id": "user-member", "email": "member@example.test"}},
        }))
        self.sessions = [HttpSession([response({"accounts": {}})])]
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertEqual(authentication.access_token, personal)
        self.authenticate.assert_not_called()

    def test_opaque_token_never_borrows_local_identity_as_proof(self):
        self.account["access_token"] = "opaque私有AT"
        self.sessions = [HttpSession()]
        fresh = self.login_boundary()
        with TeamAuthenticator().open(7) as authentication:
            self.assertEqual(authentication.session, fresh)
            self.assertNotEqual(authentication.access_token, "opaque私有AT")
        self.authenticate.assert_called_once()

    def test_cookie_restore_validates_server_identity_before_yield(self):
        saved = session_info()
        saved.pop("accessToken")
        self.saved.return_value = saved
        browser = HttpSession([response(session_info(email="other@example.test", user="other"))])
        self.sessions = [browser]
        with self.assertRaises(TeamRemoteError) as raised:
            with TeamAuthenticator().open(7):
                self.fail("错误用户不得取得认证上下文")
        self.assertEqual(raised.exception.code, "account_identity_changed")
        self.authenticate.assert_not_called()

    def test_login_challenges_receive_empty_password_for_otp_only_account(self):
        self.credentials.return_value = "", ""
        self.sessions = [HttpSession()]
        self.login_boundary()
        with TeamAuthenticator().open(7):
            pass
        self.assertEqual(self.authenticate.call_args.kwargs["password"], "")
        self.assertEqual(self.authenticate.call_args.kwargs["secret"], "")

    def test_login_result_with_different_user_is_rejected_and_closed(self):
        self.sessions = [HttpSession()]
        fresh = self.login_boundary(session_info(email="other@example.test", user="other"))
        with self.assertRaises(TeamRemoteError) as raised:
            with TeamAuthenticator().open(7):
                self.fail("登录身份不符不得继续")
        self.assertEqual(raised.exception.code, "account_identity_changed")
        fresh.session.close.assert_called_once()

    def test_login_error_uses_fixed_code_and_summary_without_private_text(self):
        from core.accounts.liveness.protocol.v2 import ProtocolV2AuthError

        self.sessions = [HttpSession()]
        self.login_boundary()
        failure = ProtocolV2AuthError("password_rejected", "测试密码 OTP=123456 Cookie=private")
        failure.diagnostics = {
            "operation": "password_verify", "http_status": 401,
            "auth_error": {"code": "invalid_password", "type": "authentication_error",
                           "message": "私有密码与OTP"},
            "response_headers": {"server": "cloudflare", "content-type": "application/json",
                                 "authorization": "私有Token", "set-cookie": "私有Cookie"},
        }
        self.authenticate.side_effect = failure
        with self.assertRaises(TeamRemoteError) as raised:
            with TeamAuthenticator().open(7):
                pass
        self.assertEqual(raised.exception.code, "password_rejected")
        self.assertNotIn("123456", str(raised.exception))
        self.assertNotIn("private", str(raised.exception))
        diagnostics = raised.exception.details["auth_diagnostics"]
        self.assertEqual({"code": "invalid_password", "type": "authentication_error",
                          "category": "credentials_rejected"}, diagnostics["auth_error"])
        self.assertEqual({"server": "cloudflare", "content-type": "application/json"},
                         diagnostics["response_headers"])

    def test_credentials_read_failure_is_not_classified_as_network_preflight(self):
        self.sessions = [HttpSession()]
        self.credentials.side_effect = RuntimeError("私有凭据仓储DSN")
        with self.assertRaises(TeamRemoteError) as caught:
            with TeamAuthenticator().open(7, "team-a"):
                self.fail("凭据仓储读取失败必须保留实际阶段")
        self.assertEqual("team_auth_context_invalid", caught.exception.code)
        self.assertEqual("credentials", caught.exception.details["auth_stage"])
        self.assertNotIn("DSN", str(caught.exception))
        self.preflight.assert_not_called()
        self.authenticate.assert_not_called()

    def test_cancellation_is_not_reclassified_as_auth_failure(self):
        from core.operations.runtime import OperationCancelled

        self.sessions = [HttpSession()]
        fresh = self.login_boundary()
        cancellation = OperationCancelled("用户停止")
        self.authenticate.side_effect = cancellation
        with self.assertRaises(OperationCancelled) as raised:
            with TeamAuthenticator().open(7):
                pass
        self.assertIs(raised.exception, cancellation)
        fresh.session.close.assert_called_once()

    def test_caller_remote_error_after_yield_does_not_repeat_login(self):
        self.sessions = [HttpSession()]
        self.login_boundary()
        with self.assertRaises(TeamRemoteError) as raised:
            with TeamAuthenticator().open(7):
                raise TeamRemoteError("team_invite_rejected", "邀请被拒")
        self.assertEqual(raised.exception.code, "team_invite_rejected")
        self.assertEqual(self.authenticate.call_count, 1)

    def test_bad_decryption_is_classified_without_exposing_ciphertext(self):
        from core.storage.runtime_config import RuntimeConfigStoreError

        self.stack.enter_context(patch("core.storage.teams.repository.find_auth_context",
            return_value={"encrypted_context": "测试私有密文"}))
        self.stack.enter_context(patch("core.storage.runtime_config.decrypt_private_text",
            side_effect=RuntimeConfigStoreError("decryption_failed")))
        # 直接调用未替换的静态方法，避免 open 的测试替身掩盖恢复失败。
        with self.assertRaises(TeamRemoteError) as raised:
            _LOAD_CONTEXT(7, "team-a", self.account["email"])
        self.assertEqual(raised.exception.code, "team_auth_context_invalid")
        self.assertNotIn("测试私有密文", str(raised.exception))

    def test_injected_loaders_never_read_default_account_or_context_sources(self):
        self.stack.enter_context(patch("core.storage.accounts.get_account",
            side_effect=AssertionError("不得读取生产账号")))
        self.stack.enter_context(patch("core.storage.accounts.get_account_chatgpt_session",
            side_effect=AssertionError("不得读取生产Session")))
        self.stack.enter_context(patch("core.storage.accounts.protocol_sessions.load_session",
            side_effect=AssertionError("不得读取生产缓存")))
        self.stack.enter_context(patch("core.storage.teams.repository.find_auth_context",
            side_effect=AssertionError("不得读取生产Team上下文")))
        browser = HttpSession([response({"accounts": {}})])
        self.sessions = [browser]
        owner = {**self.account, "access_token": token()}
        auth = TeamAuthenticator(
            account_loader=lambda account_id: owner if account_id == 7 else None,
            account_session_loader=lambda _account_id: None,
            context_loader=lambda _account_id, _workspace, _email: {},
            login_cache_loader=lambda _account_id, _email: None,
            route_factory=lambda **_kwargs: self.route,
        )
        with auth.open(7, "team-a") as authentication:
            self.assertEqual(authentication.email, owner["email"])
        self.authenticate.assert_not_called()

    def test_injected_password_materials_do_not_load_default_credentials(self):
        owner = {
            **self.account, "account_password": "内存密码", "totp_secret": "内存TOTP",
        }
        self.stack.enter_context(patch("core.accounts.credentials.get_account_login_credentials",
            side_effect=AssertionError("不得读取生产凭据")))
        self.stack.enter_context(patch("core.auth.email_guard.email_auth_session",
                                      return_value=nullcontext()))
        self.sessions = [HttpSession()]
        self.login_boundary()
        auth = TeamAuthenticator(
            account_loader=lambda _account_id: owner,
            account_session_loader=lambda _account_id: None,
            context_loader=lambda *_args: {},
            login_cache_loader=lambda *_args: None,
            route_factory=lambda **_kwargs: self.route,
        )
        with auth.open(7):
            pass
        self.assertEqual(self.authenticate.call_args.kwargs["password"], "内存密码")
        self.assertEqual(self.authenticate.call_args.kwargs["secret"], "内存TOTP")

    def test_wrapped_cancellation_is_preserved_without_exposing_wrapper(self):
        from core.operations.runtime import OperationCancelled

        self.sessions = [HttpSession()]
        fresh = self.login_boundary()
        cancellation = OperationCancelled("用户停止")
        wrapper = RuntimeError("私有OTP=123456")
        wrapper.__cause__ = cancellation
        self.authenticate.side_effect = wrapper
        with self.assertRaises(OperationCancelled) as raised:
            with TeamAuthenticator().open(7):
                pass
        self.assertIs(raised.exception, cancellation)
        fresh.session.close.assert_called_once()

    def test_cached_token_does_not_carry_another_users_cookie(self):
        self.account["access_token"] = token()
        self.saved.return_value = session_info(email="other@example.test", user="other")
        self.sessions = [HttpSession([response({"accounts": {}})])]
        with self.assertRaises(TeamRemoteError) as raised:
            with TeamAuthenticator().open(7):
                self.fail("不能将其他用户Cookie附到本账号上下文")
        self.assertEqual(raised.exception.code, "account_identity_changed")
