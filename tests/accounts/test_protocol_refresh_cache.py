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


class ProtocolRefreshCacheTests(ProtocolRefreshTestCase):
    def test_cookie_payload_converts_datetime_expiry(self):
        from datetime import datetime, timedelta, timezone
        expiry = datetime.now(timezone.utc) + timedelta(hours=1)
        cookie = SimpleNamespace(
            name="auth-session-minimized", value="fixture", domain="auth.openai.com",
            path="/", secure=True, expires=expiry,
        )
        session = SimpleNamespace(
            session=SimpleNamespace(cookies=SimpleNamespace(jar=[cookie])),
            device_id="fixture-device", browser_profile={},
        )
        payload = self.protocol._cookie_payload(session, SESSION)
        self.assertIsInstance(payload["cookies"][0]["expires"], int)

    def test_valid_cached_session_returns_at_without_authentication(self):
        self.load.return_value = self.cache()
        cached = Session()
        with patch.object(self.protocol, "BrowserSession", return_value=cached), patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")):
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")
        self.assertTrue(result["ok"], result)
        self.assertEqual("session_cookie", result["auth_method"])
        self.assertTrue(result["session_reused"])
        self.assertEqual([("GET", CHAT + "/api/auth/session")], [(m, u) for m, u, _ in cached.calls])

    def test_cache_network_failure_does_not_start_fresh_login(self):
        self.load.return_value = self.cache()
        cached = Session(routes={("GET", CHAT + "/api/auth/session"): TimeoutError("secret-url")})
        with patch.object(self.protocol, "BrowserSession", return_value=cached), patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")):
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")
        self.assertEqual("cached_session_network_failed", result["error"])
        self.assertFalse(result["remote_request_started"])
        self.assertNotIn("secret-url", json.dumps(result))

    def test_explicitly_expired_cache_uses_clean_new_session(self):
        self.load.return_value = self.cache()
        cached = Session(routes={("GET", CHAT + "/api/auth/session"): Response({}, status=401)})
        fresh = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        with patch.object(self.protocol, "BrowserSession", return_value=cached):
            result = self.run_flow(fresh)
        self.assertTrue(result["ok"], result)
        self.assertTrue(cached.closed)
        self.assertEqual("fixture-cookie", fresh.session.cookies.get("__Secure-next-auth.session-token"))

    def test_cache_storage_failure_preserves_success_and_live_callback(self):
        self.save.side_effect = RuntimeError("private-storage-secret")
        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        def callback(result, active_session):
            self.assertFalse(active_session.closed)
            return {**result, "callback_completed": True}
        result = self.run_flow(session, on_authenticated=callback)
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["callback_completed"])
        self.assertEqual("unavailable", result["session_cache_status"])
        self.assertNotIn("private-storage-secret", json.dumps(result))

    def test_cached_proxy_acquisition_error_never_starts_new_login(self):
        self.load.return_value = self.cache()
        with patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")) as fresh:
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy_supplier=lambda _: (_ for _ in ()).throw(TimeoutError("private-route")))
        self.assertEqual("cached_session_network_failed", result["error"])
        self.assertFalse(fresh.called)

    def test_cached_http_error_is_not_treated_as_expired_cookie(self):
        for status in (403, 429, 500):
            with self.subTest(status=status):
                self.load.return_value = self.cache()
                cached = Session(routes={("GET", CHAT + "/api/auth/session"): Response({}, status=status)})
                with patch.object(self.protocol, "BrowserSession", return_value=cached), patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")):
                    result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")
                self.assertEqual("cached_session_http_failed", result["error"])

    def test_cached_identity_ids_are_checked_even_when_account_has_no_saved_ids(self):
        self.target.pop("user_id")
        self.target.pop("chatgpt_account_id")
        self.load.return_value = self.cache()
        cached = Session(routes={("GET", CHAT + "/api/auth/session"): Response({**SESSION, "user": {"email": EMAIL, "id": "other"}})})
        fresh = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        with patch.object(self.protocol, "BrowserSession", return_value=cached):
            result = self.run_flow(fresh)
        self.assertTrue(result["ok"], result)
        self.assertFalse(result["session_reused"])

    def test_cache_payload_contains_only_trusted_cookies_and_no_route_secrets(self):
        session = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        session.session.cookies.set("third-party", "not-allowed", domain="evil.example.test", path="/")
        session.browser_profile["script_src_samples"] = ["https://evil.example.test/script?secret=yes"]
        self.assertTrue(self.run_flow(session)["ok"])
        payload = self.save.call_args.args[2]
        self.assertNotIn("evil.example.test", json.dumps(payload))
        self.assertNotIn("proxy", payload)

    def test_cached_transport_setup_failure_does_not_start_new_login(self):
        self.load.return_value = self.cache()
        with patch.object(self.protocol, "BrowserSession", side_effect=ConnectionError("private-route")), patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")) as fresh:
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")
        self.assertEqual("cached_session_network_failed", result["error"])
        self.assertFalse(fresh.called)

    def test_real_curl_cookie_container_can_restore_expiring_cache(self):
        from core.network.wreq_transport import Cookies
        self.load.return_value = self.cache()
        self.load.return_value["cookies"][0]["expires"] = 4102444800
        cached = Session()
        cached.session.cookies = Cookies()
        with patch.object(self.protocol, "BrowserSession", return_value=cached), patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")):
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")
        self.assertTrue(result["ok"], result)
        self.assertTrue(result["session_reused"])
        self.assertEqual(4102444800, next(iter(cached.session.cookies.jar)).expires)

    def test_empty_session_is_expired_but_malformed_response_is_not(self):
        fresh = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        self.load.return_value = self.cache()
        cached = Session(routes={("GET", CHAT + "/api/auth/session"): Response({})})
        with patch.object(self.protocol, "BrowserSession", return_value=cached):
            self.assertTrue(self.run_flow(fresh)["ok"])
        cached = Session(routes={("GET", CHAT + "/api/auth/session"): Response(["unexpected"])})
        with patch.object(self.protocol, "BrowserSession", return_value=cached), patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")):
            self.assertEqual("cached_session_invalid_response", self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")["error"])

    def test_corrupt_cookie_payload_is_discarded_before_clean_authentication(self):
        self.load.return_value = {**self.cache(), "cookies": [{"name": "secret", "value": "wrong", "domain": "evil.example.test"}]}
        fresh = Session(routes={("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"})})
        cached = Session()
        with patch.object(self.protocol, "BrowserSession", return_value=cached):
            result = self.run_flow(fresh)
        self.assertTrue(result["ok"])
        self.assertFalse(cached.calls)
        self.assertNotIn("wrong", str(fresh.session.cookies))

    def test_expired_jwt_from_cached_or_fresh_session_never_returns_live(self):
        claims = {"exp": 1, "https://api.openai.com/auth": {"chatgpt_user_id": "u-1", "chatgpt_account_id": "a-1"}, "https://api.openai.com/profile": {"email": EMAIL}}
        encoded = base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=")
        expired = {**SESSION, "accessToken": "header." + encoded + ".signature"}
        fresh = Session(routes={
            ("POST", AUTH + "/api/accounts/password/verify"): Response({"continue_url": CHAT + "/api/auth/callback/openai"}),
            ("GET", CHAT + "/api/auth/session"): Response(expired),
        })
        result = self.run_flow(fresh)
        self.assertFalse(result["ok"])
        self.assertEqual("access_token_expired", result["error"])
        self.assertFalse(self.save.called)
        self.load.return_value = self.cache()
        cached = Session(routes={("GET", CHAT + "/api/auth/session"): Response(expired)})
        with patch.object(self.protocol, "BrowserSession", return_value=cached), patch.object(self.protocol, "_network_preflight_with_retry", side_effect=AssertionError("must not login")):
            result = self.protocol.refresh_access_token(EMAIL, account_id=7, proxy="")
        self.assertFalse(result["ok"])
        self.assertEqual("access_token_expired", result["error"])
        self.assertFalse(self.save.called)
