# -*- coding: utf-8 -*-
import base64
import json
import unittest
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.codex import oauth as codex_oauth
from core.kernels.protocol.local import codex_oauth as protocol_kernel


class _FakeResponse:
    def __init__(self, payload=None, *, status_code=200, headers=None, text=""):
        self._payload = payload or {}
        self.status_code = status_code
        self.headers = headers or {}
        self.text = text

    def json(self):
        return self._payload


class _FakeCookies:
    jar = []

    def __init__(self, values):
        self._values = iter(values)

    def get(self, name):
        return next(self._values)


class CodexOAuthWorkspaceTests(unittest.TestCase):
    def test_protocol_target_id_absent_from_candidates_is_missing(self):
        execution = SimpleNamespace(
            current_workspace_target=lambda: {
                "kind": "team",
                "workspace_id": "target-id",
            },
            decode_auth_session_metadata=lambda raw: raw,
        )
        session = SimpleNamespace(
            session=SimpleNamespace(
                cookies=SimpleNamespace(jar=[], get=lambda _name: None),
            ),
            _codex_auth_session_payload={
                "workspaces": [{"id": "other-id"}],
            },
        )

        result = protocol_kernel._select_workspace_id(execution, session)

        self.assertEqual(result[3], "missing")

    def test_protocol_default_consent_rejects_non_string_workspace_id(self):
        execution = SimpleNamespace(
            current_workspace_target=lambda: None,
            decode_auth_session_metadata=lambda raw: raw,
        )
        session = SimpleNamespace(
            session=SimpleNamespace(
                cookies=SimpleNamespace(jar=[], get=lambda _name: None),
            ),
            _codex_auth_session_payload={
                "workspaces": [{"id": 123}],
            },
        )

        self.assertEqual(
            protocol_kernel._confirmed_consent_workspace_id(execution, session),
            "",
        )

    def test_protocol_default_workspace_id_prefers_cookie_over_cache(self):
        execution = SimpleNamespace(
            current_workspace_target=lambda: None,
            decode_auth_session_metadata=lambda raw: raw,
        )
        session = SimpleNamespace(
            session=SimpleNamespace(
                cookies=SimpleNamespace(
                    jar=[SimpleNamespace(name="oai-client-auth-session", value="cookie")],
                    get=lambda _name: None,
                ),
            ),
            _codex_auth_session_payload={
                "workspaces": [{"id": "cache-id"}],
            },
        )

        execution.current_workspace_id = lambda current: protocol_kernel._current_workspace_id(execution, current)
        execution.clock = SimpleNamespace(monotonic=lambda: 0.0)

        with patch.object(
            execution,
            "decode_auth_session_metadata",
            return_value={"workspaces": [{"id": "cookie-id"}]},
        ):
            result = protocol_kernel._current_workspace_id(execution, session)

        self.assertEqual(result, ("cookie-id", "cookie", True))

    def test_protocol_default_workspace_id_uses_cache_after_first_cookie_without_id(self):
        execution = SimpleNamespace(
            current_workspace_target=lambda: None,
            decode_auth_session_metadata=lambda raw: {
                "workspaces": [{"id": "second-cookie-id"}]
                if raw == "second-cookie"
                else [],
            },
        )
        session = SimpleNamespace(
            session=SimpleNamespace(
                cookies=SimpleNamespace(
                    jar=[
                        SimpleNamespace(name="oai-client-auth-session", value="first-cookie"),
                        SimpleNamespace(name="oai-client-auth-session", value="second-cookie"),
                    ],
                    get=lambda _name: None,
                ),
            ),
            _codex_auth_session_payload={
                "workspaces": [{"id": "cache-id"}],
            },
        )

        result = protocol_kernel._current_workspace_id(execution, session)

        self.assertEqual(result, ("cache-id", "cache", True))

    def test_protocol_default_workspace_id_marks_cache_source_when_cookie_has_no_id(self):
        execution = SimpleNamespace(
            current_workspace_target=lambda: None,
            decode_auth_session_metadata=lambda _raw: {"workspaces": []},
        )
        session = SimpleNamespace(
            session=SimpleNamespace(
                cookies=SimpleNamespace(
                    jar=[
                        SimpleNamespace(name="oai-client-auth-session", value="first-cookie"),
                    ],
                    get=lambda _name: None,
                ),
            ),
            _codex_auth_session_payload={
                "workspaces": [{"id": "cache-id"}],
            },
        )

        result = protocol_kernel._current_workspace_id(execution, session)

        self.assertEqual(result, ("cache-id", "cache", True))

    def test_sub2_callback_submission_survives_workspace_guard_failure(self):
        callback_url = "http://localhost:1455/auth/callback?code=fixture&state=state"
        workspace_error = codex_oauth.CodexWorkspaceError(
            "codex_workspace_mismatch",
            "workspace mismatch",
        )
        with ExitStack() as stack:
            stack.enter_context(patch.object(codex_oauth, "CodexAuthPageSession", return_value=SimpleNamespace(close=Mock())))
            stack.enter_context(patch.object(codex_oauth, "_codex_auth_url_source", return_value="sub2"))
            stack.enter_context(patch.object(
                codex_oauth, "_request_sub2_authorize_url",
                return_value={"state": "state", "auth_url": "https://auth.example.test/sub2", "session_id": "session"},
            ))
            stack.enter_context(patch.object(codex_oauth, "check_cancelled"))
            stack.enter_context(patch.object(codex_oauth, "report_stage"))
            stack.enter_context(patch.object(codex_oauth, "human_delay"))
            stack.enter_context(patch.object(codex_oauth, "network_preflight"))
            stack.enter_context(patch.object(codex_oauth, "_bootstrap_authorize"))
            stack.enter_context(patch.object(
                codex_oauth, "_submit_email",
                return_value=("callback", callback_url, 100.0),
            ))
            stack.enter_context(patch.object(
                codex_oauth, "_login_target", return_value=(callback_url, True),
            ))
            stack.enter_context(patch.object(codex_oauth, "_extract_code", return_value="fixture"))
            submit = stack.enter_context(patch.object(
                codex_oauth, "_submit_sub2_callback", return_value={"ok": True},
            ))
            stack.enter_context(patch.object(
                codex_oauth, "_remote_callback_result", side_effect=workspace_error,
            ))

            result = codex_oauth.run_codex_oauth(
                "account@example.test",
                proxy="",
                force=True,
                driver_override="protocol",
                workspace_target={"kind": "team", "workspace_id": "target"},
            )

        submit.assert_called_once()
        self.assertEqual(result["cause_code"], "codex_workspace_mismatch")
        self.assertTrue(result["callback_submitted"])
        self.assertFalse(result["credential_confirmed"])

    def test_post_json_caches_auth_session_metadata(self):
        response = _FakeResponse({
            "oai-client-auth-session": {
                "workspaces": [{"id": "workspace-from-response"}],
            },
        })
        session = SimpleNamespace(
            get_auth_headers=Mock(return_value={}),
            post=Mock(return_value=response),
        )

        result = codex_oauth._post_json(
            session,
            "https://auth.openai.com/api/accounts/phone-otp/validate",
            {"code": "123456"},
            referer="https://auth.openai.com/phone-verification",
        )

        self.assertIs(result, response)
        self.assertEqual(
            "workspace-from-response",
            session._codex_auth_session_payload["workspaces"][0]["id"],
        )

    def test_workspace_id_falls_back_to_cached_auth_metadata(self):
        cookies = _FakeCookies([None])
        session = SimpleNamespace(
            session=SimpleNamespace(cookies=cookies),
            _codex_auth_session_payload={
                "workspaces": [{"id": "workspace-from-cache"}],
            },
        )

        with patch.object(codex_oauth, "_WORKSPACE_COOKIE_WAIT_SECONDS", 0):
            result = codex_oauth._get_workspace_id(session)

        self.assertEqual("workspace-from-cache", result)

    def test_workspace_id_waits_for_cookie_before_failing(self):
        payload = {"workspaces": [{"id": "workspace-from-cookie"}]}
        encoded = base64.urlsafe_b64encode(
            json.dumps(payload).encode("utf-8")
        ).decode("ascii").rstrip("=")
        cookies = _FakeCookies([None, encoded + ".signature"])
        session = SimpleNamespace(
            session=SimpleNamespace(cookies=cookies),
            _codex_auth_session_payload={},
        )

        with patch.object(codex_oauth, "_WORKSPACE_COOKIE_WAIT_SECONDS", 1.0), patch.object(
            codex_oauth, "_WORKSPACE_POLL_INTERVAL_SECONDS", 0.2
        ), patch.object(codex_oauth.time, "monotonic", side_effect=[100.0, 100.1]), patch.object(
            codex_oauth.time, "sleep"
        ) as wait:
            result = codex_oauth._get_workspace_id(session)

        self.assertEqual("workspace-from-cookie", result)
        wait.assert_called_once_with(0.2)

    def test_phone_verification_returns_validation_payload(self):
        http = SimpleNamespace(close=Mock())
        send_response = _FakeResponse({})
        validation_response = _FakeResponse({
            "continue_url": "/sign-in-with-chatgpt/codex/consent",
        })

        with patch.object(codex_oauth.sms_provider, "_http", return_value=http), patch.object(
            codex_oauth.sms_provider, "acquire_number", return_value=("activation-1", "15500000000")
        ), patch.object(codex_oauth.sms_provider, "set_status"), patch.object(
            codex_oauth.sms_provider, "wait_for_sms_code", return_value="123456"
        ), patch.object(codex_oauth.sms_provider, "complete"), patch.object(
            codex_oauth, "_post_json", side_effect=[send_response, validation_response]
        ), patch.object(codex_oauth, "check_cancelled"), patch.object(
            codex_oauth._cfg, "SMS_MAX_RETRIES", 1
        ):
            result = codex_oauth._do_phone_verification(object())

        self.assertEqual(validation_response.json(), result)
        http.close.assert_called_once_with()

    def test_login_continue_follows_redirect_to_callback(self):
        callback_url = "http://localhost:1455/auth/callback?code=abc&state=state-1"
        session = SimpleNamespace(
            get_auth_navigate_headers=Mock(return_value={}),
            get=Mock(return_value=_FakeResponse(headers={"Location": callback_url})),
        )

        result = codex_oauth._follow_login_continue(
            session, "/api/accounts/continue", "state-1"
        )

        self.assertEqual(callback_url, result)
        session.get.assert_called_once_with(
            "https://auth.openai.com/api/accounts/continue",
            headers={},
            allow_redirects=False,
        )


if __name__ == "__main__":
    unittest.main()
