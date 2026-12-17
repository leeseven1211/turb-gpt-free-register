"""正常终态同步关闭账号链，复用已锁目标并保留精确持久通知。"""
from unittest.mock import patch
from uuid import uuid4

from core.operations.settlement_contracts import seal_intent
from core.storage.operations import bulk, settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import bulk_record_facts, managed_claim_fast
from tests.storage_support import managed_terminal_write as terminal
from tests.storage_support import settlement_bulk_terminal as storage


class SettlementBulkTerminalTests(RecoveryPostgresFixture):
    def prepare(self, count=1):
        prefix = uuid4().hex
        accounts = bulk_record_facts.seed_accounts([
            {'email': f'bulk-terminal-{prefix}-{index}@example.test'} for index in range(count)])
        self.batch, runs = managed_claim_fast.prepare(accounts)
        prepared = []
        for run in runs:
            ticket = self._admit_account_task({'run': run, 'task_type': 'plan_check'})['settlement_ticket']
            token = store.acquire_account_lease(account_id=run['account_id'], run_id=run['id'])
            self.assertTrue(token)
            intent = seal_intent(kind='terminal', origin={**ticket, 'lease_token': token, 'lease_requirement': 'final'},
                                 payload={'status': 'success', 'result_summary': {'sample': 'bulk_terminal'}})
            prepared.append((ticket, intent))
        return prepared

    def test_two_accounts_use_two_statements_and_publish_closed_chains(self):
        prepared = self.prepare(2)
        with patch.object(bulk, 'record_managed_change', side_effect=AssertionError('正常终态不得重复旧钩子')):
            for ticket, intent in prepared:
                with storage.measure_hook() as measured:
                    ack = settlements.submit_intent(intent, domain=self.domain)
                self.assertEqual((1, 2), (measured['calls'], measured['statements']))
                self.assertEqual('success', ack['status'])
                facts = storage.facts(ticket)
                self.assertEqual('closed', facts['target']['chain_state'])
                self.assertTrue(facts['target']['chain_closed_at'])
                self.assertEqual(1, len(facts['events']))
                self.assertEqual(facts['target']['source_revision'], facts['events'][0]['source_revision'])

    def test_required_target_and_outbox_sinks_roll_back_entire_terminal(self):
        for table in ('operation_batch_target_rounds', 'operation_projection_outbox'):
            with self.subTest(table=table):
                (ticket, intent), = self.prepare()
                before = terminal.facts(ticket), storage.facts(ticket)
                with storage.suppress_sink(table), self.assertRaisesRegex(RuntimeError, '受管终态缺少精确'):
                    settlements.submit_intent(intent, domain=self.domain)
                self.assertEqual(before, (terminal.facts(ticket), storage.facts(ticket)))

    def test_historical_run_and_dependency_facts_match_original_hook(self):
        (ticket, _intent), = self.prepare()
        compared = storage.compare_history(ticket)
        self.assertEqual(10, len(compared))
        for case, old, new in compared:
            with self.subTest(case=case):
                self.assertEqual(old, new)

    def test_exact_existing_event_is_accepted_but_wrong_identity_rolls_back(self):
        for wrong in (False, True):
            with self.subTest(wrong=wrong):
                (ticket, intent), = self.prepare()
                storage.seed_next_event(ticket, wrong=wrong)
                before = terminal.facts(ticket), storage.facts(ticket)
                if wrong:
                    with self.assertRaisesRegex(RuntimeError, '受管终态缺少精确批量投影事件'):
                        settlements.submit_intent(intent, domain=self.domain)
                    self.assertEqual(before, (terminal.facts(ticket), storage.facts(ticket)))
                else:
                    ack = settlements.submit_intent(intent, domain=self.domain)
                    self.assertEqual('success', ack['status'])
                    self.assertEqual('closed', storage.facts(ticket)['target']['chain_state'])

    def test_target_lock_waits_and_uses_state_after_other_transaction_rolls_back(self):
        (ticket, intent), = self.prepare()
        before = storage.facts(ticket)['target']['source_revision']
        blocked, ack, after = storage.locked_target_rollback(ticket, intent, self.domain)
        self.assertTrue(blocked)
        self.assertEqual('success', ack['status'])
        self.assertEqual(before + 1, after['target']['source_revision'])
        self.assertEqual('closed', after['target']['chain_state'])

    def test_committed_continuation_keeps_chain_open_after_target_lock_wait(self):
        (ticket, intent), = self.prepare()
        before = storage.facts(ticket)['target']['source_revision']
        blocked, ack, after = storage.locked_target_rollback(ticket, intent, self.domain, commit_child=True)
        self.assertTrue(blocked)
        self.assertEqual('success', ack['status'])
        self.assertEqual(before + 8, after['target']['source_revision'])
        self.assertEqual('started', after['target']['chain_state'])
        self.assertIsNone(after['target']['chain_closed_at'])

    def test_non_native_terminal_shape_keeps_original_hook(self):
        (ticket, intent), = self.prepare()
        terminal.patch_data(ticket, task={'source_job_id': 1073741823})
        with patch.object(bulk, 'record_managed_change', wraps=bulk.record_managed_change) as original:
            ack = settlements.submit_intent(intent, domain=self.domain)
        original.assert_called_once()
        self.assertEqual('success', ack['status'])
