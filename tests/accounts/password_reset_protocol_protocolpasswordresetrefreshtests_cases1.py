import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.accounts.liveness import service as live_service
from core.accounts import credentials
from core.accounts.password_setup import reset
from core.storage.accounts import password_recovery as recovery_store
from tests.accounts.password_reset_samples import _Response, _ResetSession

"""协议改密沿用已配置的刷新驱动，不因局部变量缺失而失败。"""




class ProtocolPasswordResetRefreshTestsCases1:
    def test_checkpoint_resume_failure_is_not_submitted_before_authentication(self):
        account = {"id": 42, "email": "password-reset@example.test"}
        for boundary in ("resume_manual_password_change", "resume_password_recovery"):
            with (
                self.subTest(boundary=boundary),
                patch("core.db.get_account_by_email", return_value=account),
                patch.object(recovery_store, "resume_manual_password_change", return_value=None) as manual_resume,
                patch.object(recovery_store, "resume_password_recovery", return_value=None) as resume,
                patch.object(reset, "_refresh_before_reset") as refresh,
                patch.object(reset, "_network_preflight_with_retry") as preflight,
            ):
                failed_resume = manual_resume if boundary == "resume_manual_password_change" else resume
                failed_resume.side_effect = recovery_store.PasswordRecoveryError("recovery_intent_conflict")
                result = reset.run_protocol_password_reset(
                    account["email"],
                    execution_fence={"run_id": 7, "execution_id": "worker", "lease_token": "lease"},
                )

            self.assertIs(result.get("mutation_submitted"), False)
            self.assertIs(result.get("action_dispatched"), False)
            self.assertEqual("not_submitted", result.get("remote_receipt_state"))
            self.assertEqual("password_checkpoint", result.get("stage"))
            self.assertEqual("password_checkpoint", result.get("failure_stage"))
            self.assertEqual("recovery_intent_conflict", result.get("cause_code"))
            self.assertIn("另一种密码操作", result["message"])
            self.assertFalse(result.get("request_unknown"))
            refresh.assert_not_called()
            preflight.assert_not_called()

    def test_candidate_credentials_are_context_local_and_restore_after_exception(self):
        account = {
            "email": "password-reset@example.test",
            "extra_json": json.dumps({"account_password": "stored-password"}),
            "totp_secret": "stored-totp",
        }
        with patch("core.db.get_account_by_email", return_value=account):
            self.assertEqual(("stored-password", "stored-totp"),
                             credentials.get_account_login_credentials(account["email"]))
            with self.assertRaisesRegex(RuntimeError, "stop"):
                with credentials.override_account_login_credentials(
                    account["email"], "candidate-password", "candidate-totp",
                ):
                    self.assertEqual(
                        ("candidate-password", "candidate-totp"),
                        credentials.get_account_login_credentials(account["email"]),
                    )
                    self.assertEqual(
                        ("stored-password", "stored-totp"),
                        credentials.get_account_login_credentials("other@example.test"),
                    )
                    with ThreadPoolExecutor(max_workers=1) as executor:
                        self.assertEqual(
                            ("stored-password", "stored-totp"),
                            executor.submit(credentials.get_account_login_credentials, account["email"]).result(),
                        )
                    raise RuntimeError("stop")
            self.assertEqual(("stored-password", "stored-totp"),
                             credentials.get_account_login_credentials(account["email"]))

    def test_expired_session_refresh_uses_configured_driver(self):
        runner = Mock(return_value={"ok": True})
        with (
            patch.object(live_service, "_resolve_refresh_driver", return_value="protocol_v3"),
            patch.object(live_service, "_refresh_execution_runner", return_value=runner),
        ):
            result = reset._refresh_before_reset(
                "password-reset@example.test", proxy=None, proxy_supplier=None,
            )
        self.assertIsNone(result)

    def test_required_password_reset_is_not_blocked_by_pre_login(self):
        runner = Mock(return_value={
            "ok": False, "error": "password_change_required", "error_category": "auth",
        })
        with (
            patch.object(live_service, "_resolve_refresh_driver", return_value="rust"),
            patch.object(live_service, "_refresh_execution_runner", return_value=runner),
        ):
            result = reset._refresh_before_reset(
                "password-reset@example.test", proxy=None, proxy_supplier=None,
            )
        self.assertIsNone(result)

    def test_pre_login_failure_does_not_claim_password_reset_was_submitted(self):
        runner = Mock(return_value={"ok": False, "error": "password_rejected", "error_category": "auth"})
        with patch.object(live_service, "_refresh_execution_runner", return_value=runner):
            result = reset._refresh_before_reset(
                "password-reset@example.test", proxy=None, proxy_supplier=None, refresh_driver="rust",
            )
        self.assertFalse(result["mutation_submitted"])
        self.assertEqual("not_submitted", result["remote_receipt_state"])
        self.assertEqual("pre_login", result["stage"])

    def test_pending_candidate_is_used_by_pre_reset_refresh_and_restored_afterward(self):
        observed = []

        def refresh_runner(email, **_kwargs):
            observed.append(credentials.get_account_login_credentials(email))
            return {"ok": True}

        account = {"totp_secret": "candidate-totp"}
        with (
            patch.object(live_service, "_resolve_refresh_driver", return_value="protocol_v3"),
            patch.object(live_service, "_refresh_execution_runner", return_value=refresh_runner),
            patch("core.db.get_account_by_email", return_value={
                "email": "password-reset@example.test",
                "extra_json": json.dumps({"account_password": "stored-password"}),
                "totp_secret": "stored-totp",
            }),
        ):
            result = reset._refresh_before_reset(
                "password-reset@example.test",
                proxy=None,
                proxy_supplier=None,
                account=account,
                password_override="candidate-password",
            )
            self.assertIsNone(result)
            self.assertEqual([("candidate-password", "candidate-totp")], observed)
            self.assertEqual(
                ("stored-password", "stored-totp"),
                credentials.get_account_login_credentials("password-reset@example.test"),
            )

    def test_password_verification_rejects_cookie_reuse_or_missing_password_evidence(self):
        self.assertFalse(reset._password_verification_accepted({
            "ok": True,
            "password_auth_status": "skipped",
            "auth_method": "session_cookie",
        }))
        self.assertFalse(reset._password_verification_accepted({
            "ok": True,
            "password_auth_status": "verified",
            "auth_method": "session_cookie",
            "session_reused": True,
        }))
        self.assertTrue(reset._password_verification_accepted({
            "ok": True,
            "password_auth_status": "verified",
            "auth_method": "password_mfa",
        }))

    def test_unknown_remote_response_marks_private_checkpoint_unknown(self):
        recovery = Mock()
        recovery.checkpoint = SimpleNamespace(state="prepared")
        recovery.prepare.return_value = "Candidate-pass-42"
        recovery.mark_started.side_effect = lambda: setattr(recovery.checkpoint, "state", "started")
        recovery.mark_unknown.side_effect = lambda: setattr(recovery.checkpoint, "state", "unknown")
        session = _ResetSession(
            post_responses=[
                _Response(200, {"page": {"type": "new_password"}}),
                _Response(502),
            ],
        )
        account = {"id": 42, "email": "password-reset@example.test", "access_token": "fixture-access"}
        with (
            patch("core.db.get_account_by_email", return_value=account),
            patch.object(reset, "_session_stale", return_value=False),
            patch.object(reset, "_send_reset_otp"),
            patch.object(reset, "_wait_reset_otp", return_value="123456"),
            patch.object(reset, "_check_reset_mailbox"),
            patch.object(reset, "request_sentinel_token", return_value="sentinel"),
            patch.object(reset, "build_sentinel_header", return_value=("sentinel", "")),
            patch.object(reset, "_network_preflight_with_retry", return_value=(session, "https://auth.example.test/authorize")),
            patch("core.auth.browser.password_recovery.PasswordRecoverySession", return_value=recovery),
            patch("core.storage.accounts.protocol_sessions.load_session", return_value={}),
            patch("core.storage.accounts.protocol_sessions.save_session"),
            patch("core.storage.accounts.protocol_sessions.invalidate_session"),
            patch("core.storage.accounts.device_profiles.load_profile", return_value={}),
            patch("core.storage.accounts.device_profiles.remember_session"),
        ):
            result = reset.run_protocol_password_reset(
                account["email"],
                execution_fence={"run_id": 7, "execution_id": "worker", "lease_token": "lease"},
                refresh_before_reset=False,
            )

        self.assertEqual("password_reset_request_unknown", result["error"])
        self.assertTrue(result["request_unknown"])
        self.assertEqual("unknown", recovery.checkpoint.state)
        recovery.mark_unknown.assert_called_once()
