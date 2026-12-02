"""工作区只读核验只复用已有认证材料，不进入交互登录。"""
from __future__ import annotations

import base64
import json
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from core.teams.auth import TeamAuthenticator, TeamRemoteError
from core.teams.remote import TeamRemoteAdapter


def access_token():
    payload = {
        "exp": 4102444800,
        "https://api.openai.com/profile": {"email": "member@example.test"},
        "https://api.openai.com/auth": {
            "chatgpt_user_id": "user-member", "chatgpt_account_id": "personal",
        },
    }
    encoded = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    return "e30." + encoded + ".test"


class TeamWorkspaceStatusAuthTests(unittest.TestCase):
    def authenticator(self, account):
        route = SimpleNamespace(proxy_url="http://proxy.invalid", release=Mock())
        return TeamAuthenticator(
            account_loader=lambda _account_id: account,
            account_session_loader=lambda _account_id: None,
            context_loader=lambda *_args: {},
            login_cache_loader=lambda *_args: None,
            route_factory=lambda **_kwargs: route,
        )

    def browser(self):
        return SimpleNamespace(
            session=SimpleNamespace(close=Mock(), cookies=Mock()),
            get_chatgpt_headers=lambda **_kwargs: {},
            get=Mock(),
        )

    def test_reuse_only_without_saved_session_never_starts_password_login(self):
        account = {"id": 7, "email": "member@example.test", "user_id": "user-member"}
        browser = self.browser()
        auth = self.authenticator(account)
        with patch("core.auth.protocol.session.BrowserSession", return_value=browser), \
                patch.object(auth, "_login", side_effect=AssertionError("不能启动交互登录")):
            with self.assertRaises(TeamRemoteError) as caught:
                with auth.open(7, "team-a", reuse_only=True):
                    self.fail("没有凭据时不得通过只读认证")
        self.assertEqual("team_auth_required", caught.exception.code)
        browser.session.close.assert_called_once()

    def test_status_reuses_authentication_accounts_check_without_duplicate_get(self):
        account = {"id": 7, "email": "member@example.test", "user_id": "user-member",
                   "access_token": access_token()}
        payload = {"accounts": {"team-a": {
            "account": {"account_id": "team-a", "structure": "workspace",
                        "account_user_id": "user-member__team-a", "account_user_role": "standard-user",
                        "is_deactivated": True},
            "can_access_with_session": True,
        }}}
        browser = self.browser()
        browser.get.return_value = SimpleNamespace(status_code=200, json=lambda: payload)
        auth = self.authenticator(account)
        with patch("core.auth.protocol.session.BrowserSession", return_value=browser), \
                patch.object(auth, "_login", side_effect=AssertionError("不能启动交互登录")):
            result = TeamRemoteAdapter(auth=auth).workspace_status(7, "team-a", reuse_only=True)
        self.assertEqual("deactivated", result["status"])
        self.assertEqual(1, browser.get.call_count)

