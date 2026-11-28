"""协议改密的恢复分支、发码时间和新会话交接。"""
from contextlib import ExitStack
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

from core.accounts.password_setup import reset
from core.codex.auth_page import AuthPageResponseHeadersError
from tests.accounts.test_password_reset_protocol import _ResetSession, _Response


class PasswordResetP1Tests(TestCase):
    email = "password-reset@example.test"
    account = {"id": 42, "email": email, "access_token": "old-token",
               "extra_json": {"account_password": "Old-password-42"}}

    def test_rust_http_rejection_does_not_prove_candidate_password_is_wrong(self):
        self.assertFalse(reset._candidate_explicitly_rejected({
            "error": "password_rejected", "live_check_driver": "rust",
            "auth_diagnostics": {"detail": '{"error":{"code":"invalid_auth_step"}}'},
        }))
        self.assertTrue(reset._candidate_explicitly_rejected({
            "error": "password_rejected", "live_check_driver": "rust",
            "auth_diagnostics": {"detail": '{"error":{"code":"incorrect_password"}}'},
        }))

    def test_legacy_refresh_choice_uses_existing_password_capable_adapter(self):
        chosen = []

        def choose(driver):
            chosen.append(driver)
            return lambda *_args, **_kwargs: {
                "ok": True, "password_auth_status": "verified", "auth_method": "password",
            }

        with patch("core.accounts.liveness.service._refresh_execution_runner", side_effect=choose):
            result = reset._run_password_verification(
                self.email, "Candidate-password-42", account=self.account, proxy=None,
                proxy_supplier=None, refresh_driver="legacy",
            )
        self.assertEqual(["protocol_v2"], chosen)
        self.assertTrue(result["ok"])

    def test_roxy_verification_accepts_only_supported_runner_arguments(self):
        def browser_runner(email, *, proxy=None, on_authenticated=None):
            return {"ok": True, "password_auth_status": "verified", "auth_method": "roxy_browser"}

        with patch("core.accounts.liveness.service._refresh_execution_runner", return_value=browser_runner):
            result = reset._run_password_verification(
                self.email, "Candidate-password-42", account=self.account,
                proxy="http://fixture.proxy:8080", proxy_supplier=None, refresh_driver="browser_roxy",
            )
        self.assertTrue(result["ok"])

    def test_password_login_captures_private_cookies_and_keeps_selected_device(self):
        identity = {"device_id": "retained-device", "browser_profile": {"impersonate": "chrome149"}}
        cache = {"device_id": "retained-device", "cookies": [{"name": "session", "value": "new"}]}
        auth = {"ok": True, "password_auth_status": "verified", "auth_method": "password",
                "session": {"accessToken": "new-token"}, "access_token": "new-token"}
        seen = {}
        active_session = SimpleNamespace(device_id="retained-device")

        def runner(email, **kwargs):
            seen.update(kwargs)
            callback = kwargs.get("on_authenticated")
            return callback(auth, active_session) if callback else auth

        with (
            patch("core.accounts.liveness.service._resolve_refresh_driver", return_value="protocol_v2"),
            patch("core.accounts.liveness.service._refresh_execution_runner", return_value=runner),
            patch("core.accounts.liveness.protocol.v3._cookie_payload", return_value=cache),
        ):
            result = reset._run_password_verification(
                self.email, "Candidate-password-42", account=self.account,
                proxy="http://fixture.proxy:8080", proxy_supplier=None, identity=identity,
                refresh_driver="protocol_v2",
            )
        self.assertEqual(identity, seen["identity"])
        self.assertEqual(cache, result["_protocol_session"])
        self.assertEqual("new-token", result["access_token"])

    def _run_reset(self, *, state="prepared", verification=None, clock=None, completion_pending=None,
                   validation_error=None, refresh_before_reset=False, authorize_landing=None,
                   preflight_session=None, send_error=None):
        recovery = Mock()
        recovery.checkpoint = SimpleNamespace(
            state=state, password="Candidate-password-42",
            completion_pending=(state == "confirmed") if completion_pending is None else completion_pending,
            recovery_id=8, version=2,
        )
        recovery.prepare.return_value = "Candidate-password-42"
        recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")
        recovery.mark_unknown.side_effect = lambda: setattr(recovery.checkpoint, "state", "unknown")

        def confirm(*_args, **_kwargs):
            recovery.checkpoint.state = "confirmed"
            return "Candidate-password-42"

        recovery.confirm.side_effect = confirm
        session = _ResetSession([_Response(200, {"page": {"type": "new_password"}}), _Response(200)])
        if authorize_landing:
            def navigate(url, **_kwargs):
                response = _Response(200)
                response.url = authorize_landing if url.endswith("/authorize") else url
                return response
            session.get = navigate
        sent_at = []
        waited_after = []
        fixture_auth = {"ok": True, "password_auth_status": "verified", "auth_method": "password",
                        "access_token": "new-token", "session": {"accessToken": "new-token",
                        "user": {"email": self.email, "id": "u1"}, "account": {"id": "a1"}}}
        with ExitStack() as stack:
            for name, value in (
                ("core.db.get_account_by_email", self.account),
                ("core.storage.accounts.protocol_sessions.load_session", {}),
                ("core.storage.accounts.device_profiles.load_profile", {}),
            ):
                stack.enter_context(patch(name, return_value=value))
            for name in (
                "core.storage.accounts.protocol_sessions.save_session",
                "core.storage.accounts.device_profiles.remember_session",
            ):
                stack.enter_context(patch(name))
            stack.enter_context(patch("core.auth.browser.password_recovery.PasswordRecoverySession", return_value=recovery))
            stack.enter_context(patch("core.db.get_account_chatgpt_session", return_value={
                **fixture_auth["session"], "accessToken": self.account["access_token"],
            }))
            stack.enter_context(patch.object(reset, "_session_stale", return_value=False))
            stack.enter_context(patch.object(
                reset, "_network_preflight_with_retry",
                return_value=(preflight_session or session, "https://auth.openai.com/authorize"),
            ))
            send = stack.enter_context(patch.object(
                reset, "_send_reset_otp",
                side_effect=send_error or (lambda *_a, **_k: sent_at.append(clock[0] if clock else 0)),
            ))
            diagnostics = stack.enter_context(patch.object(
                reset, "_capture_reset_request_error", create=True,
                return_value={
                    "method": "POST",
                    "endpoint": "password_reset_send_otp",
                    "exception_type": "RequestError",
                    "exception_module": "exceptions",
                    "native_wreq_error": True,
                    "native_category": "request",
                    "native_source": "incomplete_message",
                    "causes": [],
                    "cause_chain_truncated": False,
                    "private_artifact_written": True,
                },
            ))

            def wait(_email, after_ts, **_kwargs):
                waited_after.append(after_ts)
                return "123456"

            stack.enter_context(patch.object(reset, "_wait_reset_otp", side_effect=wait))
            stack.enter_context(patch.object(reset, "request_sentinel_token", return_value="sentinel"))
            stack.enter_context(patch.object(reset, "build_sentinel_header", return_value=("sentinel", "")))
            verify = stack.enter_context(patch.object(reset, "_run_password_verification", return_value=verification or fixture_auth))
            if clock is not None:
                def tick():
                    clock[0] += 1
                    return clock[0]
                stack.enter_context(patch.object(reset.time, "time", side_effect=tick))
            # 只替代外部收尾边界；收尾模块另有真实 PostgreSQL 与 HTTP 契约测试。
            complete = stack.enter_context(patch.object(reset, "_complete_reset", create=True, return_value={
                "ok": True, "status": "success", "password_reset": "confirmed",
                "password_confirmed": True, "credentials_saved": True, "business_verified": True,
            }))
            stack.enter_context(patch.object(
                reset, "_validate_reset_auth", create=True,
                return_value=fixture_auth["session"], side_effect=validation_error,
            ))
            stack.enter_context(patch.object(reset, "_check_reset_mailbox", create=True))
            refreshed = stack.enter_context(patch.object(reset, "_refresh_before_reset", return_value=None))
            result = reset.run_protocol_password_reset(
                self.email, execution_fence={"run_id": 7, "execution_id": "worker", "lease_token": "lease"},
                refresh_before_reset=refresh_before_reset,
            )
            recovery.refresh_before_reset = refreshed
        return result, recovery, send, verify, complete, sent_at, waited_after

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
            "core.accounts.liveness.protocol.v2._open_offered_password_login",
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
