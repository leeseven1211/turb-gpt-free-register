# -*- coding: utf-8 -*-
"""Platform OAuth 只使用现有会话，回调码与换票结果必须匹配目标账号。"""
from __future__ import annotations

import base64
import gzip
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import mkdtemp
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import urlencode, urlsplit

from core.integrations.c2a import platform_oauth


CLIENT_ID = "app_2SKx67EdpoN0G6j64rFvigXD"
CALLBACK = "https://platform.openai.com/auth/callback"
EMAIL = "person@example.test"
PRIVATE_CODE = "private-fixture-authorization-code"
PRIVATE_RT = "private-fixture-platform-refresh-token"


def jwt(claims):
    def segment(value):
        return base64.urlsafe_b64encode(json.dumps(value).encode()).decode().rstrip("=")

    return f"{segment({'alg': 'RS256', 'typ': 'JWT'})}.{segment(claims)}.fixture-signature"


def access_token(**updates):
    return jwt({
        "client_id": CLIENT_ID, "exp": 4_000_000_000,
        "https://api.openai.com/profile": {"email": EMAIL},
        "https://api.openai.com/auth": {"user_id": "user-target", "chatgpt_account_id": "ws-target"},
        **updates,
    })


class Response:
    def __init__(self, status=200, payload=None, *, location=None, text="", headers=None):
        self.status_code = status
        self.payload = payload
        self.text = text
        self.headers = dict(headers or {})
        if location is not None:
            self.headers["Location"] = location

    def json(self):
        if isinstance(self.payload, Exception):
            raise self.payload
        return self.payload


class Session:
    """仅替代 HTTP 边界，保留待测授权参数、跳转与换票处理。"""

    def __init__(self, *, redirect=None, token_response=None, authorize_response=None):
        self.device_id = "fixture-device-id"
        self.calls = []
        self.params = {}
        self.redirect = redirect
        self.authorize_response = authorize_response
        self.token_response = token_response or Response(payload={
            "access_token": access_token(), "refresh_token": PRIVATE_RT,
        })
        self.session = SimpleNamespace(get=self.forbidden_raw_request, post=self.forbidden_raw_request)

    @staticmethod
    def get_auth_navigate_headers(*, referer):
        return {"accept": "text/html", "referer": referer, "sec-fetch-mode": "navigate"}

    @staticmethod
    def forbidden_raw_request(*args, **kwargs):
        raise AssertionError("必须保留 BrowserSession 的请求画像与观察")

    def get(self, url, **kwargs):
        self.calls.append(("GET", url, kwargs))
        if "params" in kwargs:
            self.params = kwargs["params"]
        if isinstance(self.authorize_response, Exception):
            raise self.authorize_response
        if self.authorize_response is not None:
            return self.authorize_response(self) if callable(self.authorize_response) else self.authorize_response
        location = self.redirect(self) if self.redirect else CALLBACK + "?" + urlencode({
            "code": PRIVATE_CODE, "state": self.params["state"],
        })
        return Response(307, location=location)

    def post(self, url, **kwargs):
        self.calls.append(("POST", url, kwargs))
        if isinstance(self.token_response, Exception):
            raise self.token_response
        return self.token_response(self) if callable(self.token_response) else self.token_response


class WreqResponseSession(Session):
    """仅替代远端 I/O，保留真实 wreq 响应与响应头适配。"""

    @staticmethod
    def _adapt(response, url):
        import wreq
        from core.network.wreq_transport import WreqHttpResponse

        body = json.dumps(response.payload) if response.payload is not None else response.text
        return WreqHttpResponse(SimpleNamespace(
            status=response.status_code, url=url, headers=wreq.HeaderMap(response.headers), text=lambda: body,
        ))

    def get(self, url, **kwargs):
        return self._adapt(super().get(url, **kwargs), url)

    def post(self, url, **kwargs):
        return self._adapt(super().post(url, **kwargs), url)


