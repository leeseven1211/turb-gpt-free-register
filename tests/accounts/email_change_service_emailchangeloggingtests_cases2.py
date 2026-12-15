from __future__ import annotations
from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import Mock, patch
from core.accounts.email_change import execution, mailbox
from tests.accounts.email_change_samples import _Response




class EmailChangeLoggingTestsCases2:
    def test_verify_prepare_and_transport_failures_keep_accepted_mailbox(self):
        from core.accounts.email_change import service as email_change_service

        account = {
            "email": "old@example.test",
            "email_source": "outlook",
            "access_token": "old-at",
        }
        route = SimpleNamespace(proxy_url="", provider="synthetic", public_dict=lambda: {}, release=Mock())
        identity = SimpleNamespace(session_payload=lambda: {})
        for failure in ("prepare", "transport"):
            with self.subTest(failure=failure):
                context = Mock(
                    account_id=7,
                    run_id=31,
                    execution_fence={"run_id": 31, "execution_id": "fixture", "lease_token": "test"},
                    task_id=32,
                    email="old@example.test",
                    run={"data": {"email_source": "outlook", "remail_acquisition_id": "change:32"}, "trigger": "test"},
                    config_snapshot={"email_change_enabled": True},
                )
                context.lease.return_value = nullcontext()
                session = Mock()
                session.get_chatgpt_headers.return_value = {}
                session.device_id = "device-test"
                session.navigator_language.return_value = "en-US"
                order = []
                context.remote_request_started.side_effect = lambda *_args, **_kwargs: order.append("intent")
                if failure == "prepare":
                    session.get_chatgpt_headers.side_effect = RuntimeError("private-token")
                else:
                    def disconnect(*_args, **_kwargs):
                        order.append("post")
                        raise ConnectionError("TLS reset")

                    session.post.side_effect = disconnect
                begin = email_change_service.BeginChangeResult(
                    session=session,
                    access_token="fresh-at",
                    after_ts=123.0,
                )
                with (
                    patch.object(email_change_service.db, "get_account", return_value=account),
                    patch.object(email_change_service.db, "get_account_by_email", return_value=None),
                    patch.object(email_change_service.email_provider, "validate_email_source", return_value="outlook"),
                    patch("core.browser.traffic.record_unavailable"),
                    patch.object(email_change_service.db, "claim_account_email_change", return_value=True),
                    patch.object(email_change_service.email_provider, "acquire_email", return_value="new@example.test"),
                    patch.object(email_change_service.db, "mark_account_email_change_running", return_value=True),
                    patch.object(execution, "acquire_account_proxy", return_value=route),
                    patch.object(execution, "_account_stable_identity", return_value=identity),
                    patch("core.auth.protocol.session.BrowserSession", return_value=session),
                    patch.object(execution, "begin_change_with_optional_reauth", return_value=begin),
                    patch.object(email_change_service.email_provider, "wait_for_otp", return_value="123456"),
                    patch.object(email_change_service.db, "finish_account_email_change", return_value=True) as finish,
                    patch.object(mailbox, "_release_unconsumed") as release,
                ):
                    result = email_change_service._handle_email_change(context)

                self.assertEqual("request_unknown", result.status)
                self.assertEqual("request_unknown", finish.call_args.kwargs["outcome"])
                release.assert_not_called()
                if failure == "prepare":
                    self.assertEqual("email_change_verify_prepare_failed", result.summary["cause_code"])
                    self.assertEqual([], order)
                    session.post.assert_not_called()
                    self.assertNotIn("private-token", finish.call_args.kwargs["error"])
                    context.remote_request_receipt.assert_not_called()
                else:
                    self.assertEqual(["intent", "post"], order)
                    session.post.assert_called_once()
                    self.assertEqual("unknown", context.remote_request_receipt.call_args.kwargs["outcome"])

    def test_recent_login_unknown_landing_rejects_before_waiting_for_otp(self):
        from core.accounts.liveness.protocol import legacy as account_liveness

        session = Mock()
        with patch(
            "core.accounts.credentials.get_account_login_credentials",
            return_value=("", ""),
        ), patch(
            "core.accounts.liveness.protocol.legacy.wait_for_otp",
        ) as wait:
            with self.assertRaisesRegex(RuntimeError, "Recent Login 落点不受支持"):
                account_liveness._complete_recent_login_on_session(
                    session,
                    "old@example.test",
                    "https://auth.openai.com/error",
                    123.0,
                    email_source="outlook",
                )

        wait.assert_not_called()

    def test_remote_rejection_exposes_only_safe_status_and_error_code(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response(
            {
                "error": {
                    "code": "invalid_email",
                    "message": "new-user@example.test is not allowed",
                }
            },
            status_code=400,
        )

        with self.assertRaises(RemoteRequestRejected) as caught:
            EmailChangeProtocol().begin(session, "at-test", "new-user@example.test")

        self.assertEqual(400, caught.exception.http_status)
        self.assertEqual("invalid_email", caught.exception.remote_error_code)
        self.assertNotIn("new-user@example.test", str(caught.exception))

    def test_remote_rejection_reads_nested_detail_code(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response(
            {"detail": {"message": "Recent login required", "code": "reauth_required"}},
            status_code=401,
        )

        with self.assertRaises(RemoteRequestRejected) as caught:
            EmailChangeProtocol().begin(session, "at-test", "new-user@example.test")

        self.assertEqual(401, caught.exception.http_status)
        self.assertEqual("reauth_required", caught.exception.remote_error_code)

    def test_remote_rejection_reads_safe_scalar_detail_code(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response(
            {"detail": "email_domain_not_allowed"},
            status_code=422,
        )

        with self.assertRaises(RemoteRequestRejected) as caught:
            EmailChangeProtocol().begin(session, "at-test", "new-user@example.test")

        self.assertEqual(422, caught.exception.http_status)
        self.assertEqual("email_domain_not_allowed", caught.exception.remote_error_code)

    def test_remote_rejection_classifies_detail_message_without_address(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response(
            {
                "detail": {
                    "message": "Email alice@leeseven.com uses a domain that is not allowed",
                },
            },
            status_code=422,
        )

        with self.assertRaises(RemoteRequestRejected) as caught:
            EmailChangeProtocol().begin(session, "at-test", "new-user@example.test")

        self.assertEqual("email_domain_rejected", caught.exception.remote_error_code)
        self.assertNotIn("alice@leeseven.com", str(caught.exception))

    def test_remote_rejection_keeps_only_safe_json_shape(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response(
            {"errors": {"email": ["alice@leeseven.com is invalid"]}},
            status_code=422,
        )

        with self.assertRaises(RemoteRequestRejected) as caught:
            EmailChangeProtocol().begin(session, "at-test", "new-user@example.test")

        self.assertEqual("object.errors_object", caught.exception.response_error_shape)
        self.assertNotIn("alice@leeseven.com", caught.exception.response_error_shape)

    def test_remote_rejection_projects_fixed_hints_without_detail_text(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response(
            {"detail": "The email address cannot be used for this account."},
            status_code=422,
        )

        with self.assertRaises(RemoteRequestRejected) as caught:
            EmailChangeProtocol().begin(session, "at-test", "new-user@example.test")

        self.assertEqual("email_change_not_allowed", caught.exception.remote_error_code)
        self.assertEqual(
            ("account", "email", "not_allowed"),
            caught.exception.response_error_hints,
        )
        self.assertNotIn("cannot be used", " ".join(caught.exception.response_error_hints))
