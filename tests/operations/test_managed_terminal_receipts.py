"""正常受管终态的集合回执保留 canonical、首条义务、整组回滚与重放。"""
from copy import deepcopy
from datetime import datetime, timezone
import unittest
from uuid import uuid4

from core.operations.settlement_contracts import seal_intent
from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.operations import test_managed_terminal_write as terminal_fixture
from tests.storage_support import managed_claim_fast, managed_terminal_receipts as storage, managed_terminal_write


class ManagedTerminalReceiptValidationTests(unittest.TestCase):
    def test_json_number_and_boolean_types_are_not_borrowed_as_receipt_identity(self):
        from core.storage.operations import managed_terminal_receipts as writer

        expected = dict(receipt_uuid='receipt', run_id=1, actual_result={'value': 1}, origin={})
        original = {**expected, 'id': 1, 'transition_id': 'transition', 'receipt_version': 1,
                    'committed_at': datetime.now(timezone.utc), '_committed_now': True, '_jobs': []}
        for replacement in (1., True):
            with self.subTest(replacement=type(replacement).__name__):
                actual = deepcopy(original)
                actual['actual_result']['value'] = replacement
                with self.assertRaisesRegex(RuntimeError, '集合回执缺少精确'):
                    writer._validate([expected], {'receipt': []}, [actual])

    def test_receipt_and_job_scalar_types_remain_exact(self):
        from core.storage.operations.managed_terminal_receipts import _same

        self.assertFalse(_same(True, 1))
        self.assertFalse(_same(1., 1))
        self.assertTrue(_same(None, None))


