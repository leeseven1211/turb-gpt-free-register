"""Butler consumer intents and full-address remote identity protection."""
import os
from unittest.mock import patch

from core.email.inventory import LocalEmailInventoryError

from config import email as cfg
from core.email.email_butler import client as client
from core.auth import email_guard as guard
from core.email import derivation as email_derivation

from core.storage.email import address_allocations as allocations
from tests.support_pg import PostgresTestCase
from tests.storage_support import other_records, email_import_fixtures, email_queries

from tests.storage_support import email_lifecycle


class ButlerConsumptionTestsCases2:
    def test_expired_non_hme_original_lease_fails_closed_without_new_allocation(self):
        from core.email.email_butler import lease_bindings, v2
        self.seed_legacy_intent(mailbox={'id': 'generic-1', 'email': 'generic@example.test',
                                        'provider': 'mailcom', 'leased_until': '2000-01-01T00:00:00Z'})
        account = self.acquire()
        client._CONTEXT_CACHE.clear()
        with patch.object(lease_bindings, 'resolve', side_effect=v2.ButlerV2Error('lease_expired', '原租约已到期')), \
                patch.object(v2, 'create_lease') as create, patch.object(client, '_request') as request:
            with self.assertRaisesRegex(client.EmailButlerClientError, '原租约已到期') as caught:
                client.fetch_latest_otp(account.email, after_ts=100, max_wait=1)
        self.assertEqual(caught.exception.error_code, 'lease_expired')
        create.assert_not_called()
        request.assert_not_called()

    def test_ordinary_mailbox_v2_read_keeps_claim_connection_after_global_change(self):
        from core.email.email_butler import lease_bindings, v2
        self.seed_legacy_intent(mailbox={'id': 'generic-1', 'email': 'generic@example.test', 'provider': 'mailcom'})
        account = self.acquire()
        binding = {'lease_id': 'lse_original', 'client_id': 'original-client', 'api_base': 'https://butler.test/v2'}
        receipt = {'lease_id': 'lse_original', 'service': 'openai', 'status': 'matched',
                   'verification_code': '000000', 'code_id': 'code-original', 'received_at': '1970-01-01T00:02:00Z'}
        with patch.multiple(cfg, EMAIL_BUTLER_API_BASE='https://changed.test/v2', EMAIL_BUTLER_API_KEY='changed-key'), \
                patch.object(lease_bindings, 'resolve', return_value=binding) as resolve, \
                patch.object(v2, 'code', return_value=receipt) as code, patch.object(v2, 'create_lease') as create:
            self.assertEqual(client.fetch_latest_otp(account.email, after_ts=100, max_wait=1), '000000')
        self.assertEqual(resolve.call_args.kwargs['api_base'], 'https://butler.test/v2')
        self.assertEqual(resolve.call_args.kwargs['api_key'], 'fixture-key')
        self.assertEqual(code.call_args.kwargs['api_base'], 'https://butler.test/v2')
        self.assertEqual(code.call_args.kwargs['api_key'], 'fixture-key')
        create.assert_not_called()

    def test_unknown_claim_and_owner_conflict_prevent_source_fallback(self):
        from core.email import provider as email_provider
        self.seed_legacy_intent(state='request_unknown')
        with patch.object(cfg, 'EMAIL_SOURCE', 'email_butler,outlook'), patch(
            'core.email.outlook.client.pick_account', side_effect=AssertionError('原意图不能换邮箱来源')
        ) as fallback:
            for owner in ('17', '18'):
                with self.subTest(owner=owner), self.assertRaises(LocalEmailInventoryError) as caught:
                    email_provider.acquire_email(owner_kind='registration_root', owner_id=owner,
                                                 acquisition_id='registration:17')
                self.assertTrue(caught.exception.request_unknown or caught.exception.identity_locked)
        fallback.assert_not_called()

    def test_delayed_known_rejection_never_overwrites_unknown_claim(self):
        from core.storage.email import butler_claims as claims
        self.seed_legacy_intent(state='request_unknown')
        current = claims.record_result('registration:17', rejected=True)
        self.assertEqual(current['status'], 'request_unknown')

    def test_concurrent_legacy_store_has_one_first_submitter(self):
        from concurrent.futures import ThreadPoolExecutor
        from core.storage.email import butler_claims as claims
        self.seed_legacy_intent(state='prepared')
        with patch.object(client, '_request') as request, ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: claims.mark_submitting('registration:17'), range(2)))
        self.assertEqual(sum(admitted for admitted, _ in results), 1)
        self.assertEqual(claims.get_intent('registration:17')['status'], 'submitting')
        request.assert_not_called()
