"""Team 认证恢复的分组回归用例。"""
from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.teams.auth import TeamAuthenticator, TeamRemoteError
from tests.teams.auth_recovery_fixture import HttpSession, response, session_info, token


class AuthRecoveryReuseCases:
    def test_password_only_account_recovers_inline_without_personal_writes(self):
        fresh = self.login_boundary()
        self.sessions = [HttpSession()]
        with TeamAuthenticator().open(7, "not-joined-yet") as authentication:
            self.assertEqual(authentication.session, fresh)
            self.assertEqual(authentication.user_id, "user-member")
            self.assertEqual(authentication.workspace_id, "not-joined-yet")
            target = self.authenticate.call_args.kwargs["target"]
            self.assertNotEqual(target.get("chatgpt_account_id"), "not-joined-yet")
        self.assertEqual(self.authenticate.call_args.kwargs["password"], "测试密码")
        self.assertEqual(self.authenticate.call_args.kwargs["secret"], "测试TOTP")
        fresh.session.close.assert_called_once()
        self.route.release.assert_called_once()
        self.cache_save.assert_not_called()
        self.account_save.assert_not_called()

    def test_rejected_stored_token_falls_back_to_existing_login(self):
        self.account["access_token"] = token()
        stale = HttpSession([response({}, 401)])
        self.sessions = [stale]
        fresh = self.login_boundary()
        with TeamAuthenticator().open(7) as authentication:
            self.assertIs(authentication.session, fresh)
        self.assertTrue(any("accounts/check" in url for url, _ in stale.requests))
        self.assertEqual(self.authenticate.call_count, 1)

    def test_cookie_returning_known_revoked_token_falls_back_to_existing_login(self):
        revoked = token(workspace="old-personal")
        self.account["access_token"] = revoked
        self.saved.return_value = session_info(revoked, workspace="old-personal")
        stale = HttpSession([
            response({"error": {"code": "token_revoked"}}, 401),
            response(session_info(revoked, workspace="old-personal")),
        ])
        self.sessions = [stale]
        fresh = self.login_boundary()
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertIs(authentication.session, fresh)
            self.assertNotEqual(revoked, authentication.access_token)
            self.assertEqual({"accounts": {}}, authentication.accounts_check)
        self.assertEqual(1, self.authenticate.call_count)
        self.assertEqual(1, sum("accounts/check" in url for url, _ in stale.requests))
        self.account_save.assert_not_called()
        self.cache_save.assert_not_called()

    def test_cookie_new_token_is_probed_before_reusing_authenticated_session(self):
        revoked = token(workspace="old-personal")
        renewed = token(workspace="personal")
        self.account["access_token"] = revoked
        self.saved.return_value = session_info(revoked, workspace="old-personal")
        checked = {"accounts": {"personal": {"account": {"account_id": "personal"}}}}
        browser = HttpSession([
            response({"error": {"code": "token_revoked"}}, 401),
            response(session_info(renewed)), response(checked),
        ])
        self.sessions = [browser]
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertEqual(renewed, authentication.access_token)
            self.assertEqual(checked, authentication.accounts_check)
        self.assertEqual(2, sum("accounts/check" in url for url, _ in browser.requests))
        self.authenticate.assert_not_called()

    def test_reuse_only_cookie_known_revoked_token_does_not_yield_or_login(self):
        revoked = token()
        self.account["access_token"] = revoked
        self.saved.return_value = session_info(revoked)
        self.sessions = [HttpSession([
            response({"error": {"code": "token_revoked"}}, 401), response(session_info(revoked)),
        ])]
        with self.assertRaises(TeamRemoteError) as caught:
            with TeamAuthenticator().open(7, "team-a", reuse_only=True):
                self.fail("已撤销 AT 不能作为 Cookie 恢复成功")
        self.assertEqual("team_auth_required", caught.exception.code)
        self.assertEqual("token_revoked", caught.exception.details["cause_code"])
        self.authenticate.assert_not_called()

    def test_saved_session_token_remains_candidate_when_account_token_is_expired(self):
        self.account["access_token"] = token(expired=True)
        saved = session_info(token(workspace="saved-personal"), workspace="saved-personal")
        self.saved.return_value = saved
        self.sessions = [HttpSession([response({"accounts": {}})])]
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertEqual(saved["accessToken"], authentication.access_token)
        self.authenticate.assert_not_called()

    def test_existing_login_result_is_checked_and_revoked_token_is_not_yielded(self):
        self.sessions = [HttpSession()]
        fresh = self.login_boundary()
        fresh.responses = [response({"error": {"code": "token_revoked"}}, 401)]
        with self.assertRaises(TeamRemoteError) as caught:
            with TeamAuthenticator().open(7, "team-a"):
                self.fail("登录返回已撤销 AT 时不能继续业务请求")
        self.assertEqual("team_auth_required", caught.exception.code)
        self.assertEqual("token_revoked", caught.exception.details["cause_code"])
        self.assertEqual(401, caught.exception.http_status)
        self.assertEqual(1, self.authenticate.call_count)
        self.assertEqual(1, len(fresh.requests))

    def test_old_context_forbidden_does_not_block_new_account_token(self):
        current = token(workspace="personal")
        self.account["access_token"] = current
        self.stack.enter_context(patch.object(TeamAuthenticator, "_load_context", return_value={
            "access_token": token(workspace="old-team"),
            "session": session_info(token(workspace="old-team"), workspace="old-team"),
        }))
        browser = HttpSession([response({}, 403), response({"accounts": {}})])
        self.sessions = [browser]
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertEqual(current, authentication.access_token)
        self.assertEqual(2, len(browser.requests))
        self.authenticate.assert_not_called()

    def test_old_context_read_timeout_does_not_block_new_account_token(self):
        import wreq

        current = token(workspace="personal")
        self.account["access_token"] = current
        self.stack.enter_context(patch.object(TeamAuthenticator, "_load_context", return_value={
            "access_token": token(workspace="old-team"),
        }))
        browser = HttpSession([wreq.exceptions.TimeoutError("测试读取超时"), response({"accounts": {}})])
        self.sessions = [browser]
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertEqual(current, authentication.access_token)
        self.assertEqual(2, len(browser.requests))
        self.authenticate.assert_not_called()

    def test_forbidden_old_context_without_other_session_can_use_existing_login(self):
        self.stack.enter_context(patch.object(TeamAuthenticator, "_load_context", return_value={
            "access_token": token(workspace="old-team"),
        }))
        self.sessions = [HttpSession([response({}, 403)])]
        fresh = self.login_boundary()
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertIs(fresh, authentication.session)
        self.assertEqual(1, self.authenticate.call_count)

    def test_explicit_account_deactivation_stops_all_auth_fallback(self):
        self.account["access_token"] = token()
        self.saved.return_value = session_info()
        self.stack.enter_context(patch.object(TeamAuthenticator, "_load_context", return_value={
            "access_token": token(workspace="old-team"),
        }))
        browser = HttpSession([response({
            "code": "permission_denied", "error": {"code": "account_deactivated"},
        }, 403)])
        self.sessions = [browser]
        with self.assertRaises(TeamRemoteError) as caught:
            with TeamAuthenticator().open(7, "team-a"):
                self.fail("明确停用不能被其他材料的成功覆盖")
        self.assertEqual("account_deactivated", caught.exception.code)
        self.assertFalse(caught.exception.retryable)
        self.assertEqual(1, len(browser.requests))
        self.authenticate.assert_not_called()

    def test_readonly_connect_failure_rotates_once_before_login_or_yield(self):
        import wreq

        self.account["access_token"] = token()
        failed = HttpSession([wreq.exceptions.ConnectionError("测试代理无法连接")])
        ready = HttpSession([response({"accounts": {}})])
        self.sessions = [failed, ready]
        replacement = SimpleNamespace(proxy_url="http://replacement.invalid", release=Mock())
        acquire = self.stack.enter_context(patch(
            "core.proxy.account_routes.acquire_account_proxy", side_effect=[self.route, replacement],
        ))
        with TeamAuthenticator().open(7, "team-a") as authentication:
            self.assertIs(ready, authentication.session)
        self.assertEqual(2, acquire.call_count)
        self.assertEqual(1, acquire.call_args.kwargs["rotation_index"])
        self.route.release.assert_called_once_with("team_auth_connect_failed", fault=True)
        replacement.release.assert_called_once_with("completed")
        failed.session.close.assert_called_once()
        self.authenticate.assert_not_called()

    def test_second_readonly_connect_failure_stays_classified_and_never_logs_in(self):
        import wreq

        self.account["access_token"] = token()
        self.sessions = [HttpSession([wreq.exceptions.ConnectionError("第一次失败")]),
                         HttpSession([wreq.exceptions.ConnectionError("第二次失败")])]
        replacement = SimpleNamespace(proxy_url="http://replacement.invalid", release=Mock())
        acquire = self.stack.enter_context(patch(
            "core.proxy.account_routes.acquire_account_proxy", side_effect=[self.route, replacement],
        ))
        with self.assertRaises(TeamRemoteError) as caught:
            with TeamAuthenticator().open(7, "team-a"):
                self.fail("最多两条只读线路，不能无限登录恢复")
        self.assertEqual("team_auth_network_failed", caught.exception.code)
        self.assertEqual(7, caught.exception.details["curl_error_code"])
        self.assertEqual(2, len(caught.exception.details["auth_attempts"]))
        self.assertEqual(2, acquire.call_count)
        self.route.release.assert_called_once_with("team_auth_connect_failed", fault=True)
        replacement.release.assert_called_once_with("team_auth_connect_failed", fault=True)
        self.authenticate.assert_not_called()

    def test_login_submission_transport_failure_does_not_rotate_or_repeat_login(self):
        import wreq

        self.sessions = [HttpSession()]
        self.login_boundary()
        self.authenticate.side_effect = wreq.exceptions.ConnectionError("测试认证提交连接失败")
        with self.assertRaises(TeamRemoteError) as caught:
            with TeamAuthenticator().open(7, "team-a"):
                self.fail("认证提交失败不能在 Team 外层重放")
        self.assertEqual("team_auth_network_failed", caught.exception.code)
        self.assertEqual(7, caught.exception.details["curl_error_code"])
        self.assertEqual(1, self.authenticate.call_count)
        self.assertEqual(1, self.preflight.call_count)
