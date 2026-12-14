"""邮箱 Recovery 用例；由原测试类组合以保持公开节点身份。"""
import os
from unittest.mock import patch
from tests.storage_support import other_records
from tests.storage_support import email_queries
from tests.storage_support import email_import_fixtures


class LocalEmailInventoryRecoveryCases:
    def test_claim_and_job_email_commit_together_and_missing_job_rolls_back(self):
        inv = self.inventory()
        self.add('icloud_hide', 'bound@example.test')
        root = other_records.create_registration_job( {'job_uuid': 'root', 'status': 'queued', 'batch_id': 'batch'})
        child = other_records.create_registration_job( {'job_uuid': 'child', 'status': 'queued', 'batch_id': 'batch', 'root_job_id': root})
        row = inv.claim('icloud_hide', job_id=child, batch_id='batch', acquisition_id='bound')
        self.assertEqual(other_records.snapshot_registration_job( root)['email'], row['email'])
        self.assertEqual(other_records.snapshot_registration_job( child)['email'], row['email'])
        self.add('icloud_hide', 'rollback@example.test')
        with self.assertRaisesRegex(RuntimeError, 'local_email_job_missing'):
            inv.claim('icloud_hide', job_id=9999, acquisition_id='rollback')
        self.assertEqual(inv.summary('icloud_hide')['available'], 1)
        self.assertEqual(email_queries.count_local_email_claims(), 1)


    def test_unknown_and_available_release_keep_local_claim_occupied_without_remote_report(self):
        from core.email import provider as email_provider
        from core.email.email_butler import client as butler
        from core.email.icloud_hide import client as hme
        inv = self.inventory()
        self.add('icloud_hide', 'retained@icloud.com')
        inv.claim('icloud_hide', owner_kind='test', owner_id='one', acquisition_id='retained')
        with patch.object(butler, '_request', side_effect=AssertionError('本地领取不依赖远端上报')):
            hme.release_account('retained@icloud.com', status='request_unknown')
            email_provider.release_email('retained@icloud.com', status='available', source='icloud_hide')
        self.assertFalse(email_provider.release_email_if_unconsumed('retained@icloud.com'))
        self.assertEqual(inv.summary('icloud_hide')['used'], 1)
        self.assertEqual(inv.summary('icloud_hide')['available'], 0)


    def test_hme_bridge_claim_pins_context_and_keeps_it_after_settings_change(self):
        from config import email as cfg
        from core.email.email_butler import client as butler, bridge as bridge
        from core.email import derivation as email_derivation
        inv = self.inventory()
        self.add('icloud_hide', 'pinned@icloud.com')
        with patch.dict(os.environ), patch.object(email_derivation, '_save_profile_secret',
                side_effect=lambda key, value: os.environ.__setitem__(key, value)), patch.multiple(
                cfg, EMAIL_BUTLER_API_BASE='https://fixed.example/v1', EMAIL_BUTLER_API_KEY='test-value',
                ICLOUD_HME_FORWARD_IMAP_EMAIL='final@example.test'), patch.object(
                butler, '_request', side_effect=AssertionError('本地领取不能调用远端')):
            account = bridge.pick_account(owner_kind='test', owner_id='one', acquisition_id='pinned')
            butler._CONTEXT_CACHE.clear()
            with patch.multiple(cfg, EMAIL_BUTLER_API_BASE='https://changed.example/v1', EMAIL_BUTLER_API_KEY='changed'):
                restored = bridge.restore_context(account.email)
            self.assertEqual(restored.api_base, 'https://fixed.example/v2')
            self.assertEqual(restored.acquisition_id, 'fixture:pinned@icloud.com')


    def test_hme_fixed_route_survives_cache_loss_bridge_off_and_sidecar_mode(self):
        from config import email as cfg
        from core.email.email_butler import client as butler, bridge as bridge
        from core.email import derivation as email_derivation
        from core.email.icloud_hide import client as hme
        from core.email import provider as email_provider
        self.add('icloud_hide', 'stable@icloud.com')
        with patch.object(email_derivation, '_save_profile_secret', side_effect=lambda key, value: os.environ.__setitem__(key, value)), patch.multiple(
                cfg, EMAIL_BUTLER_API_BASE='https://fixed.example/v1', EMAIL_BUTLER_API_KEY='test-value',
                ICLOUD_HME_FORWARD_IMAP_EMAIL='final@example.test'):
            bridge.pick_account(owner_kind='test', owner_id='one', acquisition_id='stable')
        butler._CONTEXT_CACHE.clear()
        with patch.multiple(cfg, ICLOUD_HME_BUTLER_BRIDGE_ENABLED=False, ICLOUD_HME_INBOX_MODE='sidecar',
                EMAIL_BUTLER_API_BASE='https://changed.example/v1', EMAIL_BUTLER_API_KEY='changed'), patch.object(
                butler, 'fetch_inbound_otp', return_value='000000') as fetch, patch.object(
                hme, '_request', side_effect=AssertionError('固定路由不能改回sidecar')):
            email_provider.restore_email_context('stable@icloud.com', source='icloud_hide')
            self.assertEqual(hme.fetch_latest_otp('stable@icloud.com', after_ts=100, max_wait=1), '000000')
        self.assertEqual(fetch.call_args.kwargs['api_base'], 'https://fixed.example/v2')
        self.assertEqual(fetch.call_args.kwargs['api_key'], 'test-value')
        self.assertEqual(fetch.call_args.kwargs['mailbox_email'], 'final@example.test')


    def test_hme_fixed_imap_route_survives_global_butler_bridge_change(self):
        from config import email as cfg
        from core.email.icloud_hide import client as hme
        from core.email import forward_imap as imap
        profile = other_records.create_email_inbox_profile( {
            'inbox_key': 'fixed-imap', 'connector': 'forward_imap', 'credential_ref': 'LOCAL_TEST_BUTLER_SECRET',
            'revision': 1, 'state': 'active', 'inbox_locator': {
                'server': 'imap.example.test', 'port': 993, 'email': 'fixed@example.test'},
        })
        self.add('icloud_hide', 'imap@icloud.com', derivation_policy={'inbox_profile_id': profile})
        hme.pick_account(owner_kind='test', owner_id='one', acquisition_id='imap')
        with patch.multiple(cfg, ICLOUD_HME_BUTLER_BRIDGE_ENABLED=True, ICLOUD_HME_INBOX_MODE='sidecar'), patch.object(
                imap, 'fetch_latest_otp', return_value='000000') as fetch, patch.object(
                __import__('core.email.email_butler.client', fromlist=['_request']), '_request', side_effect=AssertionError('不能把固定IMAP改为Butler')):
            self.assertEqual(hme.fetch_latest_otp('imap@icloud.com', after_ts=100), '000000')
        self.assertEqual(fetch.call_count, 1)


    def test_primary_clients_pick_existing_material_without_import_or_generation(self):
        from core.email.outlook import client as outlook_client
        from core.email.generic_api import client as generic_api_mail_client
        from core.email.cloudflare_domain import client as qqmail_client
        self.add('outlook', 'outlook@example.test', password='fixture', client_id='client', refresh_token='refresh')
        self.add('generic_api', 'api@example.test', code_url='https://code.example.test/read')
        self.add('cloudflare_domain', 'domain@example.test')
        with patch('requests.request', side_effect=AssertionError('领取不访问远端')), patch.object(
                generic_api_mail_client, 'import_from_file', side_effect=AssertionError('禁止运行时导入')), patch.object(
                qqmail_client.random, 'choices', side_effect=AssertionError('禁止运行时生成')):
            self.assertEqual(outlook_client.pick_account().email, 'outlook@example.test')
            self.assertEqual(generic_api_mail_client.pick_account().code_url, 'https://code.example.test/read')
            self.assertEqual(qqmail_client.pick_domain_email(), 'domain@example.test')


    def test_old_claimed_butler_intent_restores_original_without_consuming_local_stock(self):
        from core.email.email_butler import client as butler
        inv = self.inventory()
        self.add('email_butler', 'unused@icloud.com')
        other_records.create_butler_claim_intent( {
            'acquisition_id': 'confirmed', 'owner_kind': 'test', 'owner_id': 'one', 'status': 'claimed',
            'api_base': 'https://old.example/v1', 'credential_ref': 'LOCAL_OLD_TEST_SECRET',
            'address_norm': 'original@icloud.com', 'mailbox': {
                'id': 'old-id', 'email': 'original@icloud.com', 'provider': 'icloud_hme',
                'recipient_mode': 'forwarded_exact_v1', 'strict_family': True, 'mailbox_email': 'final@example.test'},
        })
        with patch.dict(os.environ, {'LOCAL_OLD_TEST_SECRET': 'test-value'}), patch.object(
                butler, '_request', side_effect=AssertionError('禁止重新提交旧领取')):
            account = butler.pick_account(owner_kind='test', owner_id='one', acquisition_id='confirmed')
        self.assertEqual(account.email, 'original@icloud.com')
        self.assertEqual(account.api_base, 'https://old.example/v2')
        self.assertEqual(inv.summary('email_butler')['available'], 1)


    def test_old_claimed_butler_mailbox_mismatch_and_expired_generic_never_reallocate(self):
        from core.email.email_butler import client as butler, lease_bindings, v2
        for identity, mailbox in [
            ('mismatch', {'id': 'old-id', 'email': 'different@icloud.com', 'provider': 'icloud_hme',
                'recipient_mode': 'forwarded_exact_v1', 'strict_family': True, 'mailbox_email': 'final@example.test'}),
            ('expired', {'id': 'old-id', 'email': 'original@icloud.com', 'provider': 'mailcom',
                'leased_until': '2000-01-01T00:00:00Z'}),
        ]:
            with self.subTest(identity=identity):
                other_records.create_butler_claim_intent( {
                    'acquisition_id': identity, 'owner_kind': 'test', 'owner_id': 'one', 'status': 'claimed',
                    'api_base': 'https://old.example/v1', 'credential_ref': 'LOCAL_TEST_BUTLER_SECRET',
                    'address_norm': 'original@icloud.com', 'mailbox': mailbox,
                })
                with patch.object(butler, '_request', side_effect=AssertionError('禁止申请/续租旧地址')), patch.object(
                        v2, 'create_lease', side_effect=AssertionError('过期恢复不能新领邮箱')) as create:
                    if identity == 'mismatch':
                        with self.assertRaises(butler.EmailButlerClientError):
                            butler.pick_account(owner_kind='test', owner_id='one', acquisition_id=identity)
                    else:
                        # 旧短租快照不再决定 v2 当前权限；领取保留原身份，读取前核对迁移租约。
                        account = butler.pick_account(owner_kind='test', owner_id='one', acquisition_id=identity)
                        self.assertEqual(account.email, 'original@icloud.com')
                        with patch.object(lease_bindings, 'resolve', side_effect=v2.ButlerV2Error(
                                'lease_expired', status_code=410)) as resolve:
                            with self.assertRaises(butler.EmailButlerClientError) as caught:
                                butler.fetch_latest_otp(account.email, max_wait=1)
                        self.assertEqual(caught.exception.error_code, 'lease_expired')
                        self.assertEqual(resolve.call_args.kwargs['acquisition_id'], identity)
                    create.assert_not_called()


    def test_unknown_remote_intent_cannot_fall_back_to_local_stock(self):
        inv = self.inventory()
        self.add('email_butler', 'unused@example.test')
        other_records.create_butler_claim_intent( {
            'acquisition_id': 'unknown', 'owner_kind': 'test', 'owner_id': 'one', 'status': 'request_unknown',
            'api_base': 'https://example.test/v1', 'credential_ref': 'TEST_SECRET',
        })
        with self.assertRaisesRegex(RuntimeError, 'request_unknown'):
            inv.claim('email_butler', owner_kind='test', owner_id='one', acquisition_id='unknown')
        self.assertEqual(inv.summary('email_butler')['available'], 1)


    def test_hme_new_pick_never_syncs_creates_or_claims_remote(self):
        from core.email.email_butler import client as butler
        from core.email.icloud_hide import client as hme
        self.add('icloud_hide', 'local@icloud.com', account_id='local-account')
        with patch.object(hme, 'sync_aliases', side_effect=AssertionError('禁止自动同步')), patch.object(
                hme, 'create_address', side_effect=AssertionError('禁止自动创建')), patch.object(
                butler, '_request', side_effect=AssertionError('禁止远端发号')):
            account = hme.pick_account(owner_kind='test', owner_id='one', acquisition_id='hme')
        self.assertEqual(account.email, 'local@icloud.com')


    def test_butler_plain_local_forward_identity_restores_without_remote_claim(self):
        from core.email.email_butler import client as butler
        profile_id = other_records.create_email_inbox_profile( {
            'inbox_key': 'local-forward', 'connector': 'forward_butler', 'credential_ref': 'LOCAL_TEST_BUTLER_SECRET',
            'inbox_locator': {'api_base': 'https://fixed.example/v1', 'mailbox_email': 'final@example.test'},
            'revision': 1, 'state': 'active',
        })
        self.add('email_butler', 'local+child@icloud.com', inbox_profile_id=profile_id,
                 provider='icloud_hme', recipient_mode='forwarded_exact_v1', strict_family=True)
        with patch.dict(os.environ, {'LOCAL_TEST_BUTLER_SECRET': 'test-value'}), patch.object(
                butler, '_request', side_effect=AssertionError('本地恢复禁止调用mailboxes')):
            account = butler.pick_account(owner_kind='test', owner_id='one', acquisition_id='local-butler')
            butler._CONTEXT_CACHE.clear()
            restored = butler.restore_account_context(account.email)
        self.assertEqual(restored.api_base, 'https://fixed.example/v2')
        self.assertEqual(restored.mailbox_email, 'final@example.test')
        self.assertTrue(restored.strict_family)


    def test_butler_local_scan_and_bulk_routes_survive_release_and_settings_change(self):
        from config import email as cfg
        from core.email.email_butler import client as butler, bridge as bridge
        self.add('email_butler', 'scan+child@icloud.com')
        account = butler.pick_account(owner_kind='test', owner_id='one', acquisition_id='scan')
        butler.release_account(account.email, status='used')
        butler._CONTEXT_CACHE.clear()
        with patch.multiple(cfg, EMAIL_BUTLER_API_BASE='https://changed.example/v1', EMAIL_BUTLER_API_KEY='changed'), patch.object(
                butler, '_request', side_effect=AssertionError('不能重试退役信号接口')) as request:
            with self.assertRaises(butler.EmailButlerClientError) as caught:
                butler.scan_openai_deactivation(account.email)
            self.assertEqual(caught.exception.error_code, 'signal_scan_unsupported')
            routes = bridge.inbox_profiles_for_addresses([account.email])
        request.assert_not_called()
        self.assertEqual(routes[account.email]['api_base'], 'https://fixed.example/v2')
        self.assertEqual(routes[account.email]['api_key'], 'test-value')


    def test_source_resolution_uses_durable_local_identity_after_process_cache_loss(self):
        from config import email as cfg
        from core.email import provider as email_provider
        from core.email.email_butler import client as butler
        self.add('email_butler', 'resolve@icloud.com')
        butler.pick_account(owner_kind='test', owner_id='one', acquisition_id='resolve')
        butler._CONTEXT_CACHE.clear()
        with patch.dict(email_provider._EMAIL_SOURCE_HINTS, {}, clear=True), patch.object(cfg, 'EMAIL_SOURCE', 'outlook'):
            self.assertEqual(email_provider.resolve_email_source('resolve@icloud.com'), 'email_butler')


    def test_imported_butler_plus_identity_keeps_authentication_ledger_before_account_write(self):
        from core.auth import email_guard as guard
        from core.email.email_butler import client as butler
        self.add('email_butler', 'auth+child@icloud.com')
        account = butler.pick_account(owner_kind='test', owner_id='one', acquisition_id='auth')
        butler._CONTEXT_CACHE.clear()
        with patch.object(butler, '_request', side_effect=AssertionError('认证恢复禁止远端发号')):
            with guard.email_auth_session(account.email) as session:
                self.assertIsNotNone(session)
                self.assertIsNone(session.binding_id)
                guard.begin_generation(100)
                offered = guard.observe_candidate('fixed-message', {'recipient': account.email})
                self.assertEqual(offered['submission_state'], 'offered')
        receipts = email_import_fixtures.otp_receipts_for_message('fixed-message')
        self.assertEqual(len(receipts), 1)
        self.assertEqual(receipts[0]['candidate_message_key'], 'fixed-message')
        self.assertEqual(receipts[0]['candidate_evidence']['recipient'], account.email)
        self.assertEqual(receipts[0]['submission_state'], 'result_unknown')


    def test_legacy_remote_source_cannot_create_new_address(self):
        from core.email.provider import acquire_email
        with patch('requests.request', side_effect=AssertionError('禁止远端发号')):
            for source in ['gptmail', 'remail', 'mailcode', 'xigua', 'mailnest', 'cloudmail', 'cloudflare']:
                with self.subTest(source=source), self.assertRaisesRegex(RuntimeError, 'local_inventory_source_required'):
                    acquire_email(source)
