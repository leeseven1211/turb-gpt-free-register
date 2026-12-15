"""历史 HME 验证码保留收件人和验证时间证据。"""
from datetime import datetime, timezone
import unittest
from unittest.mock import patch

from core.email.email_butler import client as butler, v2, lease_bindings


PARENT = "alias@icloud.com"
CHILD = "alias+child@icloud.com"


class StrictButlerReceiptTests(unittest.TestCase):
    def inbound(self, payload, *, after_ts=100, address=CHILD):
        binding = {'lease_id': 'lse_original', 'client_id': 'client-fixture',
                   'email': address, 'service': 'openai', 'api_base': 'https://pinned.test/v2'}
        result = {'lease_id': 'lse_original', 'service': 'openai', 'status': 'matched',
                  'verification_code': '123456', 'code_id': 'code_original',
                  'received_at': '1970-01-01T00:01:41Z', **payload}
        with patch.object(lease_bindings, 'resolve', return_value=binding), patch.object(
            v2, 'code', return_value=result
        ) as request, patch.dict(butler._CONTEXT_CACHE, {}, clear=True):
            value = butler.fetch_inbound_otp(address, after_ts=after_ts, max_wait=1,
                require_recipient_evidence=True, strict_family=True, api_base='https://pinned.test/v2', api_key='fixture')
        return value, request.call_args.kwargs

    def test_strict_explicit_challenge_does_not_include_previous_30_seconds(self):
        value, request = self.inbound({})
        self.assertEqual(value, '123456')
        self.assertEqual(request['since'], datetime.fromtimestamp(100, timezone.utc).isoformat().replace('+00:00', 'Z'))

    def test_strict_validated_candidate_keeps_stable_message_and_recipient_evidence(self):
        with patch('core.auth.email_guard.observe_candidate') as observe:
            self.inbound({'body': '不会写入候选账本'})
        observe.assert_called_once()
        self.assertTrue(observe.call_args.args[0].endswith(':code_original'))
        self.assertEqual(observe.call_args.kwargs['evidence']['recipient'], CHILD)
        self.assertEqual(observe.call_args.kwargs['evidence']['contract'], 'butler.v2.lease')
        self.assertNotIn('body', str(observe.call_args))
        self.assertNotIn('123456', str(observe.call_args))

    def test_invalid_receipt_never_records_candidate(self):
        for changes in ({'lease_id': 'lse_other'}, {'service': 'grok'},
                        {'verification_code': 'ABC123'}, {'received_at': '1970-01-01T00:01:39Z'}):
            with self.subTest(changes=changes), patch('core.auth.email_guard.observe_candidate') as observe:
                with self.assertRaises(butler.EmailButlerClientError):
                    self.inbound(changes)
                observe.assert_not_called()

    def test_parent_challenge_keeps_same_explicit_time_boundary(self):
        _, request = self.inbound({}, address=PARENT)
        self.assertEqual(request['since'], datetime.fromtimestamp(100, timezone.utc).isoformat().replace('+00:00', 'Z'))

if __name__ == "__main__":
    unittest.main()
