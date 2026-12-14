from __future__ import annotations
from unittest.mock import Mock
from tests.accounts.email_change_samples import _Response




class EmailChangeEligibilityTestsCases3:
    def test_prepared_verify_keeps_remote_response_classification(self):
        from core.accounts.email_change.service import EmailChangeProtocol, RemoteRequestRejected, RemoteRequestUnknown

        for status, expected in ((400, RemoteRequestRejected), (503, RemoteRequestUnknown)):
            with self.subTest(status=status):
                session = Mock()
                session.get_chatgpt_headers.return_value = {}
                session.device_id = "device-test"
                session.navigator_language.return_value = "en-US"
                protocol = EmailChangeProtocol()
                prepared = protocol.prepare_verify(session, "at-test", "new@example.test", "123456")
                session.get_chatgpt_headers.side_effect = AssertionError("verify 不应再次准备请求")
                session.post.return_value = _Response({"error": {"code": "rejected"}}, status_code=status)

                with self.assertRaises(expected):
                    protocol.verify(session, "at-test", "new@example.test", "123456", prepared=prepared)

                session.post.assert_called_once()

        session = Mock()
        session.get_chatgpt_headers.return_value = {}
        session.device_id = "device-test"
        session.navigator_language.return_value = "en-US"
        protocol = EmailChangeProtocol()
        prepared = protocol.prepare_verify(session, "at-test", "new@example.test", "123456")
        response = Mock(status_code=200)
        response.json.side_effect = ValueError("response lost")
        session.post.return_value = response
        with self.assertRaises(RemoteRequestUnknown):
            protocol.verify(session, "at-test", "new@example.test", "123456", prepared=prepared)
        session.post.assert_called_once()
