"""邮箱 Provider 用例；由原测试类组合以保持公开节点身份。"""
import hashlib
from unittest.mock import patch
from config import email as cfg
from core.email.email_butler import client as butler
from core.email import derivation as email_derivation, provider as email_provider
from core.storage.email import address_allocations as allocations
from tests.email.email_butler_hme_bridge_fixtures import MAILBOX, PARENT, mailbox
from tests.storage_support import other_records
from tests.storage_support import email_queries


class ButlerHMEProviderProviderCases:
    def test_historical_hme_identity_restores_and_uses_original_v2_lease(self):
        with patch.object(butler, '_request', side_effect=AssertionError('不能新申请')):
            account = self.seed_legacy('intent-17')
        self.assertEqual(account.email, PARENT)
        self.assertEqual(account.acquisition_id, 'intent-17')
        self.assertTrue(account.strict_family)
        with self.v2_inbox() as (resolve, code):
            self.assertEqual(butler.fetch_latest_otp(PARENT, after_ts=100, max_wait=1), '654321')
        self.assertEqual(resolve.call_args.args[0], PARENT)
        self.assertEqual(resolve.call_args.kwargs['acquisition_id'], 'intent-17')
        self.assertEqual(code.call_args.args[0], 'lse_original_hme')
        self.assertEqual(code.call_args.kwargs['since'], '1970-01-01T00:01:40Z')


    def test_historical_hme_receipt_missing_strict_contract_is_rejected_before_caching(self):
        value = mailbox()
        value.pop('recipient_mode')
        self.seed_legacy(value=value, restore=False)
        with patch.object(butler, '_request') as request:
            with self.assertRaisesRegex(butler.EmailButlerClientError, 'recipient_contract_unsupported'):
                butler.pick_account(owner_kind='registration_root', owner_id='root', acquisition_id='intent')
        request.assert_not_called()
        self.assertIsNone(butler.get_account_context(PARENT))


    def test_restore_rejects_a_different_full_address(self):
        intent = self.seed_legacy(value=mailbox('other@icloud.com'), restore=False)
        other_records.update_butler_claim_intent( intent['id'], {'address_norm': PARENT})
        with patch.object(butler, '_request') as request:
            with self.assertRaisesRegex(butler.EmailButlerClientError, 'recipient_mismatch'):
                butler.restore_account_context(PARENT)
        request.assert_not_called()
        self.assertIsNone(butler.get_account_context(PARENT))


    def test_otp_restore_keeps_specific_recipient_failure(self):
        intent = self.seed_legacy(value=mailbox('other@icloud.com'), restore=False)
        other_records.update_butler_claim_intent( intent['id'], {'address_norm': PARENT})
        with patch.object(butler, '_request') as request:
            with self.assertRaisesRegex(butler.EmailButlerClientError, 'recipient_mismatch'):
                butler.fetch_latest_otp(PARENT, after_ts=100, max_wait=1)
        request.assert_not_called()
        self.assertIsNone(butler.get_account_context(PARENT))


    def test_historical_report_is_explicitly_retired_without_http(self):
        with patch('requests.request') as request:
            with self.assertRaisesRegex(butler.EmailButlerClientError, 'api_version_retired') as error:
                butler._request('POST', '/identities/report', json={'email': PARENT, 'status': 'ok'})
        self.assertEqual(error.exception.error_code, 'api_version_retired')
        request.assert_not_called()


    def test_historical_hme_keeps_fixed_connection_for_otp_and_local_result(self):
        self.seed_legacy('original-connection')
        with patch.multiple(cfg, EMAIL_BUTLER_API_BASE='https://changed.test/v2', EMAIL_BUTLER_API_KEY='changed'), self.v2_inbox() as (resolve, code):
            self.assertEqual(butler.fetch_latest_otp(PARENT, after_ts=100, max_wait=1), '654321')
            butler.release_account(PARENT, status='used')
        for call in (resolve.call_args, code.call_args):
            self.assertEqual(call.kwargs['api_base'], 'https://test.example/v2')
            self.assertEqual(call.kwargs['api_key'], 'test-key')
        reports = self.reports()
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0]['state'], 'local_only')
        self.assertEqual(reports[0]['api_base'], 'https://test.example/v2')


    def test_historical_hme_scan_is_unsupported_without_reallocation(self):
        from core.email.email_butler import v2
        self.seed_legacy('scan-intent')
        butler._CONTEXT_CACHE.clear()
        before = allocations.list_inbox_profiles(inbox_key=butler._hme_profile_key(PARENT))
        with patch.object(butler, '_request') as request, patch.object(v2, 'create_lease') as create:
            with self.assertRaises(butler.EmailButlerClientError) as caught:
                butler.scan_openai_deactivation(PARENT)
        self.assertEqual(caught.exception.error_code, 'signal_scan_unsupported')
        self.assertEqual(allocations.list_inbox_profiles(inbox_key=butler._hme_profile_key(PARENT)), before)
        request.assert_not_called()
        create.assert_not_called()


    def test_cached_hme_scan_is_explicitly_unsupported_without_http_or_reallocation(self):
        context = butler.EmailButlerAccount(PARENT, 'lease-hme', provider='icloud_hme', mailbox_email=MAILBOX,
            api_base='https://cached.test/v1', api_key='cached-key', strict_family=True)
        butler._CONTEXT_CACHE[PARENT] = context
        with patch.object(butler, '_restore_hme_context', side_effect=AssertionError('不能重建身份')), \
                patch.object(butler, '_request') as request:
            with self.assertRaises(butler.EmailButlerClientError) as error:
                butler.scan_openai_deactivation(PARENT)
        self.assertEqual(error.exception.error_code, 'signal_scan_unsupported')
        self.assertIs(butler.get_account_context(PARENT), context)
        request.assert_not_called()


    def test_completed_hme_registration_retries_failed_local_result_without_remote_report(self):
        from core.registration.service import _mark_completed_registration_email
        from core.email.email_butler import usage_reports
        self.seed_legacy('stable-result')
        original_enqueue = usage_reports.enqueue
        with patch.object(usage_reports, 'enqueue', side_effect=OSError('local write failure')), \
                patch.object(butler, '_request', side_effect=AssertionError('没有远端注册报告')):
            with self.assertLogs('core.registration_service', level='ERROR'):
                self.assertFalse(_mark_completed_registration_email(PARENT, 1, source='email_butler'))
        self.assertIsNotNone(butler.get_account_context(PARENT))
        self.assertEqual(self.reports(), [])
        with patch.object(usage_reports, 'enqueue', wraps=original_enqueue), patch.object(butler, '_request') as request:
            self.assertTrue(_mark_completed_registration_email(PARENT, 1, source='email_butler'))
            self.assertTrue(_mark_completed_registration_email(PARENT, 1, source='email_butler'))
        self.assertEqual(len(self.reports()), 1)
        self.assertEqual(self.reports()[0]['state'], 'local_only')
        request.assert_not_called()


    def test_hme_local_result_recovers_persisted_identity_after_cache_loss(self):
        from core.registration.service import _mark_completed_registration_email
        self.seed_legacy('restart-result')
        self.assertTrue(_mark_completed_registration_email(PARENT, 1, source='email_butler'))
        first = self.reports()[0]
        butler._CONTEXT_CACHE.clear()
        with patch.multiple(cfg, EMAIL_BUTLER_API_BASE='', EMAIL_BUTLER_API_KEY=''), patch.object(butler, '_request') as request:
            self.assertTrue(_mark_completed_registration_email(PARENT, 1, source='email_butler'))
        self.assertEqual(len(self.reports()), 1)
        self.assertEqual(self.reports()[0]['operation_id'], first['operation_id'])
        self.assertEqual(self.reports()[0]['credential_ref'], first['credential_ref'])
        self.assertEqual(self.reports()[0]['address_norm'], PARENT)
        request.assert_not_called()


    def test_hme_local_persistence_failure_can_retry_same_confirmed_acquisition(self):
        from core.storage.email import butler_claims as claims
        self.seed_legacy('persist-retry', restore=False)
        with patch.object(email_derivation, '_save_profile_secret', side_effect=OSError('临时写入失败')), \
                patch.object(butler, '_request') as request:
            with self.assertRaisesRegex(butler.EmailButlerClientError, 'email_derivation_profile_unavailable'):
                butler.pick_account(owner_kind='registration_root', owner_id='root', acquisition_id='persist-retry')
        self.assertIsNone(butler.get_account_context(PARENT))
        self.assertEqual(claims.get_intent('persist-retry')['status'], 'claimed')
        with patch.object(butler, '_request') as retry:
            account = butler.pick_account(owner_kind='registration_root', owner_id='root', acquisition_id='persist-retry')
        self.assertEqual(account.email, PARENT)
        self.assertEqual(account.acquisition_id, 'persist-retry')
        request.assert_not_called()
        retry.assert_not_called()


    def test_unknown_hme_outcomes_keep_context_and_do_not_report(self):
        account = butler.EmailButlerAccount(email=PARENT, mailbox_id="lease-test", provider="icloud_hme",
            mailbox_email=MAILBOX, recipient_mode="forwarded_exact_v1", strict_family=True)
        butler._CONTEXT_CACHE[PARENT] = account
        with patch.object(butler, "_request", side_effect=AssertionError("未知结果不能报告或释放")):
            for status in ("request_unknown", "unknown", "running", "reserved"):
                butler.release_account(PARENT, status=status)
                self.assertIs(butler.get_account_context(PARENT), account)
        butler._CONTEXT_CACHE.clear()
        with patch.object(butler, "_restore_hme_context", side_effect=AssertionError("未知结果不恢复或改变身份")):
            for status in ("request_unknown", "unknown", "running", "reserved"):
                butler.release_account(PARENT, status=status)


    def test_hme_success_aliases_keep_one_local_operation_after_cache_loss(self):
        self.seed_legacy('success-aliases')
        with patch.object(butler, '_request') as request:
            butler.release_account(PARENT, status='used')
            self.assertIsNone(butler.get_account_context(PARENT))
            operation = self.reports()[0]['operation_id']
            butler.release_account(PARENT, status='success')
        self.assertEqual(len(self.reports()), 1)
        self.assertEqual(self.reports()[0]['operation_id'], operation)
        self.assertEqual(self.reports()[0]['state'], 'local_only')
        request.assert_not_called()


    def test_generic_restore_and_v2_otp_keep_hme_identity_after_success_and_cache_loss(self):
        self.seed_legacy('original-acquisition')
        butler.release_account(PARENT, status='used')
        operation_id = self.reports()[0]['operation_id']
        before_profiles = allocations.list_inbox_profiles(inbox_key=butler._hme_profile_key(PARENT))
        with patch.multiple(cfg, EMAIL_BUTLER_API_BASE='https://changed.test/v2', EMAIL_BUTLER_API_KEY='changed'), self.v2_inbox() as (resolve, _):
            self.assertEqual(email_provider.restore_email_context(PARENT, source='email_butler'), 'email_butler')
            restored = butler.restore_account_context(PARENT, api_base='https://override.test/v2', api_key='override')
            self.assertEqual((restored.api_base, restored.api_key, restored.acquisition_id),
                             ('https://test.example/v2', 'test-key', 'original-acquisition'))
            butler.release_account(PARENT, status='success')
            self.assertIsNone(butler.get_account_context(PARENT))
            self.assertEqual(butler.fetch_latest_otp(PARENT, after_ts=100, max_wait=1), '654321')
            self.assertEqual(resolve.call_args.kwargs['acquisition_id'], 'original-acquisition')
            butler.release_account(PARENT, status='used')
        self.assertEqual(allocations.list_inbox_profiles(inbox_key=butler._hme_profile_key(PARENT)), before_profiles)
        self.assertEqual(len(self.reports()), 1)
        self.assertEqual(self.reports()[0]['operation_id'], operation_id)


    def test_hme_local_result_uses_persisted_identity_over_empty_cached_acquisition(self):
        self.seed_legacy('persisted-acquisition')
        before_profiles = allocations.list_inbox_profiles(inbox_key=butler._hme_profile_key(PARENT))
        cached = butler.get_account_context(PARENT)
        cached.acquisition_id = ''
        cached.api_base, cached.api_key = 'https://changed.test/v2', 'changed'
        with patch.object(butler, '_request') as request:
            butler.release_account(PARENT, status='used')
        report = self.reports()[0]
        expected = hashlib.sha256(b'turb-hme:persisted-acquisition:ok').hexdigest()
        self.assertEqual(report['operation_id'], expected)
        self.assertEqual(report['api_base'], 'https://test.example/v2')
        self.assertEqual(report['credential_ref'], before_profiles[0]['credential_ref'])
        self.assertEqual(allocations.list_inbox_profiles(inbox_key=butler._hme_profile_key(PARENT)), before_profiles)
        request.assert_not_called()


    def test_mailcom_result_does_not_release_remote_lease_or_inherit_hme_identity(self):
        from core.email.email_butler import v2
        self.seed_legacy('shared-final')
        other = 'mailcom@example.test'
        butler._CONTEXT_CACHE[other] = butler.EmailButlerAccount(email=other, mailbox_id='mailcom-test', provider='mailcom')
        with patch.object(butler, '_request') as request, patch.object(v2, 'release') as release:
            butler.release_account(other, status='used')
            self.assertIsNone(butler.get_account_context(other))
            butler.release_account(other, status='used')
        self.assertEqual(email_queries.all_email_usage_reports(), [])
        self.assertIsNotNone(butler.get_account_context(PARENT))
        request.assert_not_called()
        release.assert_not_called()
