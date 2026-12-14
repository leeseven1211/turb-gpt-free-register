from __future__ import annotations
from unittest.mock import Mock, patch
from core.operations import task_gateway
from tests.accounts.email_change_samples import _Response




class EmailChangeEligibilityTestsCases2:
    def test_close_protocol_session_closes_the_owned_transport(self):
        from core.accounts.email_change.service import _close_protocol_session

        session = Mock()
        _close_protocol_session(session)

        session.session.close.assert_called_once_with()

    def test_context_transport_failure_becomes_request_unknown_without_retry(self):
        from core.accounts.email_change.service import RemoteRequestUnknown, begin_change_with_optional_reauth

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        context = Mock(run_id=19)
        order = []
        context.remote_request_started.side_effect = lambda *_args, **_kwargs: order.append("intent")

        def disconnect(*_args, **_kwargs):
            order.append("post")
            raise ConnectionError("TLS reset")

        session.post.side_effect = disconnect
        with self.assertRaises(RemoteRequestUnknown):
            begin_change_with_optional_reauth(
                session,
                account_id=7,
                current_email="old@example.test",
                current_source="outlook",
                new_email="new@example.test",
                access_token="old-at",
                context=context,
            )

        self.assertEqual(["intent", "post"], order)
        session.post.assert_called_once()
        context.remote_request_started.assert_called_once()
        self.assertEqual(
            "unknown",
            context.remote_request_receipt.call_args.kwargs["outcome"],
        )

    def test_initial_begin_prepare_failure_is_local_without_remote_intent(self):
        from core.accounts.email_change.service import LocalRequestPrepareError, begin_change_with_optional_reauth

        session = Mock()
        session.get_chatgpt_headers.side_effect = RuntimeError("private-token")
        context = Mock(run_id=20)
        with self.assertRaises(LocalRequestPrepareError) as caught:
            begin_change_with_optional_reauth(
                session,
                account_id=7,
                current_email="old@example.test",
                current_source="outlook",
                new_email="new@example.test",
                access_token="old-at",
                context=context,
            )

        session.post.assert_not_called()
        context.remote_request_started.assert_not_called()
        context.remote_request_receipt.assert_not_called()
        self.assertNotIn("private-token", str(caught.exception))

    def test_reauth_begin_prepare_failure_stops_before_second_intent(self):
        from core.accounts.email_change.service import LocalRequestPrepareError, begin_change_with_optional_reauth

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response({"error": "recent login required"}, status_code=401)
        fresh_session = Mock()
        fresh_session.get_chatgpt_headers.side_effect = RuntimeError("private-token")
        context = Mock(run_id=21)
        with patch(
            "core.accounts.email_change.reauth.perform_recent_login",
            return_value={"access_token": "fresh-at", "protocol_session": fresh_session},
        ):
            with self.assertRaises(LocalRequestPrepareError):
                begin_change_with_optional_reauth(
                    session,
                    account_id=7,
                    current_email="old@example.test",
                    current_source="outlook",
                    new_email="new@example.test",
                    access_token="old-at",
                    context=context,
                )

        session.post.assert_called_once()
        fresh_session.post.assert_not_called()
        context.remote_request_started.assert_called_once()
        context.remote_request_receipt.assert_called_once()
        self.assertEqual("rejected", context.remote_request_receipt.call_args.kwargs["outcome"])

    def test_reauth_begin_transport_failure_keeps_second_request_unknown(self):
        from core.accounts.email_change.service import RemoteRequestUnknown, begin_change_with_optional_reauth

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response({"error": "recent login required"}, status_code=401)
        fresh_session = Mock()
        fresh_session.get_chatgpt_headers.return_value = {}
        fresh_session.device_id = "device-test"
        fresh_session.navigator_language.return_value = "en-US"
        fresh_session.post.side_effect = ConnectionError("TLS reset")
        context = Mock(run_id=22)
        with patch(
            "core.accounts.email_change.reauth.perform_recent_login",
            return_value={"access_token": "fresh-at", "protocol_session": fresh_session},
        ):
            with self.assertRaises(RemoteRequestUnknown):
                begin_change_with_optional_reauth(
                    session,
                    account_id=7,
                    current_email="old@example.test",
                    current_source="outlook",
                    new_email="new@example.test",
                    access_token="old-at",
                    context=context,
                )

        session.post.assert_called_once()
        fresh_session.post.assert_called_once()
        self.assertEqual(2, context.remote_request_started.call_count)
        self.assertEqual(
            ["rejected", "unknown"],
            [call.kwargs["outcome"] for call in context.remote_request_receipt.call_args_list],
        )

    def test_successful_begin_with_lost_receipt_is_request_unknown(self):
        from core.accounts.email_change.service import RemoteRequestUnknown, begin_change_with_optional_reauth

        session = Mock()
        context = Mock(run_id=23)
        context.remote_request_receipt.side_effect = task_gateway.OperationLeaseLost(
            "lease lost while persisting receipt"
        )
        with patch(
            "core.accounts.email_change.service.EmailChangeProtocol.prepare_begin",
            return_value=Mock(),
        ), patch(
            "core.accounts.email_change.service.EmailChangeProtocol.begin",
            return_value={"success": True},
        ) as begin:
            with self.assertRaises(RemoteRequestUnknown):
                begin_change_with_optional_reauth(
                    session,
                    account_id=7,
                    current_email="old@example.test",
                    current_source="outlook",
                    new_email="new@example.test",
                    access_token="old-at",
                    context=context,
                )

        begin.assert_called_once()

    def test_successful_reauth_begin_with_lost_receipt_is_request_unknown(self):
        from core.accounts.email_change.service import RemoteRequestRejected, RemoteRequestUnknown, begin_change_with_optional_reauth

        session = Mock()
        fresh_session = Mock()
        context = Mock(run_id=29)
        context.remote_request_receipt.side_effect = [
            None,
            task_gateway.OperationLeaseLost("lease lost while persisting receipt"),
        ]
        with patch(
            "core.accounts.email_change.service.EmailChangeProtocol.prepare_begin",
            return_value=Mock(),
        ), patch(
            "core.accounts.email_change.service.EmailChangeProtocol.begin",
            side_effect=[
                RemoteRequestRejected("recent login required", http_status=401),
                {"success": True},
            ],
        ) as begin, patch(
            "core.accounts.email_change.reauth.perform_recent_login",
            return_value={"access_token": "fresh-at", "protocol_session": fresh_session},
        ):
            with self.assertRaises(RemoteRequestUnknown):
                begin_change_with_optional_reauth(
                    session,
                    account_id=7,
                    current_email="old@example.test",
                    current_source="outlook",
                    new_email="new@example.test",
                    access_token="old-at",
                    context=context,
                )

        self.assertEqual(2, begin.call_count)

    def test_server_error_is_request_unknown_but_client_rejection_is_explicit(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected, RemoteRequestUnknown

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        session.post.return_value = _Response({"error": {"code": "upstream"}}, status_code=503)
        with self.assertRaises(RemoteRequestUnknown):
            EmailChangeProtocol().begin(session, "at-test", "new@example.test")

        session.post.return_value = _Response({"error": {"code": "invalid_email"}}, status_code=400)
        with self.assertRaises(RemoteRequestRejected):
            EmailChangeProtocol().begin(session, "at-test", "new@example.test")
