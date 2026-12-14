from __future__ import annotations
from contextlib import contextmanager
from types import SimpleNamespace
from unittest.mock import Mock, patch
from tests.accounts.email_change_samples import _Response




class EmailChangeProtocolContractTestsCases1:
    def test_recent_login_rebuilds_a_fresh_protocol_session(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        old_session = Mock()
        old_session.proxy = "socks5://proxy.example:1080"
        old_session.device_id = "stable-device"
        old_session.protocol_identity_id = "identity-1"
        old_session.protocol_profile_ref = "profile-1"
        old_session.protocol_profile_version = 3
        old_session.browser_profile = {
            "screen_width": 1920,
            "screen_height": 1080,
            "device_pixel_ratio": 1,
            "hardware_concurrency": 8,
            "device_memory": 8,
            "js_heap_size_limit": 4294705152,
        }
        fresh_session = Mock()
        with patch.object(
            account_liveness,
            "_network_preflight_with_retry",
            return_value=(fresh_session, "https://auth.openai.com/authorize"),
        ) as preflight, patch.object(
            account_liveness,
            "follow_authorize",
            return_value="https://auth.openai.com/log-in/password",
        ), patch.object(
            account_liveness,
            "_complete_recent_login_on_session",
            return_value=({"accessToken": "fresh-at"}, "password_mfa_totp"),
            create=True,
        ) as complete, patch.object(
            account_liveness,
            "_warm_authenticated_session",
        ) as warm:
            result = account_liveness.perform_recent_login(
                old_session,
                "old@example.test",
                email_source="email_butler",
                access_token="old-at",
            )

        self.assertIs(fresh_session, result["protocol_session"])
        self.assertEqual("fresh-at", result["access_token"])
        self.assertEqual("password_mfa_totp", result["auth_method"])
        self.assertEqual(old_session.proxy, preflight.call_args.args[1])
        identity = preflight.call_args.kwargs["identity"]
        self.assertEqual("stable-device", identity["device_id"])
        self.assertEqual("identity-1", identity["identity_id"])
        complete.assert_called_once()
        warm.assert_called_once_with(fresh_session, "fresh-at")

    def test_recent_login_does_not_fallback_to_direct_after_proxy_403(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        old_session = Mock()
        old_session.proxy = "socks5://proxy.example:1080"
        old_session.device_id = "stable-device"
        old_session.protocol_identity_id = "identity-1"
        old_session.protocol_profile_ref = "profile-1"
        old_session.protocol_profile_version = 3
        old_session.browser_profile = {"screen_width": 1920}
        failed_session = Mock()
        fresh_session = Mock()
        with patch.object(
            account_liveness,
            "_network_preflight_with_retry",
            side_effect=RuntimeError("HTTP 403 from auth.openai.com"),
        ) as preflight, patch.object(
            account_liveness,
            "follow_authorize",
            return_value="https://auth.openai.com/log-in/password",
        ), patch.object(
            account_liveness,
            "_complete_recent_login_on_session",
            return_value=({"accessToken": "fresh-at"}, "password_mfa_totp"),
        ), patch.object(account_liveness, "_warm_authenticated_session"):
            with self.assertRaisesRegex(RuntimeError, "HTTP 403"):
                account_liveness.perform_recent_login(
                    old_session,
                    "old@example.test",
                    email_source="email_butler",
                    access_token="old-at",
                )

        preflight.assert_called_once()
        self.assertEqual(old_session.proxy, preflight.call_args.args[1])
        self.assertEqual("stable-device", preflight.call_args.kwargs["identity"]["device_id"])

    def test_follow_reauth_rejects_failed_navigation_response(self):
        from core.accounts.export import _follow_reauth

        session = Mock()
        session.get_auth_navigate_headers.return_value = {}
        session.get.return_value = _Response({}, status_code=403)

        with self.assertRaises(RuntimeError):
            _follow_reauth(session, "https://auth.example/reauth")

        session.get.assert_called_once()

    def test_live_child_uses_its_durable_resource_family_for_the_lease(self):
        from core.accounts.liveness import service as live_check_service

        acquired_families = []

        @contextmanager
        def lease(*, resource_family, scope_kind="step"):
            self.assertEqual("final", scope_kind)
            acquired_families.append(resource_family)
            yield Mock()

        context = SimpleNamespace(
            account_id=790,
            task_id=97991,
            email="new@example.test",
            resource_family="email_change_live_check",
            run={"data": {"force_refresh": True}, "trigger": "email_change_auto"},
            config_snapshot=None,
            lease=lease,
        )
        with patch.object(
            live_check_service.db,
            "get_account",
            return_value={"email": "new@example.test"},
        ), patch.object(live_check_service, "_run_live_check") as run:
            self.assertIsNone(live_check_service._handle_live_operation(context))

        self.assertEqual(["email_change_live_check"], acquired_families)
        self.assertTrue(run.call_args.kwargs["force_refresh"])

    def test_follow_reauth_retries_transient_failure_on_same_session(self):
        from core.accounts import export as account_export

        session = Mock()
        transient = RuntimeError("upstream unavailable")
        transient.response = Mock(status_code=503)
        with patch.object(account_export, "_warm_auth_document_for_reauth"), patch.object(
            account_export, "_follow_reauth", side_effect=[transient, "https://auth.example/email-verification"]
        ) as follow, patch.object(account_export.time, "sleep") as sleep:
            result = account_export._follow_reauth_with_retry(
                session, "https://auth.example/reauth"
            )

        self.assertEqual("https://auth.example/email-verification", result)
        self.assertEqual(2, follow.call_count)
        sleep.assert_called_once()

    def test_recent_login_email_landing_uses_selected_mailbox_source(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        session = Mock()
        with patch(
            "core.accounts.credentials.get_account_login_credentials",
            return_value=("", ""),
        ), patch.object(
            account_liveness,
            "_validate_with_retry",
            return_value={"continue_url": "https://auth.example/callback"},
        ) as validate, patch(
            "core.accounts.liveness.protocol.v2._follow_and_fetch",
            return_value={"accessToken": "fresh-at"},
        ) as exchange:
            session_info, auth_method = account_liveness._complete_recent_login_on_session(
                session,
                "old@example.test",
                "https://auth.openai.com/email-verification",
                123.0,
                email_source="outlook",
            )

        self.assertEqual("fresh-at", session_info["accessToken"])
        self.assertEqual("email_otp", auth_method)
        validate.assert_called_once_with(
            session,
            "old@example.test",
            123.0,
            email_source="outlook",
        )
        exchange.assert_called_once()

    def test_recent_login_password_landing_uses_saved_password_and_totp(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        session = Mock()
        password_result = {
            "continue_url": "https://auth.openai.com/mfa-challenge/factor-1"
        }
        with patch(
            "core.accounts.credentials.get_account_login_credentials",
            return_value=("saved-password", "saved-totp"),
        ), patch(
            "core.accounts.liveness.protocol.v2._password_verify",
            return_value=password_result,
        ) as verify_password, patch(
            "core.accounts.liveness.protocol.v2._complete_mfa",
            return_value=({"accessToken": "fresh-at"}, "password_mfa_totp"),
        ) as complete_mfa, patch(
            "core.accounts.liveness.protocol.legacy.wait_for_otp",
        ) as wait:
            session_info, auth_method = account_liveness._complete_recent_login_on_session(
                session,
                "old@example.test",
                "https://auth.openai.com/log-in/password",
                123.0,
                email_source="icloud_hide",
            )

        self.assertEqual("fresh-at", session_info["accessToken"])
        self.assertEqual("password_mfa_totp", auth_method)
        verify_password.assert_called_once_with(session, "saved-password")
        complete_mfa.assert_called_once_with(
            session,
            password_result,
            "https://auth.openai.com/mfa-challenge/factor-1",
            "saved-totp",
        )
        wait.assert_not_called()

    def test_authenticated_warmup_clears_optional_bootstrap_circuit(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        class Session:
            blocked_until = 123.0
            blocked_reason = "HTTP 403 from optional bootstrap"

        session = Session()
        with patch(
            "core.auth.protocol.chatgpt_bootstrap.authenticated_bootstrap",
            side_effect=RuntimeError("optional bootstrap failed"),
        ):
            account_liveness._warm_authenticated_session(session, "access-token")

        self.assertEqual(0.0, session.blocked_until)
        self.assertEqual("", session.blocked_reason)
