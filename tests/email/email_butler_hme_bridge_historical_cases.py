"""邮箱 Historical 用例；由原测试类组合以保持公开节点身份。"""
import os
from unittest.mock import patch
from config import email as cfg
from core.email.email_butler import client as butler
from core.email import derivation as email_derivation, provider as email_provider
from core.email import forward_imap as imap
from core.email.icloud_hide import client as hme
from core.storage.email import address_allocations as allocations
from tests.email.email_butler_hme_bridge_fixtures import MAILBOX, PARENT
from tests.storage_support import other_records
from tests.storage_support import email_queries


class HistoricalHMEBridgeHistoricalCases:
    def test_historical_child_restores_and_receives_without_sidecar_imap_or_old_secret(self):
        address = self.child['address']
        with self.v2_inbox() as (restored, fetched), patch.object(
                hme, '_request', side_effect=AssertionError('不能依赖本机 sidecar')), patch.object(
                imap, '_connect', side_effect=AssertionError('不能读取本机 IMAP')):
            self.assertEqual(email_provider.restore_email_context(address, source='icloud_hide'), 'icloud_hide')
            self.assertEqual(email_provider.wait_for_otp(address, after_ts=100, email_source='icloud_hide', max_wait=1), '654321')
        self.assertEqual(restored.call_args.args, (address,))
        self.assertEqual(fetched.call_args.kwargs['since'], '1970-01-01T00:01:40Z')
        saved = allocations.get_allocation(self.child['id'])
        self.assertEqual((saved['address'], saved['owner_id'], saved['acquisition_id'], saved['state']),
            (address, 'history-root', 'history-intent', 'reserved'))


    def test_direct_parent_and_bound_entrypoints_use_bridge(self):
        with self.v2_inbox() as (restored, fetched), patch.object(
                imap, '_connect', side_effect=AssertionError('不能读取本机 IMAP')), patch.object(
                hme, '_request', side_effect=AssertionError('不能访问 sidecar')):
            self.assertEqual(hme.fetch_latest_otp(PARENT, after_ts=100, max_wait=1), '654321')
            self.assertEqual(email_derivation.fetch_bound_otp(self.child['address'], after_ts=100, max_wait=1), '654321')
        self.assertEqual([call.args[0] for call in restored.call_args_list], [PARENT, self.child['address']])
        self.assertNotEqual(fetched.call_args_list[0].args[0], fetched.call_args_list[1].args[0])


    def test_strict_butler_candidate_is_retained_in_child_authentication_ledger(self):
        from core.auth.email_guard import email_auth_session
        address = self.child['address']
        with email_auth_session(address) as session, self.v2_inbox():
            self.assertEqual(email_provider.wait_for_otp(address, after_ts=100, max_wait=1), '654321')
            saved = allocations.get_otp_request(session.row['id'])
            self.assertTrue(saved['candidate_message_key'].endswith(':code_stable_delivery'))
            self.assertEqual(saved['candidate_evidence']['recipient'], address)
            self.assertEqual(saved['candidate_evidence']['contract'], 'butler.v2.lease')
            self.assertEqual(saved['candidate_evidence']['code_id'], 'code_stable_delivery')
            self.assertEqual(saved['submission_state'], 'offered')
            self.assertEqual(saved['cursor']['butler_v2_after_code_id'], 'code_stable_delivery')
            self.assertNotIn('original_recipients', saved['candidate_evidence'])
            self.assertNotIn('654321', str(saved))


    def test_bulk_scan_restores_parent_profile_without_any_child_allocation(self):
        from core.email.email_butler import bridge as email_butler_bridge

        ref = "EMAIL_DERIVATION_BUTLER_SECRET_PARENT_ONLY"
        profile = allocations.create_inbox_profile(inbox_key="parent-only-butler", connector="forward_butler", credential_ref=ref,
            inbox_locator={"api_base": "https://pinned.test/v1", "mailbox_email": MAILBOX})
        parent = "parent-only@icloud.com"
        other_records.create_icloud_mailbox( {
            "email": parent, "account_id": "apple-stable", "status": "used",
            "derivation_policy": {"inbox_profile_id": profile["id"]}})
        with patch.dict(os.environ, {ref: "pinned-key"}):
            restored = email_butler_bridge.inbox_profiles_for_addresses([parent])
        self.assertEqual(restored[parent]["api_base"], "https://pinned.test/v2")
        self.assertEqual(restored[parent]["api_key"], "pinned-key")
        self.assertTrue(restored[parent]["strict_family"])


    def test_release_of_fixed_imap_child_retains_identity_without_remote_report(self):
        with patch.object(butler, "_request", side_effect=self.request) as request:
            email_provider.release_email(self.child["address"], status="used", source="icloud_hide")
        request.assert_not_called()
        self.assertEqual(email_queries.all_email_usage_reports(), [])
        saved = allocations.get_allocation(self.child["id"])
        self.assertEqual(saved["state"], "used")
        self.assertEqual(saved["acquisition_id"], "history-intent")
        self.assertEqual(saved["owner_id"], "history-root")


    def test_unknown_outcome_does_not_release_remote_identity(self):
        with patch.object(butler, "_request", side_effect=self.request) as request:
            email_provider.release_email(self.child["address"], status="request_unknown", source="icloud_hide")
        self.assertFalse(any(call.args[1] in {"/identities/report", "/mailboxes"} for call in request.call_args_list))
        self.assertEqual(allocations.get_allocation(self.child["id"])["state"], "reserved")


    def test_parent_uses_pinned_butler_profile_when_global_connection_changes(self):
        from core.storage.email.inbox_cutover import apply_cutover, plan_cutover
        ref = 'EMAIL_DERIVATION_BUTLER_SECRET_PINNED'
        apply_cutover(plan_cutover(api_base='https://pinned.test/v1', mailbox_email=MAILBOX, credential_ref=ref))
        with patch.dict(os.environ, {ref: 'pinned-key'}), patch.multiple(cfg,
                EMAIL_BUTLER_API_BASE='', EMAIL_BUTLER_API_KEY='', ICLOUD_HME_FORWARD_IMAP_EMAIL=''), \
                self.v2_inbox() as (restored, fetched):
            self.assertEqual(hme.fetch_latest_otp(PARENT, after_ts=100, max_wait=1), '654321')
        self.assertEqual(restored.call_args.args, (PARENT,))
        self.assertEqual(restored.call_args.kwargs['credential_ref'], ref)
        self.assertEqual(restored.call_args.kwargs['api_base'], 'https://pinned.test/v2')
        self.assertEqual(restored.call_args.kwargs['api_key'], 'pinned-key')
        self.assertEqual(fetched.call_args.kwargs['api_base'], 'https://pinned.test/v2')
        self.assertEqual(fetched.call_args.kwargs['api_key'], 'pinned-key')


    def test_unknown_parent_preserves_local_pool_state(self):
        before = other_records.snapshot_icloud_mailbox( self.parent)
        with patch.object(butler, "_request", side_effect=AssertionError("未知结果不写远端")):
            hme.release_account(PARENT, status="request_unknown")
        self.assertEqual(other_records.snapshot_icloud_mailbox( self.parent), before)


    def test_new_hme_pick_requires_local_inventory_while_historical_child_restores(self):
        with patch.object(hme, 'sync_aliases', side_effect=AssertionError('不能访问 sidecar')), \
                patch.object(butler, '_request') as request:
            with self.assertRaisesRegex(hme.ICloudHMEError, 'local_email_inventory_empty'):
                hme.pick_account(owner_kind='registration_root', owner_id='root', acquisition_id='fresh-intent')
            self.assertEqual(email_provider.acquire_email('icloud_hide', owner_kind='registration_root',
                             owner_id='history-root', acquisition_id='history-intent'), self.child['address'])
        request.assert_not_called()


    def test_flag_disabled_preserves_original_bound_route(self):
        with patch.object(cfg, "ICLOUD_HME_BUTLER_BRIDGE_ENABLED", False), patch.object(
                email_derivation, "_profile_credentials", return_value={"connector": "forward_imap"}), patch.object(
                imap, "fetch_latest_otp", return_value="123456"), patch.object(
                butler, "_request", side_effect=AssertionError("关闭开关不能调用 Butler")):
            self.assertEqual(hme.fetch_latest_otp(self.child["address"], after_ts=100, max_wait=1), "123456")


    def test_report_operation_id_stays_stable_on_same_outcome_retry(self):
        from core.storage.email.inbox_cutover import apply_cutover, plan_cutover
        reference = "EMAIL_DERIVATION_BUTLER_SECRET_REPORT_FIXTURE"
        apply_cutover(plan_cutover(api_base="https://fixed.example/v1", mailbox_email=MAILBOX, credential_ref=reference))
        with patch.object(butler, "_request", side_effect=self.request) as request:
            hme.release_account(self.child["address"], status="success")
            hme.release_account(self.child["address"], status="used")
        request.assert_not_called()
        reports = email_queries.all_email_usage_reports()
        self.assertEqual(len(reports), 1)
        self.assertEqual(reports[0]["state"], "local_only")
        self.assertEqual(reports[0]["credential_ref"], reference)
        self.assertEqual(reports[0]["address_norm"], self.child["address"])
