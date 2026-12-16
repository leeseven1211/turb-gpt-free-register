"""统一认证状态机的离线挑战和密码证据契约。"""
from dataclasses import replace
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock
from urllib.parse import urlparse

from core.kernels.protocol.local.refresh_at.authentication import AuthenticateDependencies, _authenticate


_AUTH = "https://auth.openai.com"
_PASSWORD = _AUTH + "/log-in/password"
_EMAIL = _AUTH + "/email-verification"
_FINAL = "https://chatgpt.com/"


class AuthError(Exception):
    def __init__(self, code, **details):
        self.code = code
        self.diagnostics = {}
        self.__dict__.update(details)
        super().__init__(code)


class Cancelled(Exception):
    pass


class LeaseLost(Exception):
    pass


class RouteHalt(BaseException):
    pass


class UnifiedProtocolFlowTests(TestCase):
    def setUp(self):
        self.session = SimpleNamespace(get_auth_headers=Mock(return_value={}), observe_url=Mock())
        self.info = {"accessToken": "offline-token"}
        self.progress = {"methods": []}
        self.deps = AuthenticateDependencies(
            time=SimpleNamespace(time=lambda: 123.0), urlparse=urlparse,
            OperationCancelled=Cancelled, OperationLeaseLost=LeaseLost, ProtocolV2AuthError=AuthError,
            _AUTH=_AUTH, _client_auth_context=Mock(return_value={}),
            _continue=lambda payload: payload.get("continue_url", ""), _error=AuthError,
            _factor=Mock(return_value="factor"), _follow=Mock(side_effect=[_PASSWORD, _FINAL]),
            _mfa_issue_challenge=Mock(), _mfa_verify=Mock(return_value={"continue_url": _FINAL}),
            _password_verify=Mock(return_value={"continue_url": _FINAL}),
            _post_json=Mock(return_value={"continue_url": _FINAL}),
            _read_session=Mock(return_value=self.info), _reraise_control=Mock(),
            _totp_code=Mock(return_value="000000"), _validate_with_retry=Mock(),
            _workspace=Mock(return_value="workspace"), account_email_is_invalid=Mock(return_value=False),
            otp_failure_diagnostics=Mock(return_value={"error_code": "offline_error"}),
            send_email_otp=Mock(), wait_for_otp=Mock(return_value="000000"), current_scope=lambda: None,
        )

    def execute(self, *, password="candidate", require_password=False, **extra):
        return _authenticate(
            self.session, "https://auth.openai.com/authorize", email="offline@example.test", target={},
            password=password, secret="offline-secret", progress=self.progress,
            require_password=require_password, _deps=self.deps, **extra,
        )

    def test_password_success_proves_this_submission(self):
        info, methods = self.execute(require_password=True)
        self.assertIs(info, self.info)
        self.assertEqual(methods, ["password"])
        self.deps._password_verify.assert_called_once_with(self.session, "candidate")
        self.deps.send_email_otp.assert_not_called()

    def test_cookie_only_result_cannot_confirm_candidate(self):
        self.deps = replace(self.deps, _follow=Mock(side_effect=[_FINAL, _FINAL]))
        with self.assertRaisesRegex(AuthError, "password_verification_required"):
            self.execute(require_password=True)
        self.deps._read_session.assert_not_called()
        self.deps._password_verify.assert_not_called()

    def test_existing_progress_is_not_password_submission_evidence(self):
        self.progress["methods"].append("password")
        self.deps = replace(self.deps, _follow=Mock(side_effect=[_FINAL, _FINAL]))
        with self.assertRaisesRegex(AuthError, "password_verification_required"):
            self.execute(require_password=True)
        self.deps._read_session.assert_not_called()

    def test_missing_required_password_stops_before_navigation(self):
        with self.assertRaisesRegex(AuthError, "password_missing"):
            self.execute(password="", require_password=True)
        self.deps._follow.assert_not_called()

    def test_unoffered_password_rejects_before_email_otp(self):
        self.deps = replace(self.deps, _follow=Mock(side_effect=[_EMAIL, _EMAIL]))
        with self.assertRaisesRegex(AuthError, "password_verification_required"):
            self.execute(require_password=True)
        self.deps.send_email_otp.assert_not_called()
        self.deps.wait_for_otp.assert_not_called()
        self.deps._post_json.assert_not_called()

    def test_password_rejection_does_not_fall_back_inside_flow(self):
        rejection = AuthError("password_rejected")
        self.deps._password_verify.side_effect = rejection
        with self.assertRaises(AuthError) as caught:
            self.execute(require_password=True, allow_password_email_fallback=True)
        self.assertIs(caught.exception, rejection)
        self.assertEqual(self.progress["methods"], [])
        self.deps.send_email_otp.assert_not_called()
        self.deps._read_session.assert_not_called()

    def test_password_then_email_otp_retains_both_facts(self):
        self.deps._password_verify.return_value = {"continue_url": _EMAIL}
        info, methods = self.execute(require_password=True)
        self.assertIs(info, self.info)
        self.assertEqual(methods, ["password", "email_otp"])
        self.deps.send_email_otp.assert_called_once_with(self.session)

    def test_email_only_flow_still_supported_for_regular_refresh(self):
        self.deps = replace(self.deps, _follow=Mock(side_effect=[_EMAIL, _FINAL]))
        _, methods = self.execute(password="")
        self.assertEqual(methods, ["email_otp"])
        self.deps._password_verify.assert_not_called()

    def test_offered_password_navigation_is_probed_once(self):
        self.deps = replace(self.deps, _follow=Mock(side_effect=[_EMAIL, _PASSWORD, _FINAL]))
        _, methods = self.execute(require_password=True)
        self.assertEqual(methods, ["password"])
        self.assertEqual(self.deps._follow.call_count, 3)
        self.deps._follow.assert_any_call(self.session, _PASSWORD, referer=_EMAIL)

    def test_challenge_fact_survives_final_session_failure(self):
        failure = AuthError("session_fetch_failed")
        self.deps._read_session.side_effect = failure
        with self.assertRaises(AuthError) as caught:
            self.execute(require_password=True)
        self.assertIs(caught.exception, failure)
        self.assertEqual(self.progress["methods"], ["password"])

    def test_route_control_signal_is_same_object(self):
        signal = RouteHalt("offline-control")
        self.deps._password_verify.side_effect = signal
        with self.assertRaises(RouteHalt) as caught:
            self.execute()
        self.assertIs(caught.exception, signal)
        self.deps._read_session.assert_not_called()

    def test_scoped_otp_uses_existing_structured_validator(self):
        self.deps = replace(self.deps, current_scope=lambda: object(), _follow=Mock(side_effect=[_EMAIL, _FINAL]))
        self.deps._validate_with_retry.side_effect = lambda session, email, at, *, at_validator: at_validator("000000")
        _, methods = self.execute(password="")
        self.assertEqual(methods, ["email_otp"])
        self.deps.send_email_otp.assert_not_called()
        self.deps.wait_for_otp.assert_not_called()
        self.assertEqual(self.deps._post_json.call_args.kwargs["operation"], "email_otp_validate")

    def test_mfa_context_updated_before_challenge(self):
        mfa_url = _AUTH + "/mfa-challenge"
        self.deps = replace(self.deps, _follow=Mock(side_effect=[mfa_url, _FINAL]))
        _, methods = self.execute()
        self.assertEqual(methods, ["mfa"])
        self.session.observe_url.assert_called_once_with(mfa_url, source="mfa")
        self.deps._mfa_issue_challenge.assert_called_once_with(self.session, "factor")
