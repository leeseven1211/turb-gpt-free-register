"""邮箱 Claims 用例；由原测试类组合以保持公开节点身份。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import patch
from tests.storage_support import email_inventory_fixtures
from tests.storage_support.email_collection_transactions import commit_account_under_address_lock
from tests.storage_support.email_lock_observations import observed_delete_lock
from tests.storage_support.orm_rows import query_count
from tests.storage_support import other_records
from tests.storage_support import email_queries


class LocalEmailInventoryClaimsCases:
    def test_repeated_claim_preserves_job_and_attempt_versions_and_repairs_changes(self):
        from core.storage import registration

        inv = self.inventory()
        self.add('generic_api', 'bound@example.test')
        root = other_records.create_registration_job({'job_uuid': 'root', 'status': 'queued'})
        child = other_records.create_registration_job({'job_uuid': 'child', 'root_job_id': root, 'status': 'queued'})
        attempt = registration.ensure_attempt_for_job(root)

        def versions():
            return (
                other_records.snapshot_registration_job(root, include_version=True)['__record_version'],
                other_records.snapshot_registration_job(child, include_version=True)['__record_version'],
                email_inventory_fixtures.claim_attempt_version(root),
            )

        initial = inv.claim('generic_api', job_id=child, batch_id='batch')
        before = versions()
        self.assertEqual(initial, inv.claim('generic_api', job_id=child, batch_id='batch'))
        self.assertTrue(email_inventory_fixtures.repeated_claim_holds_attempt(root, child, initial['email']))
        self.assertEqual(before, versions())
        other_records.update_registration_job(child, {'email_source': 'outlook'})
        registration.ensure_attempt_for_job(root, data={'email_source': 'outlook'})
        inv.claim('generic_api', job_id=child, batch_id='batch')
        self.assertEqual('generic_api', other_records.snapshot_registration_job(child)['email_source'])
        self.assertEqual('generic_api', registration.get_attempt(attempt['id'])['data']['email_source'])
        self.assertEqual(before[0], versions()[0])

    def test_address_lookup_in_one_query_preserves_first_source_and_promoted_fields(self):
        inv = self.inventory()
        row_id = self.add('icloud_hide', 'Mixed@example.test', account_id='linked-id')
        self.add('email_butler', 'mixed@example.test')
        with query_count() as queries:
            found = inv.find_local_email(' MIXED@example.test ')
            missing = inv.find_local_email('missing@example.test')
        self.assertIsNone(missing)
        self.assertEqual(found, ('icloud_hide', email_inventory_fixtures.snapshot_mailbox('icloud_hide', row_id)))
        self.assertEqual(queries.count, 2)

    def test_inventory_all_sources_single_snapshot_in_source_order(self):
        inv = self.inventory()
        self.add('outlook', 'one@example.test', expires_at_epoch=2100000000)
        self.add('generic_api', 'one@example.test')
        self.add('cloudflare_domain', 'two@example.test', expires_at_epoch=2000000000)
        self.add('icloud_hide', 'three@example.test', status='used')
        self.add('email_butler', 'three@example.test')
        with query_count() as availability:
            ready = inv.availability()
        with query_count() as summary:
            counts = inv.summary(include_next_expiry=True)
        self.assertEqual((availability.count, summary.count), (1, 1))
        self.assertEqual(tuple(ready), tuple(inv.TABLES))
        self.assertEqual(list(ready.values()), [True, False, True, False, False])
        self.assertEqual(counts['sources'], [inv.summary(source)['sources'][0] for source in inv.TABLES])
        self.assertEqual((counts['total'], counts['available'], counts['used']), (5, 2, 1))
        self.assertEqual(counts['next_expiry_epoch'], 2000000000)

    def test_claim_returns_complete_saved_row_without_followup_reads(self):
        inv = self.inventory()
        row_id = self.add('email_butler', 'claim@example.test', custom={'item': '保留'})
        with query_count() as queries:
            row = inv.claim('email_butler', acquisition_id='narrow')
        self.assertEqual(queries.count, 8)
        self.assertEqual(row, email_inventory_fixtures.snapshot_mailbox('email_butler', row_id))
        self.assertEqual(row['local_inbox_profile_id'], row['inbox_profile_id'])
        self.assertEqual(row['custom'], {'item': '保留'})
        self.assertEqual(row['local_acquisition_id'], 'narrow')

    def test_batch_claim_keeps_legacy_claim_and_job_anti_joins(self):
        inv = self.inventory()
        for name in ('old-claim', 'old-job', 'fresh'):
            self.add('generic_api', name + '@example.test')
        other_records.create_registration_batch_email_claim({
            'batch_id': 'legacy', 'claim_key': 'historical', 'email': 'OLD-CLAIM@example.test',
            'claimed_at': '2025-01-01T00:00:00',
        })
        other_records.create_registration_job({
            'job_uuid': 'different-identity', 'batch_id': 'legacy',
            'status': 'failed', 'email': 'OLD-JOB@example.test',
        })
        self.assertEqual(inv.claim('generic_api', batch_id='legacy')['email'], 'fresh@example.test')
        self.assertIsNone(inv.claim('generic_api', batch_id='legacy'))
        self.assertEqual(inv.claim('generic_api', batch_id='next')['email'], 'old-claim@example.test')

    def test_claim_rechecks_concurrent_registration_after_lock_and_skips_held_row(self):
        inv = self.inventory()
        address = 'already-used@example.test'
        self.add('generic_api', address)
        self.add('generic_api', 'available@example.test')
        account_ready, commit, waiting = Event(), Event(), Event()
        with ThreadPoolExecutor(2) as pool:
            writer = pool.submit(commit_account_under_address_lock, address, account_ready, commit, self.assertTrue)
            try:
                self.assertTrue(account_ready.wait(5))
                with observed_delete_lock(address, waiting):
                    blocked = pool.submit(inv.claim, 'generic_api')
                    self.assertTrue(waiting.wait(5))
                    self.assertEqual(inv.claim('generic_api')['email'], 'available@example.test')
            finally:
                commit.set()
            writer.result(timeout=5)
            self.assertIsNone(blocked.result(timeout=5))
        self.assertEqual(email_queries.count_local_email_claims(), 1)

    def test_five_source_counts_and_claims_use_only_local_rows(self):
        inv = self.inventory()
        for index, source in enumerate(inv.TABLES):
            self.add(source, f'local-{index}@example.test')
        with patch('requests.request', side_effect=AssertionError('禁止远端发号或统计')):
            self.assertEqual(inv.summary()['available'], 5)
            for source in inv.TABLES:
                row = inv.claim(source, owner_kind='test', owner_id=source, acquisition_id='claim:' + source)
                self.assertEqual(row['status'], 'used')
                self.assertEqual(inv.summary(source)['available'], 0)
            self.assertEqual(inv.summary()['used'], 5)


    def test_availability_uses_read_only_exists_and_matches_eligibility(self):
        inv = self.inventory()
        self.add('generic_api', 'available@example.test')
        self.add('generic_api', 'invalid@example.test', email_invalid=True)

        with patch.object(inv, 'summary', side_effect=AssertionError('资格查询不能读取汇总计数')):
            self.assertTrue(inv.availability('generic_api'))
            self.assertEqual(
                inv.availability(),
                {source: source == 'generic_api' for source in inv.TABLES},
            )

        email_inventory_fixtures.update_mailbox(
            'generic_api',
            1,
            {'status': 'disabled'},
        )
        self.assertFalse(inv.availability('generic_api'))


    def test_fixed_butler_inventory_without_confirmed_handoff_is_not_new_supply(self):
        inv = self.inventory()
        for source in ['email_butler', 'icloud_hide']:
            with self.subTest(source=source):
                row_id = self.add(source, source + '@icloud.com')
                email_inventory_fixtures.update_mailbox(source, row_id, {'butler_handoff': {}})
                self.assertEqual(inv.summary(source)['available'], 0)
                self.assertIsNone(inv.claim(source, owner_kind='test', owner_id=source, acquisition_id='no-handoff:' + source))


    def test_handoff_gate_preserves_existing_claim_restore(self):
        inv = self.inventory()
        row_id = self.add('email_butler', 'existing@icloud.com')
        original = inv.claim('email_butler', owner_kind='test', owner_id='existing', acquisition_id='existing')
        email_inventory_fixtures.update_mailbox('email_butler', row_id, {'butler_handoff': {}})
        resumed = inv.claim('email_butler', owner_kind='test', owner_id='existing', acquisition_id='existing')
        self.assertEqual(resumed['id'], original['id'])
        self.assertEqual(email_queries.count_local_email_claims(), 1)


    def test_fixed_imap_inventory_does_not_require_butler_handoff(self):
        inv = self.inventory()
        profile_id = other_records.create_email_inbox_profile( {
            'inbox_key': 'imap-fixture', 'connector': 'forward_imap', 'state': 'active', 'revision': 1,
            'credential_ref': 'LOCAL_TEST_BUTLER_SECRET',
            'inbox_locator': {'server': 'imap.example.test', 'email': 'final@example.test'},
        })
        self.add('icloud_hide', 'fixed-imap@icloud.com', butler_handoff={},
                 derivation_policy={'inbox_profile_id': profile_id})
        self.assertEqual(inv.summary('icloud_hide')['available'], 1)
        self.assertIsNotNone(inv.claim('icloud_hide', owner_kind='test', owner_id='imap', acquisition_id='imap'))


    def test_profile_reference_rejects_malformed_noncanonical_and_overflow_values(self):
        inv = self.inventory()
        for source in ['email_butler', 'icloud_hide']:
            row_id = self.add(source, source + '-profile@icloud.com')
            row = email_inventory_fixtures.snapshot_mailbox(source, row_id)
            profile_id = row['inbox_profile_id'] if source == 'email_butler' else row['derivation_policy']['inbox_profile_id']
            invalid = [None, '', 0, -1, '0' + str(profile_id), '+' + str(profile_id), str(profile_id) + '.0',
                       ' ' + str(profile_id), True, [], {}, 9223372036854775808, 10 ** 100]
            for reference in invalid:
                with self.subTest(source=source, reference=reference):
                    changes = ({'inbox_profile_id': reference} if source == 'email_butler'
                               else {'derivation_policy': {'inbox_profile_id': reference}})
                    email_inventory_fixtures.update_mailbox(source, row_id, changes)
                    self.assertEqual(inv.summary(source)['available'], 0)
                    self.assertIsNone(inv.claim(source, owner_kind='test', owner_id=source,
                                               acquisition_id='malformed:' + source))
            changes = ({'inbox_profile_id': str(profile_id)} if source == 'email_butler'
                       else {'derivation_policy': {'inbox_profile_id': str(profile_id)}})
            email_inventory_fixtures.update_mailbox(source, row_id, changes)
            self.assertEqual(inv.summary(source)['available'], 1)
            self.assertIsNotNone(inv.claim(source, owner_kind='test', owner_id=source,
                                          acquisition_id='canonical:' + source))


    def test_capacity_and_claim_exclude_registered_invalid_inactive_and_old_remote_claims(self):
        inv = self.inventory()
        self.add('icloud_hide', 'good@example.test')
        self.add('icloud_hide', 'invalid@example.test', email_invalid=True)
        self.add('icloud_hide', 'inactive@example.test', remote_active=False)
        self.add('icloud_hide', 'registered@example.test')
        other_records.create_account( {'email': 'registered@example.test'})
        self.add('icloud_hide', 'remote@example.test')
        other_records.create_butler_claim_intent( {
            'acquisition_id': 'old', 'owner_kind': 'test', 'owner_id': 'old', 'status': 'claimed',
            'api_base': 'https://example.test/v1', 'credential_ref': 'TEST_SECRET',
            'address_norm': 'remote@example.test', 'mailbox': {'email': 'remote@example.test'},
        })
        self.assertEqual(inv.summary('icloud_hide')['available'], 1)
        self.assertEqual(inv.claim('icloud_hide')['email'], 'good@example.test')
        self.assertIsNone(inv.claim('icloud_hide'))


    def test_same_intent_is_durable_and_cannot_change_owner_or_source(self):
        inv = self.inventory()
        self.add('icloud_hide', 'same@example.test')
        self.add('icloud_hide', 'next@example.test')
        first = inv.claim('icloud_hide', owner_kind='registration_root', owner_id=17, acquisition_id='intent')
        second = inv.claim('icloud_hide', owner_kind='registration_root', owner_id='17', acquisition_id='intent')
        self.assertEqual(first['id'], second['id'])
        self.assertEqual(inv.summary('icloud_hide')['available'], 1)
        for source, owner in [('outlook', '17'), ('icloud_hide', '18')]:
            with self.subTest(source=source, owner=owner), self.assertRaisesRegex(RuntimeError, 'identity_conflict'):
                inv.claim(source, owner_kind='registration_root', owner_id=owner, acquisition_id='intent')


    def test_simultaneous_claims_have_one_identity_and_no_duplicate_address(self):
        inv = self.inventory()
        self.add('icloud_hide', 'concurrent@example.test')
        with ThreadPoolExecutor(8) as pool:
            rows = list(pool.map(lambda _: inv.claim('icloud_hide', owner_kind='test', owner_id='one', acquisition_id='single'), range(8)))
        self.assertEqual(len({row['id'] for row in rows}), 1)
        self.assertEqual(email_queries.count_local_email_claims(), 1)


    def test_cross_source_duplicate_can_be_claimed_only_once(self):
        inv = self.inventory()
        self.add('icloud_hide', 'duplicate@example.test')
        self.add('email_butler', 'duplicate@example.test')
        with ThreadPoolExecutor(2) as pool:
            rows = list(pool.map(inv.claim, ['icloud_hide', 'email_butler']))
        self.assertEqual(sum(row is not None for row in rows), 1)
        self.assertEqual(inv.summary()['available'], 0)


    def test_later_source_occupied_row_blocks_earlier_available_duplicate(self):
        inv = self.inventory()
        self.add('outlook', 'already-used@example.test')
        self.add('email_butler', 'already-used@example.test', status='used')
        self.assertEqual(inv.summary()['available'], 0)
        self.assertIsNone(inv.claim('outlook'))


    def test_butler_rows_without_fixed_exact_route_are_not_available_or_claimable(self):
        inv = self.inventory()
        other_records.create_butler_mailbox( {'email': 'missing@icloud.com', 'status': 'available'})
        self.assertEqual(inv.summary('email_butler')['available'], 0)
        self.assertIsNone(inv.claim('email_butler'))


    def test_hme_without_fixed_profile_cannot_be_claimed_or_repin_global_after_failure(self):
        from core.email.email_butler import bridge as bridge, client as butler
        inv = self.inventory()
        self.add('icloud_hide', 'unfixed@icloud.com', derivation_policy={})
        with patch.object(butler, '_persist_hme_context', side_effect=AssertionError('不能领取后固定当前global')):
            self.assertEqual(inv.summary('icloud_hide')['available'], 0)
            with self.assertRaisesRegex(RuntimeError, 'inventory_empty'):
                bridge.pick_account(owner_kind='test', owner_id='one', acquisition_id='unfixed')
        self.assertEqual(email_queries.count_local_email_claims(), 0)
