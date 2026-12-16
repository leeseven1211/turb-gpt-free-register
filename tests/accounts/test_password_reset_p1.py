"""协议改密的恢复分支、发码时间和新会话交接。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.accounts.password_setup import reset
from core.codex.auth_page import AuthPageResponseHeadersError
from tests.accounts.test_password_reset_protocol import _ResetSession, _Response

from tests.accounts._password_reset_p1_support import PasswordResetP1Case


class PasswordResetP1Tests(PasswordResetP1Case):
    def test_unconfirmed_reset_landing_never_sends_or_waits_for_otp(self):
        for landing in (
            (503, "https://auth.openai.com/reset-password"),
            (200, None), (200, ""), (200, "/reset-password"),
            (200, "https://evil.example/reset-password"),
            (200, "http://auth.openai.com/reset-password"),
            (200, "https://auth.openai.com:444/reset-password"),
            (200, "https://user@auth.openai.com/reset-password"),
            (200, "https://[broken/reset-password"),
            (200, "https://auth.openai.com/email-verification"),
            (200, "https://auth.openai.com/reset-password/new-password"),
            (200, "https://auth.openai.com/reset-password/"),
        ):
            with self.subTest(landing=landing):
                result, recovery, send, verify, complete, _, waited = self._run_reset(reset_landing=landing)
                self.assertEqual("password_reset_page_unconfirmed", result.get("error"))
                self.assertFalse(result["mutation_submitted"])
                self.assertFalse(result["action_dispatched"])
                self.assertEqual("not_submitted", result["remote_receipt_state"])
                self.assertEqual([], waited)
                send.assert_not_called()
                recovery.prepare.assert_not_called()
                recovery.mark_started.assert_not_called()
                verify.assert_not_called()
                complete.assert_not_called()

    def test_trusted_reset_landing_keeps_normal_send_and_wait_flow(self):
        for url in (
            "https://auth.openai.com/reset-password",
            "https://auth.openai.com:443/reset-password?auth_page=private-page",
        ):
            with self.subTest(url=url):
                result, _, send, _, _, _, waited = self._run_reset(reset_landing=(200, url))
                self.assertTrue(result["ok"], result)
                send.assert_called_once()
                self.assertEqual(1, len(waited))

    def test_explicit_negative_send_response_stops_before_wait_or_password_dispatch(self):
        for payload in ({"error": {"code": "invalid_auth_step"}}, {"success": False}):
            with self.subTest(payload=payload):
                result, recovery, send, verify, complete, _, waited = self._run_reset(send_payload=payload)
                self.assertEqual("password_reset_rejected", result.get("error"))
                self.assertFalse(result["mutation_submitted"])
                self.assertFalse(result["action_dispatched"])
                self.assertEqual([], waited)
                send.assert_called_once()
                recovery.prepare.assert_not_called()
                recovery.mark_started.assert_not_called()
                verify.assert_not_called()
                complete.assert_not_called()

    def test_accepted_send_response_reports_facts_without_claiming_delivery(self):
        report = Mock()
        result, _, _, _, _, _, waited = self._run_reset(send_payload={}, report=report)
        self.assertTrue(result["ok"], result)
        self.assertEqual(1, len(waited))
        details = [call.kwargs.get("detail") or {} for call in report.call_args_list]
        self.assertTrue(any(detail.get("endpoint") == "password_reset_send_otp" for detail in details))
        self.assertNotIn("已发送重置验证码", repr(report.call_args_list))

    def test_final_negative_http_200_retains_same_candidate_as_unknown(self):
        for payload, code in (
            ({"error": {"code": "invalid_auth_step"}}, "password_reset_rejected"),
            ({"success": False}, "password_reset_rejected"),
            ({"error": {"code": "sensitive_action_cooldown"}}, "password_reset_cooldown"),
        ):
            with self.subTest(payload=payload):
                result, recovery, _, verify, complete, _, _ = self._run_reset(final_payload=payload)
                self.assertEqual(code, result.get("error"))
                self.assertTrue(result.get("request_unknown"))
                self.assertTrue(result["mutation_submitted"])
                self.assertEqual("unknown", result["remote_receipt_state"])
                self.assertEqual("unknown", recovery.checkpoint.state)
                self.assertEqual("Candidate-password-42", recovery.checkpoint.password)
                recovery.confirm.assert_not_called()
                verify.assert_not_called()
                complete.assert_not_called()

    def test_send_otp_request_error_has_fixed_cause_and_unsubmitted_receipt(self):
        result, recovery, send, verify, complete, _, _ = self._run_reset(
            send_error=RuntimeError("native request failure"),
        )

        self.assertFalse(result["ok"])
        self.assertEqual("password_reset_request_failed", result["cause_code"])
        self.assertEqual("email_otp", result["stage"])
        self.assertTrue(result["retryable"])
        self.assertFalse(result["mutation_submitted"])
        self.assertFalse(result["action_dispatched"])
        self.assertEqual("not_submitted", result["remote_receipt_state"])
        self.assertEqual("email_otp_send", result["cause_diagnostics"]["operation"])
        self.assertFalse(result["cause_diagnostics"]["response_observed"])
        send.assert_called_once()
        recovery.mark_started.assert_not_called()
        verify.assert_not_called()
        complete.assert_not_called()

    def test_invalid_response_headers_before_dispatch_are_terminal_and_unsubmitted(self):
        # 在最终改密请求派发前模拟真实畸形 redirect headers，验证不会生成未知回执。
        preflight = _ResetSession([])
        preflight.get = Mock(return_value=SimpleNamespace(
            url="https://auth.openai.com/authorize",
            history=[SimpleNamespace(
                url="https://auth.openai.com/authorize",
                headers=object(),
            )],
        ))

        result, recovery, send, verify, complete, _, _ = self._run_reset(
            preflight_session=preflight,
        )

        self.assertFalse(result["ok"])
        self.assertEqual("auth_page_response_headers_invalid", result["cause_code"])
        self.assertFalse(result["retryable"])
        self.assertFalse(result["mutation_submitted"])
        self.assertFalse(result["action_dispatched"])
        self.assertEqual("not_submitted", result["remote_receipt_state"])
        self.assertEqual("prepared", recovery.checkpoint.state)
        send.assert_not_called()
        verify.assert_not_called()
        complete.assert_not_called()
        self.assertTrue(issubclass(AuthPageResponseHeadersError, RuntimeError))

    def test_confirmed_completion_does_not_reset_password_again(self):
        result, recovery, send, verify, complete, _, _ = self._run_reset(state="confirmed")
        self.assertTrue(result["ok"])
        send.assert_not_called()
        recovery.prepare.assert_not_called()
        recovery.confirm.assert_not_called()
        self.assertEqual("Candidate-password-42", verify.call_args.args[1])
        self.assertTrue(complete.called)

    def test_confirmed_reset_exposes_credential_writeback_failure(self):
        result, recovery, send, verify, complete, _, _ = self._run_reset(
            completion_result={
                "ok": False, "status": "failed", "error": "password_reset_completion_failed",
                "cause_code": "credential_writeback_failed", "stage": "credential_writeback",
                "password_reset": "confirmed", "password_confirmed": True, "completion_pending": True,
            },
        )
        self.assertEqual("failed", result["status"])
        self.assertEqual("confirmed", result["password_reset"])
        recovery.mark_started.assert_called_once()
        recovery.confirm.assert_called_once_with("password_change_response", completion_pending=True)
        send.assert_called_once()
        verify.assert_called_once()
        complete.assert_called_once()
        diagnostic = result["diagnostic"]
        self.assertEqual("credential_writeback_failed", diagnostic["primary"]["reason_code"])
        self.assertEqual("local_writeback", diagnostic["primary"]["location"]["operation"])
        self.assertEqual("confirmed_success", diagnostic["actions"][0]["business_result"])
        self.assertEqual("save_failed", diagnostic["actions"][0]["local_result"])

    def test_same_task_already_completed_only_checks_saved_credentials(self):
        result, recovery, send, verify, complete, _, _ = self._run_reset(
            state="confirmed", completion_pending=False,
        )
        self.assertTrue(result["ok"])
        send.assert_not_called()
        verify.assert_not_called()
        recovery.prepare.assert_not_called()
        self.assertTrue(complete.called)
        self.assertIsNone(complete.call_args.kwargs["auth"])

    def test_current_task_completion_is_resolved_before_unrelated_pending_candidate(self):
        result, recovery, send, verify, _, _, _ = self._run_reset(
            state="confirmed", completion_pending=False,
        )
        self.assertTrue(result["ok"])
        recovery.resume_manual_password_change.assert_called_once_with()
        recovery.resume.assert_not_called()
        send.assert_not_called()
        verify.assert_not_called()

    def test_reset_accepted_then_identity_failure_retains_unknown_receipt(self):
        result, recovery, _, _, complete, _, _ = self._run_reset(
            validation_error=reset.ProtocolPasswordResetError(
                "session_identity_invalid", "认证身份不匹配",
                stage="password_authentication", category="auth", cause_code="identity_mismatch",
            ),
        )
        self.assertFalse(result["ok"])
        self.assertEqual("unknown", recovery.checkpoint.state)
        self.assertTrue(result["request_unknown"])
        self.assertEqual("unknown", result["remote_receipt_state"])
        self.assertEqual("identity_mismatch", result["cause_code"])
        complete.assert_not_called()

    def test_unknown_candidate_is_authenticated_before_another_reset(self):
        result, recovery, send, verify, complete, _, _ = self._run_reset(state="unknown")
        self.assertTrue(result["ok"])
        send.assert_not_called()
        recovery.prepare.assert_not_called()
        self.assertEqual("Candidate-password-42", verify.call_args.args[1])
        self.assertEqual("confirmed", recovery.checkpoint.state)
        self.assertTrue(complete.called)

    def test_otp_time_anchor_precedes_send(self):
        result, _, _, _, _, sent_at, waited_after = self._run_reset(clock=[100])
        self.assertTrue(result["ok"])
        self.assertEqual(1, len(sent_at))
        self.assertLessEqual(waited_after[0], sent_at[0])

    def test_valid_at_without_private_login_cookies_still_builds_reset_auth_context(self):
        result, recovery, _, _, _, _, _ = self._run_reset(refresh_before_reset=True)
        self.assertTrue(result["ok"])
        recovery.refresh_before_reset.assert_called_once()

    def test_email_verification_landing_opens_existing_password_route_before_reset(self):
        with patch(
            "core.auth.protocol.auth_steps._open_offered_password_login",
            return_value="https://auth.openai.com/log-in/password",
        ) as open_password:
            result, _, _, _, _, _, _ = self._run_reset(
                authorize_landing="https://auth.openai.com/email-verification",
            )
        self.assertTrue(result["ok"])
        open_password.assert_called_once()
        self.assertEqual(
            "https://auth.openai.com/email-verification", open_password.call_args.args[1],
        )