class PlatformOAuthTests(unittest.TestCase):
    def assert_error(self, session, code, **kwargs):
        with self.assertRaises(platform_oauth.PlatformOAuthError) as raised:
            platform_oauth.obtain_platform_credentials(session, EMAIL, **kwargs)
        error = raised.exception
        self.assertEqual(code, error.code)
        self.assertEqual("c2a_platform_oauth", error.stage)
        for value in (PRIVATE_CODE, PRIVATE_RT, EMAIL, "private-exception", "private-body"):
            self.assertNotIn(value, str(error))
            self.assertNotIn(value, repr(error))
        self.assertIsNone(error.__cause__)
        return error

    def test_live_session_authorizes_with_independent_pkce_and_never_visits_callback(self):
        session = Session()
        result = platform_oauth.obtain_platform_credentials(
            session, " Person@Example.test ", target_user_id="user-target", target_workspace_id="ws-target",
        )

        self.assertEqual(access_token(), result.access_token)
        self.assertEqual(PRIVATE_RT, result.refresh_token)
        self.assertEqual("", result.id_token)
        self.assertEqual(4_000_000_000, result.expires_at)
        self.assertNotIn(result.access_token, repr(result))
        self.assertNotIn(PRIVATE_RT, repr(result))
        self.assertEqual(["GET", "POST"], [call[0] for call in session.calls])
        self.assertEqual("https://auth.openai.com/api/accounts/authorize", session.calls[0][1])
        self.assertEqual("https://auth.openai.com/api/accounts/oauth/token", session.calls[1][1])
        params = session.params
        for key, value in {
            "client_id": CLIENT_ID, "redirect_uri": CALLBACK, "response_type": "code",
            "scope": "openid profile email offline_access", "audience": "https://api.openai.com/v1",
            "response_mode": "query", "code_challenge_method": "S256", "device_id": "fixture-device-id",
            "login_hint": EMAIL, "screen_hint": "login_or_signup", "issuer": "https://auth.openai.com",
            "auth0Client": "eyJuYW1lIjoiYXV0aDAtc3BhLWpzIiwidmVyc2lvbiI6IjEuMjEuMCJ9",
        }.items():
            self.assertEqual(value, params[key])
        self.assertNotIn("prompt", params)
        self.assertNotIn("max_age", params)
        self.assertEqual("navigate", session.calls[0][2]["headers"]["sec-fetch-mode"])
        self.assertEqual("https://platform.openai.com/", session.calls[0][2]["headers"]["referer"])
        self.assertNotEqual(params["state"], params["nonce"])
        body = session.calls[1][2]["json"]
        self.assertEqual({"grant_type", "client_id", "code", "code_verifier", "redirect_uri"}, set(body))
        self.assertEqual(PRIVATE_CODE, body["code"])
        self.assertEqual(CLIENT_ID, body["client_id"])
        self.assertEqual(CALLBACK, body["redirect_uri"])
        self.assertEqual("authorization_code", body["grant_type"])
        expected = base64.urlsafe_b64encode(hashlib.sha256(body["code_verifier"].encode()).digest()).decode().rstrip("=")
        self.assertEqual(expected, params["code_challenge"])
        self.assertTrue(all(call[2]["allow_redirects"] is False for call in session.calls))
        self.assertEqual(
            "eyJuYW1lIjoiYXV0aDAtc3BhLWpzIiwidmVyc2lvbiI6IjEuMjEuMCJ9",
            session.calls[1][2]["headers"]["auth0-client"],
        )

    def test_wreq_redirect_headers_allow_authorization_and_token_exchange(self):
        for status, header in ((302, "Location"), (307, "location"), (302, "lOcAtIoN")):
            with self.subTest(status=status, header=header):
                session = WreqResponseSession(authorize_response=lambda s: Response(status, headers={
                    header: CALLBACK + "?" + urlencode({"code": PRIVATE_CODE, "state": s.params["state"]}),
                }))

                result = platform_oauth.obtain_platform_credentials(session, EMAIL)

                self.assertEqual(PRIVATE_RT, result.refresh_token)
                self.assertEqual(["GET", "POST"], [call[0] for call in session.calls])
                self.assertEqual("https://auth.openai.com/api/accounts/oauth/token", session.calls[1][1])
                self.assertEqual(PRIVATE_CODE, session.calls[1][2]["json"]["code"])
                self.assertTrue(all(call[2]["allow_redirects"] is False for call in session.calls))

    def test_wreq_redirect_headers_still_reject_untrusted_targets_before_token_exchange(self):
        for target in ("https://evil.test/", "https://platform.openai.com.evil.test/auth/callback"):
            with self.subTest(target=target):
                session = WreqResponseSession(authorize_response=Response(302, location=target))
                self.assert_error(session, "c2a_platform_redirect_rejected")
                self.assertEqual(["GET"], [call[0] for call in session.calls])

    def test_wreq_cf_mitigated_header_classifies_challenge_without_body_markers(self):
        for phase in ("authorize_response", "token_response"):
            with self.subTest(phase=phase):
                session = WreqResponseSession(**{
                    phase: Response(403, headers={"Cf-Mitigated": "challenge"}, text="private-body"),
                })
                self.assert_error(session, "c2a_platform_cloudflare_challenge")
                self.assertEqual(
                    ["GET"] if phase == "authorize_response" else ["GET", "POST"],
                    [call[0] for call in session.calls],
                )

    def test_each_attempt_has_new_authorization_state_nonce_and_verifier(self):
        first, second = Session(), Session()
        for session in (first, second):
            platform_oauth.obtain_platform_credentials(session, EMAIL)
        for key in ("state", "nonce", "code_challenge"):
            self.assertNotEqual(first.params[key], second.params[key])

    def test_callback_requires_one_matching_state_and_one_code(self):
        for suffix, code in (
            ("code=secret&state=wrong", "c2a_platform_state_mismatch"),
            ("code=secret", "c2a_platform_state_mismatch"),
            ("code=secret&state={state}&state={state}", "c2a_platform_state_mismatch"),
            ("code=secret&state=", "c2a_platform_state_mismatch"),
            ("code=secret&state=%C3%A9", "c2a_platform_state_mismatch"),
            ("state={state}", "c2a_platform_callback_invalid"),
            ("code=&state={state}", "c2a_platform_callback_invalid"),
            ("code=a&code=b&state={state}", "c2a_platform_callback_invalid"),
        ):
            with self.subTest(suffix=suffix):
                session = Session(redirect=lambda s: CALLBACK + "?" + suffix.format(state=s.params["state"]))
                self.assert_error(session, code)
                self.assertEqual(["GET"], [call[0] for call in session.calls])

    def test_redirect_rejects_untrusted_origin_credentials_ports_and_fragments(self):
        for target in (
            "http://platform.openai.com/auth/callback", "https://platform.openai.com.evil.test/auth/callback",
            "https://platform.openai.com:444/auth/callback", "https://user@platform.openai.com/auth/callback",
            "https://platform.openai.com/auth/callback/extra", "https://platform.openai.com/auth/callback#fragment",
            "https://platform.openai.com/auth/callback#",
            "https://evil.test/", "https://auth.openai.com:444/continue", "https://auth.openai.com/continue#fragment",
        ):
            with self.subTest(target=target):
                session = Session(redirect=lambda s: target)
                self.assert_error(session, "c2a_platform_redirect_rejected")
                self.assertEqual(1, len(session.calls))

    def test_authorization_error_is_classified_without_remote_description(self):
        for remote, expected in (
            ("login_required", "c2a_platform_login_required"),
            ("consent_required", "c2a_platform_consent_required"),
            ("account_selection_required", "c2a_platform_account_selection_required"),
            ("interaction_required", "c2a_platform_interaction_required"),
            ("access_denied", "c2a_platform_authorization_rejected"),
        ):
            with self.subTest(remote=remote):
                session = Session(redirect=lambda s: CALLBACK + "?" + urlencode({
                    "state": s.params["state"], "error": remote, "error_description": "private-body",
                }))
                self.assert_error(session, expected)

    def test_authenticated_get_that_requires_interaction_does_not_submit_a_form(self):
        for page, code in (
            ("login", "c2a_platform_login_required"),
            ("consent", "c2a_platform_consent_required"),
            ("select_account", "c2a_platform_account_selection_required"),
        ):
            with self.subTest(page=page):
                session = Session(authorize_response=Response(payload={"page": {"type": page}}))
                self.assert_error(session, code)
                self.assertEqual(["GET"], [call[0] for call in session.calls])

    def test_same_origin_redirects_are_bounded_and_callback_is_never_fetched(self):
        session = Session(authorize_response=Response(302, location="/continue"))
        self.assert_error(session, "c2a_platform_redirect_limit")
        self.assertLessEqual(len(session.calls), 10)
        self.assertTrue(all(urlsplit(call[1]).hostname == "auth.openai.com" for call in session.calls))

    def test_same_origin_redirect_keeps_private_query_out_of_request_url(self):
        session = Session()
        original_get = session.get

        def get(url, **kwargs):
            if not session.calls:
                original_get(url, **kwargs)
                return Response(302, location="/continue?session=private-fixture-query")
            self.assertEqual("https://auth.openai.com/continue", url)
            self.assertEqual({"session": ["private-fixture-query"]}, kwargs["params"])
            # 后续回调仍关联最初授权请求的 state。
            session.calls.append(("GET", url, kwargs))
            return Response(307, location=CALLBACK + "?" + urlencode({"code": PRIVATE_CODE, "state": session.params["state"]}))

        session.get = get
        result = platform_oauth.obtain_platform_credentials(session, EMAIL)
        self.assertEqual(PRIVATE_RT, result.refresh_token)

    def test_known_auth_html_forms_are_classified_without_submission(self):
        for action, expected in (
            ("/log-in", "c2a_platform_login_required"),
            ("/consent", "c2a_platform_consent_required"),
            ("/select-account", "c2a_platform_account_selection_required"),
        ):
            with self.subTest(action=action):
                session = Session(authorize_response=Response(text=f'<form action="{action}" method="post"></form>'))
                self.assert_error(session, expected)
                self.assertEqual(["GET"], [call[0] for call in session.calls])

    def test_token_reply_requires_valid_identity_client_and_unexpired_jwt(self):
        for token, code in (
            ("malformed-private-token", "c2a_platform_credentials_invalid"),
            (access_token(exp=1), "c2a_platform_credentials_expired"),
            (access_token(exp=True), "c2a_platform_credentials_invalid"),
            (access_token(exp=float("nan")), "c2a_platform_credentials_invalid"),
            (access_token(client_id="other-client"), "c2a_platform_client_mismatch"),
            (access_token(**{"https://api.openai.com/profile": {"email": "other@example.test"}}), "c2a_platform_identity_mismatch"),
            (access_token(**{"https://api.openai.com/profile": {}}), "c2a_platform_identity_mismatch"),
            (access_token(email="other@example.test"), "c2a_platform_identity_mismatch"),
        ):
            with self.subTest(code=code, token_prefix=token[:8]):
                session = Session(token_response=Response(payload={"access_token": token, "refresh_token": PRIVATE_RT}))
                self.assert_error(session, code)

    def test_optional_target_user_and_workspace_cannot_change(self):
        for kwargs in ({"target_user_id": "other-user"}, {"target_workspace_id": "other-workspace"}):
            with self.subTest(kwargs=kwargs):
                self.assert_error(Session(), "c2a_platform_identity_mismatch", **kwargs)

    def test_platform_identity_without_chatgpt_workspace_matches_confirmed_user_and_email(self):
        token = access_token(**{"https://api.openai.com/auth": {
            "amr": ["pwd"], "chatgpt_compute_residency": "no_constraint",
            "chatgpt_data_residency": "no_constraint", "user_id": "user-target",
        }})
        session = Session(token_response=Response(payload={"access_token": token, "refresh_token": PRIVATE_RT}))

        result = platform_oauth.obtain_platform_credentials(
            session, EMAIL, target_user_id="user-target", target_workspace_id="ws-target",
        )

        self.assertEqual(token, result.access_token)
        self.assertEqual(PRIVATE_RT, result.refresh_token)

    def test_confirmed_user_is_required_and_chatgpt_user_claim_has_priority(self):
        for auth, expected in (
            ({"user_id": "other-user"}, "c2a_platform_identity_mismatch"),
            ({}, "c2a_platform_identity_mismatch"),
            ({"chatgpt_user_id": "user-target", "user_id": "platform-subject"}, None),
            ({"chatgpt_user_id": "other-user", "user_id": "user-target"}, "c2a_platform_identity_mismatch"),
            ({"user_id": "user-target", "chatgpt_account_id": "other-workspace"}, "c2a_platform_identity_mismatch"),
        ):
            with self.subTest(auth=auth):
                token = access_token(**{"https://api.openai.com/auth": auth})
                session = Session(token_response=Response(payload={"access_token": token, "refresh_token": PRIVATE_RT}))
                kwargs = {"target_user_id": "user-target", "target_workspace_id": "ws-target"}
                if expected:
                    self.assert_error(session, expected, **kwargs)
                else:
                    result = platform_oauth.obtain_platform_credentials(session, EMAIL, **kwargs)
                    self.assertEqual(token, result.access_token)

    def test_missing_or_nonstring_credentials_are_rejected(self):
        for payload, expected in (
            ({"access_token": access_token()}, "c2a_platform_refresh_token_missing"),
            ({"access_token": access_token(), "refresh_token": {}}, "c2a_platform_refresh_token_missing"),
            ({"refresh_token": PRIVATE_RT}, "c2a_platform_access_token_missing"),
            ({"access_token": True, "refresh_token": PRIVATE_RT}, "c2a_platform_access_token_missing"),
            ([], "c2a_platform_response_invalid"),
            (ValueError("private-body"), "c2a_platform_response_invalid"),
        ):
            with self.subTest(expected=expected):
                self.assert_error(Session(token_response=Response(payload=payload)), expected)

    def test_optional_id_token_must_match_nonce_client_and_email(self):
        def response(session, **updates):
            token = jwt({"aud": CLIENT_ID, "email": EMAIL, "exp": 4_000_000_000, "nonce": session.params["nonce"], **updates})
            return Response(payload={"access_token": access_token(), "refresh_token": PRIVATE_RT, "id_token": token})

        session = Session(token_response=response)
        result = platform_oauth.obtain_platform_credentials(session, EMAIL)
        self.assertTrue(result.id_token)
        self.assertNotIn(result.id_token, repr(result))
        for updates, code in (
            ({"nonce": "other-nonce"}, "c2a_platform_nonce_mismatch"),
            ({"aud": "other-client"}, "c2a_platform_client_mismatch"),
            ({"email": "other@example.test"}, "c2a_platform_identity_mismatch"),
        ):
            with self.subTest(code=code):
                self.assert_error(Session(token_response=lambda s: response(s, **updates)), code)

    def test_id_token_without_nonce_does_not_require_an_unobserved_claim(self):
        session = Session(token_response=Response(payload={
            "access_token": access_token(), "refresh_token": PRIVATE_RT,
            "id_token": jwt({"aud": CLIENT_ID, "email": EMAIL, "exp": 4_000_000_000}),
        }))
        result = platform_oauth.obtain_platform_credentials(session, EMAIL)
        self.assertEqual(PRIVATE_RT, result.refresh_token)

    def test_http_failures_have_finite_codes_and_do_not_repeat_token_exchange(self):
        for status, headers, text, code in (
            (401, {}, "private-body", "c2a_platform_unauthorized"),
            (403, {"cf-mitigated": "challenge"}, "private-body", "c2a_platform_cloudflare_challenge"),
            (403, {"server": "cloudflare"}, "private-body", "c2a_platform_forbidden"),
            (429, {}, "private-body", "c2a_platform_rate_limited"),
            (503, {}, "private-body", "c2a_platform_service_unavailable"),
            (400, {}, "private-body", "c2a_platform_http_rejected"),
            (302, {"Location": "https://evil.test"}, "", "c2a_platform_http_rejected"),
        ):
            with self.subTest(status=status, code=code):
                session = Session(token_response=Response(status, headers=headers, text=text))
                self.assert_error(session, code)
                self.assertEqual(["GET", "POST"], [call[0] for call in session.calls])

    def test_transport_errors_are_sanitized_and_never_retried(self):
        for error, expected in (
            (TimeoutError("private-exception " + PRIVATE_CODE), "c2a_platform_timeout"),
            (ConnectionError("private-exception " + PRIVATE_RT), "c2a_platform_connection_failed"),
            (RuntimeError("private-exception " + EMAIL), "c2a_platform_request_failed"),
        ):
            with self.subTest(expected=expected):
                session = Session(token_response=error)
                self.assert_error(session, expected)
                self.assertEqual(2, len(session.calls))

    def test_checkpoint_cancellation_propagates_before_next_request(self):
        class Cancelled(RuntimeError):
            pass

        cancellation = Cancelled("fixture-cancelled")
        for before_request in (1, 2):
            with self.subTest(before_request=before_request):
                session = Session()
                count = 0

                def checkpoint():
                    nonlocal count
                    count += 1
                    if count == before_request:
                        raise cancellation

                with self.assertRaises(Cancelled) as raised:
                    platform_oauth.obtain_platform_credentials(session, EMAIL, checkpoint=checkpoint)
                self.assertIs(cancellation, raised.exception)
                self.assertEqual(before_request - 1, len(session.calls))

    def test_inherited_at_recovery_scope_is_suspended_and_restored(self):
        from core.network.at_transport_recovery import AtRecoveryScope, current_scope

        class RecoveringSession(Session):
            def get(self, url, **kwargs):
                self.assert_scope_suspended()
                return super().get(url, **kwargs)

            def post(self, url, **kwargs):
                self.assert_scope_suspended()
                return super().post(url, **kwargs)

            @staticmethod
            def assert_scope_suspended():
                if current_scope() is not None:
                    raise AssertionError("Platform OAuth 不得继承 AT 自动重发")

        scope = AtRecoveryScope()
        with scope.activate():
            self.assert_error(RecoveringSession(token_response=TimeoutError()), "c2a_platform_timeout")
            self.assertIs(scope, current_scope())
        self.assertIsNone(current_scope())

    def test_platform_payload_skips_full_debug_capture_and_restores_outer_capture_on_every_exit(self):
        from core.auth.protocol.session import BrowserSession
        from core.network.protocol_traffic import ProtocolTrafficCapture
        from core.operations.debug import OperationDebugSession
        from core.registration import debug as registration_debug

        class Cancelled(RuntimeError):
            pass

        for outcome in ("success", "timeout", "cancelled"):
            with self.subTest(outcome=outcome):
                artifact_root = Path(mkdtemp(prefix="turb-platform-oauth-debug-"))
                private_id_token = jwt({"aud": CLIENT_ID, "email": EMAIL, "exp": 4_000_000_000})
                payload = {"access_token": access_token(), "refresh_token": PRIVATE_RT, "id_token": private_id_token}
                transport = Session(token_response=(
                    TimeoutError("private-exception " + PRIVATE_RT) if outcome == "timeout"
                    else Response(payload=payload, text=json.dumps(payload))
                ))
                browser = BrowserSession(proxy="", detect_exit_geo=False)
                browser.protocol_traffic = ProtocolTrafficCapture({})
                before_url = "https://auth.openai.com/ordinary-refresh-before"
                after_url = "https://auth.openai.com/ordinary-refresh-after"

                def get(url, **kwargs):
                    if url in {before_url, after_url}:
                        return Response(payload={}, text="普通刷新抓包样本")
                    return transport.get(url, **kwargs)

                def checkpoint():
                    if outcome == "cancelled" and transport.calls:
                        raise Cancelled("fixture-cancelled")

                with (
                    patch.object(registration_debug, "_ARTIFACT_ROOT", artifact_root),
                    patch("core.browser.traffic.persist_summary"),
                    patch.object(browser.session, "get", side_effect=get),
                    patch.object(browser.session, "post", side_effect=transport.post),
                ):
                    debug_session = OperationDebugSession({
                        "id": -71, "job_uuid": "operation-platform-fixture", "progress_stage": "preflight",
                    }, capture_mode="full")
                    token = registration_debug._CURRENT_SESSION.set(debug_session)
                    try:
                        browser.get(before_url)
                        if outcome == "success":
                            result = platform_oauth.obtain_platform_credentials(browser, EMAIL, checkpoint=checkpoint)
                            self.assertEqual(PRIVATE_RT, result.refresh_token)
                        else:
                            expected = Cancelled if outcome == "cancelled" else platform_oauth.PlatformOAuthError
                            with self.assertRaises(expected):
                                platform_oauth.obtain_platform_credentials(browser, EMAIL, checkpoint=checkpoint)
                        self.assertIs(debug_session, registration_debug.current_session())
                        browser.get(after_url)
                    finally:
                        registration_debug._CURRENT_SESSION.reset(token)
                        debug_session.finalize("success")
                        browser.close()

                with gzip.open(debug_session.events_path, "rt", encoding="utf-8") as stream:
                    captured = stream.read()
                rows = [json.loads(line) for line in captured.splitlines()]
                urls = [row["url"] for row in rows if row.get("kind") == "network_request"]
                self.assertEqual([before_url, after_url], urls)
                secrets_seen = [PRIVATE_CODE, PRIVATE_RT, access_token(), private_id_token]
                for method, _, kwargs in transport.calls:
                    if method == "POST":
                        secrets_seen.append(kwargs["json"]["code_verifier"])
                for secret in secrets_seen:
                    self.assertNotIn(secret, captured)
                self.assertEqual(3 if outcome == "cancelled" else 4, browser.protocol_traffic.snapshot()["request_count"])


if __name__ == "__main__":
    unittest.main()
