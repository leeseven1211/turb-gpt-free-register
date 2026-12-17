"""真实两项集合终态、精确重放、锁忙回滚和未知提交。"""
from time import monotonic
from unittest.mock import patch

from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import managed_terminal_batch as batch
from tests.storage_support import managed_terminal_write as storage, managed_claim_fast
from tests.storage_support.managed_admission import lost_commit_ack


class ManagedTerminalBatchTests(RecoveryPostgresFixture):
    def prepare(self, count=2):
        from tests.operations.test_managed_terminal_write import ManagedTerminalWriteTests
        return ManagedTerminalWriteTests.prepare(self, count)

    def test_two_items_share_terminal_receipt_and_chain_transactions(self):
        prepared = self.prepare()
        with batch.count_queries() as measured, patch.object(settlements, 'submit_intent',
                side_effect=AssertionError('集合入口不能逐项调用旧结算')):
            results = batch.submit([intent for _, intent in prepared], self.domain)
        self.assertLessEqual(measured['logical'], 19)
        acknowledgements = [row['receipt'] for row in results]
        self.assertEqual(1, len({row['committed_at'] for row in acknowledgements}))
        for (ticket, intent), ack in zip(prepared, acknowledgements):
            facts = storage.facts(ticket)
            self.assertEqual('success', facts['run']['status'])
            self.assertEqual((0, 1, 1), (facts['leases'], facts['receipts'], len(facts['events'])))
            self.assertEqual(facts['events'][0]['event_uuid'], ack['transition_event_uuid'])
            self.assertEqual(0, ack['blocking_count_hint'])
            replay = settlements.submit_intent(intent, domain=self.domain)
            self.assertEqual(ack['actual_result'], replay['actual_result'])
        chain = managed_claim_fast.chain_facts(self.batch)
        self.assertEqual(['closed', 'closed'], chain['states'])

    def test_existing_and_new_receipts_keep_input_order_without_reexecution(self):
        prepared = self.prepare()
        original = settlements.submit_intent(prepared[0][1], domain=self.domain)
        results = batch.submit([intent for _, intent in prepared], self.domain)
        self.assertEqual({key: value for key, value in original.items() if key != 'blocking_count_hint'},
                         results[0]['receipt'])
        self.assertEqual(prepared[1][0]['run_id'], results[1]['receipt']['id'])
        for ticket, _ in prepared:
            self.assertEqual(1, storage.facts(ticket)['receipts'])
            self.assertEqual(1, len(storage.facts(ticket)['events']))

    def test_every_required_sink_failure_rolls_back_all_accounts(self):
        for table in ('operation_runs', 'operation_tasks', 'operation_events', 'account_operation_leases',
                      'operation_batch_target_rounds', 'operation_projection_outbox',
                      'operation_settlement_receipts', 'operation_settlement_cleanup'):
            with self.subTest(table=table):
                prepared = self.prepare()
                before = [storage.facts(ticket) for ticket, _ in prepared]
                chain = managed_claim_fast.chain_facts(self.batch)
                with batch.suppress_sink(table), self.assertRaises(RuntimeError):
                    batch.submit([intent for _, intent in prepared], self.domain)
                self.assertEqual(before, [storage.facts(ticket) for ticket, _ in prepared])
                self.assertEqual(chain, managed_claim_fast.chain_facts(self.batch))

    def test_locked_target_resource_or_lease_rolls_back_partial_locks_before_fallback(self):
        for kind in ('target', 'resource', 'lease'):
            with self.subTest(kind=kind):
                prepared = self.prepare()
                ticket = prepared[0][0]
                if kind == 'resource':
                    store.register_resource(ticket['run_id'], resource_type='proxy_lease', provider='synthetic',
                        external_id='busy-resource', detail={'execution_id': ticket['execution_id']})
                before = [storage.facts(ticket) for ticket, _ in prepared]
                with batch.hold_row(ticket, kind):
                    began = monotonic()
                    result = batch.submit([intent for _, intent in prepared], self.domain)
                    self.assertLess(monotonic() - began, 1)
                    self.assertEqual(({'fallback': True}, {'fallback': True}), result)
                    self.assertTrue(batch.permits_unlocked([ticket for ticket, _ in prepared]))
                self.assertEqual(before, [storage.facts(ticket) for ticket, _ in prepared])

    def test_commit_or_rollback_with_lost_ack_keeps_exact_same_intent_recoverable(self):
        for committed in (False, True):
            with self.subTest(committed=committed):
                prepared = self.prepare()
                with lost_commit_ack(committed=committed), self.assertRaisesRegex(RuntimeError, '提交回执丢失') as caught:
                    batch.submit([intent for _, intent in prepared], self.domain)
                self.assertTrue(caught.exception.commit_uncertain)
                self.assertEqual([int(committed)] * 2,
                    [storage.facts(ticket)['receipts'] for ticket, _ in prepared])
                result = batch.submit([intent for _, intent in prepared], self.domain)
                self.assertTrue(all('receipt' in row for row in result))
                for ticket, _ in prepared:
                    facts = storage.facts(ticket)
                    self.assertEqual((0, 1, 1), (facts['leases'], facts['receipts'], len(facts['events'])))

    def test_eight_items_still_use_one_set_of_fixed_queries(self):
        prepared = self.prepare(8)
        with batch.count_queries() as measured:
            result = batch.submit([intent for _, intent in prepared], self.domain)
        self.assertEqual(8, len(result))
        self.assertTrue(all('receipt' in row for row in result))
        self.assertLessEqual(measured['logical'], 19)

    def test_one_existing_conflict_returns_only_that_account_to_scalar(self):
        from core.operations.settlement_contracts import seal_intent
        prepared = self.prepare()
        original = settlements.submit_intent(prepared[0][1], domain=self.domain)
        conflict = seal_intent(kind='terminal', origin=prepared[0][1].origin,
                               payload={'status': 'success', 'result_summary': {'different': True}})
        result = batch.submit([conflict, prepared[1][1]], self.domain)
        self.assertEqual({'fallback': True}, result[0])
        self.assertEqual(prepared[1][0]['run_id'], result[1]['receipt']['id'])
        self.assertEqual(original['transition_id'],
                         settlements.submit_intent(prepared[0][1], domain=self.domain)['transition_id'])

    def test_unsealed_input_does_not_prevent_healthy_account_from_settling(self):
        prepared = self.prepare(1)
        result = batch.submit([object(), prepared[0][1]], self.domain)
        self.assertEqual({'fallback': True}, result[0])
        self.assertEqual(prepared[0][0]['run_id'], result[1]['receipt']['id'])

    def test_resource_inserted_by_terminal_trigger_forces_write_rollback(self):
        from core.operations.settlement_contracts import OperationSettlementPending
        prepared = self.prepare()
        with batch.insert_resource_from_terminal_trigger(prepared[0][0]), self.assertRaises(OperationSettlementPending):
            batch.submit([intent for _, intent in prepared], self.domain)
        for ticket, _ in prepared:
            facts = storage.facts(ticket)
            self.assertEqual(('running', 1, 0), (facts['run']['status'], facts['leases'], facts['receipts']))
            self.assertEqual([], facts['resources'])
        result = batch.submit([intent for _, intent in prepared], self.domain)
        self.assertEqual([0, 0], [row['receipt']['blocking_count_hint'] for row in result])

    def test_same_intent_committed_after_initial_read_uses_fresh_receipt_before_lease_rejection(self):
        prepared = self.prepare()
        with batch.commit_same_intent_before_group_lock(prepared[0][1], self.domain) as evidence:
            result = batch.submit([intent for _, intent in prepared], self.domain)
        self.assertTrue(evidence['initial_empty'])
        self.assertTrue(evidence['fresh_saw_receipt'])
        self.assertEqual(2, evidence['reads'])
        self.assertEqual(({'fallback': True}, {'fallback': True}), result)
        self.assertTrue(batch.permits_unlocked([ticket for ticket, _ in prepared]))
        first = storage.facts(prepared[0][0])
        second = storage.facts(prepared[1][0])
        self.assertEqual(('success', 0, 1), (first['run']['status'], first['leases'], first['receipts']))
        self.assertEqual(('running', 1, 0), (second['run']['status'], second['leases'], second['receipts']))
        replayed = [settlements.submit_intent(intent, domain=self.domain) for _, intent in prepared]
        self.assertEqual(evidence['scalar_receipt']['actual_result'], replayed[0]['actual_result'])
        for ticket, _ in prepared:
            facts = storage.facts(ticket)
            self.assertEqual((1, 1), (facts['receipts'], len(facts['events'])))

    def test_busy_second_lease_is_counted_and_cannot_be_hidden_by_skip_locked(self):
        prepared = self.prepare()
        with batch.hold_second_lease(prepared[0][0]):
            before = [storage.facts(ticket) for ticket, _ in prepared]
            self.assertEqual(2, before[0]['leases'])
            began = monotonic()
            result = batch.submit([intent for _, intent in prepared], self.domain)
            self.assertLess(monotonic() - began, 1)
            self.assertEqual(({'fallback': True}, {'fallback': True}), result)
            self.assertTrue(batch.permits_unlocked([ticket for ticket, _ in prepared]))
            self.assertEqual(before, [storage.facts(ticket) for ticket, _ in prepared])
        result = batch.submit([intent for _, intent in prepared], self.domain)
        self.assertTrue(all('receipt' in row for row in result))
