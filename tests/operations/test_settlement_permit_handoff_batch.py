"""集合移交归还的真实隔离事务、锁和精确返回证明。"""
from concurrent.futures import ThreadPoolExecutor
from time import monotonic
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from core.operations import permit_handoff
from core.storage.operations import permits, settlements
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.operations import test_managed_terminal_write as terminal
from tests.storage_support import settlement_permit_handoff as scalar_support
from tests.storage_support import settlement_release_read_model as fixtures
from tests.storage_support import release_set_facts as support


class ReleaseSetTests(RecoveryPostgresFixture):
    prepare = terminal.ManagedTerminalWriteTests.prepare

    def requests(self, count):
        requests = []
        for ticket, intent in self.prepare(count):
            receipt = settlements.submit_intent(intent, domain=self.domain)
            requests.append({'request_id': uuid4().hex, 'ticket': ticket, 'reason': '集合归还验证',
                'receipt_fingerprint': {key: receipt[key] for key in
                    ('receipt_id', 'receipt_uuid', 'transition_id', 'request_digest', 'actual_digest')}})
        self.enterContext(patch.object(permit_handoff, 'actors_ready_for_ticket', return_value=True))
        return tuple(requests)

    def release(self, requests):
        return permits.release_handoffs(requests, domain=self.domain, deadline=monotonic() + 5)

    def test_eight_real_releases_share_five_orm_executes_and_one_checkout(self):
        requests = self.requests(8)
        with support.measured() as measured:
            results = self.release(requests)
        self.assertEqual({'orm_executes': 5, 'checkouts': 1}, measured)
        self.assertEqual(['released'] * 8, [result['state'] for result in results])
        self.assertEqual([request['request_id'] for request in requests], [row['request_id'] for row in results])
        facts = support.group_facts(requests)
        self.assertTrue(all(row['released_at'] is not None for row in facts['permits']))
        self.assertEqual(8, len(facts['handoffs']))
        self.assertEqual(results, self.release(requests))

    def test_one_real_blocking_resource_does_not_hold_other_seven_permits(self):
        requests = self.requests(8)
        fixtures.resource(requests[3]['ticket'], state='acquired')
        results = self.release(requests)
        self.assertEqual(['released'] * 3 + ['active'] + ['released'] * 4, [row['state'] for row in results])
        self.assertEqual(1, sum(row['released_at'] is None for row in support.group_facts(requests)['permits']))

    def test_locked_one_is_pending_without_waiting_and_other_seven_finish(self):
        requests = self.requests(8)
        with ThreadPoolExecutor(1) as pool:
            with support.permit_lock(requests[2]):
                results = pool.submit(self.release, requests).result(timeout=2)
        self.assertEqual(['released'] * 2 + ['pending'] + ['released'] * 5, [row['state'] for row in results])
        self.assertEqual(['released'] * 8, [row['state'] for row in self.release(requests)])

    def test_wrong_local_receipt_is_fenced_before_any_handoff_for_that_item(self):
        requests = list(self.requests(2))
        requests[0] = {**requests[0], 'receipt_fingerprint': {
            **requests[0]['receipt_fingerprint'], 'actual_digest': 'wrong-original-ack'}}
        results = self.release(tuple(requests))
        self.assertEqual(['fenced', 'released'], [row['state'] for row in results])
        facts = support.group_facts(tuple(requests))
        self.assertEqual([requests[1]['ticket']['permit_id']], [row['permit_id'] for row in facts['handoffs']])

    def test_missing_sink_or_trigger_corruption_rolls_back_all_selected_writes(self):
        for kind in ('handoff_suppressed', 'permit_suppressed', 'handoff_corrupt_owner',
                     'handoff_changes_permit', 'handoff_releases_and_adds_blocker'):
            with self.subTest(kind=kind):
                requests = self.requests(2)
                before = support.group_facts(requests)
                with scalar_support.altered_sink(kind), self.assertRaises(Exception):
                    self.release(requests)
                self.assertEqual(before, support.group_facts(requests))

    def test_fresh_final_snapshot_sees_handoff_trigger_new_blocking_jobs(self):
        requests = self.requests(2)
        with scalar_support.altered_sink('handoff_adds_blocker'):
            results = self.release(requests)
        self.assertEqual(['active', 'active'], [row['state'] for row in results])
        facts = support.group_facts(requests)
        self.assertTrue(all(row['released_at'] is None for row in facts['permits']))
        self.assertEqual(2, len(facts['handoffs']))

    def test_actual_commit_or_rollback_lost_ack_keeps_aligned_exact_retry(self):
        for committed in (True, False):
            with self.subTest(committed=committed):
                requests = self.requests(8)
                with scalar_support.lost_commit_ack(committed=committed), self.assertRaisesRegex(RuntimeError, '回执丢失'):
                    self.release(requests)
                facts = support.group_facts(requests)
                self.assertTrue(all((row['released_at'] is not None) == committed for row in facts['permits']))
                self.assertEqual(['released'] * 8, [row['state'] for row in self.release(requests)])

    def test_released_ack_still_rejects_bool_number_ticket_alias(self):
        requests = list(self.requests(2))
        self.release(tuple(requests))
        requests[0] = {**requests[0], 'ticket': {**requests[0]['ticket'],
            'owner': {**requests[0]['ticket']['owner'], 'pid': True}}}
        results = self.release(tuple(requests))
        self.assertEqual(['fenced', 'released'], [row['state'] for row in results])

    def test_released_ack_still_requires_exact_original_receipt_fingerprint(self):
        requests = list(self.requests(2))
        self.release(tuple(requests))
        requests[0] = {**requests[0], 'receipt_fingerprint': {
            **requests[0]['receipt_fingerprint'], 'actual_digest': 'wrong-original-ack'}}
        results = self.release(tuple(requests))
        self.assertEqual(['fenced', 'released'], [row['state'] for row in results])

    def test_released_ack_with_local_original_unconfirmed_remains_pending(self):
        requests = self.requests(2)
        self.release(requests)
        with patch.object(permit_handoff, 'actors_ready_for_ticket', return_value=False):
            results = self.release(requests)
        self.assertEqual(['pending', 'pending'], [row['state'] for row in results])

    def test_finite_shape_domain_deadline_and_duplicate_identities_fail_before_connect(self):
        requests = self.requests(2)
        with patch.object(permits.postgres, 'connect', side_effect=AssertionError('无效请求不能借连接')):
            for invalid in ((), requests * 5, list(requests), (dict(requests[0], callback=object()),)):
                with self.subTest(shape=type(invalid).__name__), self.assertRaises(ValueError):
                    self.release(invalid)
            for field in ('request_id', 'permit_id', 'execution_id', 'ticket_id', 'run_id', 'run_uuid', 'receipt_id'):
                first, second = requests
                if field == 'request_id':
                    second = {**second, field: first[field]}
                elif field == 'receipt_id':
                    second = {**second, 'receipt_fingerprint': {**second['receipt_fingerprint'],
                        field: first['receipt_fingerprint'][field]}}
                else:
                    ticket = {**second['ticket'], field: first['ticket'][field]}
                    if field == 'run_id':
                        ticket['execution_key'] = first['ticket']['execution_key']
                    second = {**second, 'ticket': ticket}
                with self.subTest(duplicate=field), self.assertRaises(ValueError):
                    self.release((first, second))
            for deadline in (True, float('nan'), float('inf'), 'deadline'):
                with self.subTest(deadline=type(deadline).__name__), self.assertRaises(ValueError):
                    permits.release_handoffs(requests, domain=self.domain, deadline=deadline)
            with self.assertRaises(ValueError):
                permits.release_handoffs(requests, domain=SimpleNamespace(), deadline=monotonic() + 1)

    def test_handoff_of_healthy_member_cannot_change_early_active_member(self):
        requests = self.requests(2)
        before = support.group_facts(requests)
        victim_id = requests[0]['ticket']['permit_id']
        original = permit_handoff.actors_ready_for_ticket

        def actors(ticket, **kwargs):
            return ticket['permit_id'] != victim_id and original(ticket, **kwargs)

        with patch.object(permit_handoff, 'actors_ready_for_ticket', actors), \
                support.cross_member_trigger(requests[1], requests[0], phase='handoff'), \
                self.assertRaisesRegex(RuntimeError, '最终许可状态'):
            self.release(requests)
        self.assertEqual(before, support.group_facts(requests))

    def test_permit_update_of_member_cannot_change_another_returned_result(self):
        requests = self.requests(2)
        # 新触发器改别项 release_reason，SQL5 必须在全部 UPDATE 副作用后读回。
        before = support.group_facts(requests)
        with support.cross_member_trigger(requests[1], requests[0], phase='permit'), self.assertRaises(RuntimeError):
            self.release(requests)
        self.assertEqual(before, support.group_facts(requests))
