# -*- coding: utf-8 -*-
"""统一协议刷新的离线回归。"""
import base64
import json
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from tests.accounts._protocol_refresh_support import (
    AUTH, CHAT, EMAIL, SESSION, ProtocolRefreshTestCase, Response, Session,
)


class ProtocolRefreshIdentityTests(ProtocolRefreshTestCase):
    def test_workspace_selection_uses_target_account_not_first_workspace(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"page": {"type": "workspace"}, "oai-client-auth-session": {"workspaces": [{"id": "a-other"}, {"id": "a-1"}]}}),
            ("POST", AUTH + "/api/accounts/workspace/select"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        result = self.run_flow(session)
        self.assertTrue(result["ok"], result)
        submitted = [json.loads(kw["data"]) for method, url, kw in session.calls if url.endswith("workspace/select")]
        self.assertEqual([{"workspace_id": "a-1"}], submitted)

    def test_ambiguous_workspaces_do_not_guess(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"page": {"type": "workspace"}, "oai-client-auth-session": {"workspaces": [{"id": "other-1"}, {"id": "other-2"}]}}),
        })
        self.assertEqual("workspace_ambiguous", self.run_flow(session)["error"])

    def test_mismatched_returned_identity_is_not_saved(self):
        session = Session(landing="/email-verification", routes={
            ("GET", AUTH + "/log-in/password"): Response(status=302, location=AUTH + "/email-verification"),
            ("POST", AUTH + "/api/accounts/email-otp/validate"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
            ("GET", CHAT + "/api/auth/session"): Response({**SESSION, "user": {"email": "other@example.test", "id": "other"}}),
        })
        self.assertEqual("identity_mismatch", self.run_flow(session)["error"])
        self.assertFalse(self.save.called)

    def test_untrusted_continue_url_is_not_requested(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": "https://evil.example.test/steal"}),
        })
        self.assertEqual("untrusted_auth_url", self.run_flow(session)["error"])
        self.assertFalse(any("evil." in url for _, url, _ in session.calls))

    def test_access_token_claim_identity_cannot_disagree_with_session(self):
        claims = {"https://api.openai.com/auth": {"chatgpt_user_id": "different-user", "chatgpt_account_id": "a-1"}}
        segment = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
            ("GET", CHAT + "/api/auth/session"): Response({**SESSION, "accessToken": "fixture." + segment + ".signature"}),
        })
        self.assertEqual("identity_mismatch", self.run_flow(session)["error"])

    def test_callback_redirect_to_third_party_is_never_followed(self):
        session = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
            ("GET", CHAT + "/api/auth/callback/openai"): Response(status=302, location="https://evil.example.test/"),
        })
        self.assertEqual("untrusted_auth_url", self.run_flow(session)["error"])

    def test_missing_target_account_stops_before_any_login(self):
        self.stack.enter_context(patch.object(self.protocol.db, "get_account", return_value=None))
        with patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")):
            result = self.protocol.refresh_access_token(EMAIL, account_id=999, proxy="")
        self.assertEqual("account_reference_mismatch", result["error"])

    def test_direct_mfa_reads_factor_from_signed_client_auth_cookie(self):
        session = Session(landing="/mfa-challenge", routes={
            ("POST", AUTH + "/api/accounts/mfa/issue_challenge"): Response({}),
            ("POST", AUTH + "/api/accounts/mfa/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        context = {"mfa_challenge_factors": [{"id": "cookie-factor", "factor_type": "totp"}]}
        encoded = base64.urlsafe_b64encode(json.dumps(context).encode()).decode().rstrip("=")
        session.session.cookies.set("oai-client-auth-session", encoded + ".signature", domain="auth.openai.com", path="/")
        result = self.run_flow(session)
        self.assertTrue(result["ok"], result)
        issue = [json.loads(kw["data"]) for _, url, kw in session.calls if url.endswith("issue_challenge")]
        self.assertEqual("cookie-factor", issue[0]["id"])

    def test_workspace_reads_candidates_from_urlencoded_jwt_client_auth_cookie(self):
        from urllib.parse import quote
        session = Session(landing="/workspace", routes={
            ("POST", AUTH + "/api/accounts/workspace/select"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
        })
        context = {"workspaces": [{"id": "other"}, {"id": "a-1"}]}
        encode = lambda value: base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")
        session.session.cookies.set("oai-client-auth-session", quote(encode({"alg": "HS256"}) + "." + encode(context) + ".signature"), domain="auth.openai.com", path="/")
        result = self.run_flow(session)
        self.assertTrue(result["ok"], result)
        submitted = [json.loads(kw["data"]) for _, url, kw in session.calls if url.endswith("workspace/select")]
        self.assertEqual([{"workspace_id": "a-1"}], submitted)