class ManagedTerminalReceiptTests(RecoveryPostgresFixture):
    prepare = terminal_fixture.ManagedTerminalWriteTests.prepare

    def intents(self, prepared, obligations=None):
        return [seal_intent(kind='terminal', origin=intent.origin,
            payload={'status': 'success', 'result_summary': {'numeric': index + .0, 'boolean': bool(index)}},
            obligations=(obligations or {}).get(ticket['run_id'], [])) for index, (ticket, intent) in enumerate(prepared)]

    def released_obligation(self, ticket):
        resource = store.register_resource(ticket['run_id'], resource_type='proxy_lease', provider='synthetic',
            external_id=uuid4().hex, detail={'execution_id': ticket['execution_id']})
        self.assertTrue(store.release_resource(resource['id']))
        return dict(action_kind='resource_release', resource_identity=f"operation-resource:{resource['resource_uuid']}",
            blocks_permit=True, payload=dict(resource_id=resource['id'], resource_uuid=resource['resource_uuid'],
                external_id=resource['external_id'], run_id=ticket['run_id'], execution_id=ticket['execution_id']))

    def test_two_receipts_and_done_resource_jobs_use_one_write_and_exact_acknowledgements(self):
        prepared = self.prepare(2)
        tickets = [ticket for ticket, _ in prepared]
        obligations = {ticket['run_id']: [self.released_obligation(ticket)] for ticket in tickets}
        intents = self.intents(prepared, obligations)
        result = storage.write_group(intents, self.domain)
        self.assertEqual(1, result['writes'])
        facts = storage.receipts_and_jobs(tickets, self.domain)
        self.assertEqual(2, len(facts['receipts']))
        self.assertEqual(6, len(facts['jobs']))
        for ticket, intent, ack in zip(tickets, intents, result['acknowledgements']):
            row = result['written'][ticket['run_id']]
            self.assertEqual(0, row['blocking_count_hint'])
            self.assertEqual(ack['receipt_id'], row['receipt']['id'])
            self.assertEqual(intent.request_digest, ack['request_digest'])
            self.assertIsInstance(ack['result_summary']['numeric'], float)
            self.assertIsInstance(ack['result_summary']['boolean'], bool)
            self.assertNotIn('blocking_count_hint', ack['actual_result'])
            self.assertNotIn('log_file', ack['actual_result'])
            own_jobs = [job for job in facts['jobs'] if job['run_id'] == ticket['run_id']]
            self.assertEqual(['resource_release', 'run_log', 'dependency_ready'],
                             [job['action_kind'] for job in own_jobs])
            log = own_jobs[1]
            self.assertEqual((False, 'pending', 'INFO', 'run.success', '执行结束：success'),
                (log['blocks_permit'], log['state'], log['payload']['level'],
                 log['payload']['event_type'], log['payload']['message']))
            self.assertEqual(ack['transition_event_uuid'], log['resource_identity'])
            self.assertTrue(log['payload']['log_file'])
        for job in facts['jobs']:
            completed = job['action_kind'] == 'resource_release'
            self.assertEqual(('done', 1) if completed else ('pending', 0), (job['state'], job['attempts']))
            self.assertEqual(completed, job['completed_at'] is not None)
            self.assertIsNone(job['claim_token'])
            self.assertIsNone(job['claim_until'])

    def test_eight_candidates_share_one_receipt_cleanup_write(self):
        prepared = self.prepare(8)
        result = storage.write_group(self.intents(prepared), self.domain)
        self.assertEqual((1, 8), (result['writes'], len(result['written'])))
        self.assertTrue(all(row['blocking_count_hint'] == 0 for row in result['written'].values()))

    def test_duplicate_resource_proof_is_rejected_per_intent_without_affecting_other_account(self):
        prepared = self.prepare(2)
        tickets = [ticket for ticket, _ in prepared]
        first, second = [self.released_obligation(ticket) for ticket in tickets]
        wrong = {**first, 'payload': {**first['payload'], 'external_id': 'foreign-first'}}
        intents = self.intents(prepared, {tickets[0]['run_id']: [wrong, first], tickets[1]['run_id']: [second]})
        result = storage.write_group(intents, self.domain)
        self.assertEqual(1, result['written'][tickets[0]['run_id']]['blocking_count_hint'])
        self.assertEqual(0, result['written'][tickets[1]['run_id']]['blocking_count_hint'])
        resources = [job for job in storage.receipts_and_jobs(tickets, self.domain)['jobs']
                     if job['action_kind'] == 'resource_release']
        self.assertEqual(('pending', 'done'), tuple(job['state'] for job in resources))
        self.assertEqual('foreign-first', resources[0]['payload']['external_id'])

    def test_explicit_dependency_wins_over_nonblocking_builtin(self):
        prepared = self.prepare(2)
        ticket = prepared[0][0]
        explicit = dict(action_kind='dependency_ready', resource_identity=ticket['run_uuid'],
                        payload={'marker': 'explicit'}, blocks_permit=True)
        result = storage.write_group(self.intents(prepared, {ticket['run_id']: [explicit]}), self.domain)
        self.assertEqual(1, result['written'][ticket['run_id']]['blocking_count_hint'])
        jobs = [job for job in storage.receipts_and_jobs([ticket], self.domain)['jobs']
                if job['resource_identity'] == ticket['run_uuid']]
        self.assertEqual(1, len(jobs))
        self.assertEqual({'marker': 'explicit'}, jobs[0]['payload'])
        self.assertIs(True, jobs[0]['blocks_permit'])

    def test_missing_receipt_or_cleanup_rolls_back_both_terminal_transitions(self):
        for table in ('operation_settlement_receipts', 'operation_settlement_cleanup'):
            with self.subTest(table=table):
                prepared = self.prepare(2)
                tickets = [ticket for ticket, _ in prepared]
                before = [managed_terminal_write.facts(ticket) for ticket in tickets]
                chain = managed_claim_fast.chain_facts(self.batch)
                with storage.suppress_sink(table, tickets[0]['run_id']), self.assertRaisesRegex(RuntimeError, '集合'):
                    storage.write_group(self.intents(prepared), self.domain)
                self.assertEqual(before, [managed_terminal_write.facts(ticket) for ticket in tickets])
                self.assertEqual(chain, managed_claim_fast.chain_facts(self.batch))

    def test_suppressed_first_duplicate_cannot_publish_later_payload_as_original(self):
        prepared = self.prepare(2)
        ticket = prepared[0][0]
        obligations = [dict(action_kind='run_log', resource_identity='same-original',
                            payload={'marker': marker}, blocks_permit=False) for marker in ('first', 'later')]
        before = [managed_terminal_write.facts(row) for row, _ in prepared]
        with storage.suppress_sink('operation_settlement_cleanup', ticket['run_id'], first_marker='first'):
            with self.assertRaisesRegex(RuntimeError, '集合清理'):
                storage.write_group(self.intents(prepared, {ticket['run_id']: obligations}), self.domain)
        self.assertEqual(before, [managed_terminal_write.facts(row) for row, _ in prepared])

    def test_replay_reads_original_ack_without_rewriting_cleanup_or_hint(self):
        prepared = self.prepare(2)
        tickets = [ticket for ticket, _ in prepared]
        intents = self.intents(prepared)
        result = storage.write_group(intents, self.domain)
        before = storage.receipts_and_jobs(tickets, self.domain)
        for intent, original in zip(intents, result['acknowledgements']):
            replay = settlements.submit_intent(intent, domain=self.domain)
            self.assertEqual(original, replay)
            self.assertNotIn('blocking_count_hint', replay)
        self.assertEqual(before, storage.receipts_and_jobs(tickets, self.domain))
