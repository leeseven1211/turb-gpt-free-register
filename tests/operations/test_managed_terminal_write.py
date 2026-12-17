"""受管正常终态复用原事务锁，保留同步回执和精确 lease 围栏。"""
from contextlib import nullcontext
from unittest.mock import patch
from uuid import uuid4
from core.operations.settlement_contracts import seal_intent
from core.storage.operations import runtime, settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import bulk_record_facts, managed_claim_fast
from tests.storage_support import managed_terminal_write as storage


class ManagedTerminalWriteTests(RecoveryPostgresFixture):
    def prepare(self, count=1):
        prefix = uuid4().hex
        accounts = bulk_record_facts.seed_accounts([
            {'email': f'managed-terminal-{prefix}-{index}@example.test'} for index in range(count)])
        batch, runs = managed_claim_fast.prepare(accounts)
        self.batch = batch
        prepared = []
        for run in runs:
            ticket = self._admit_account_task({'run': run, 'task_type': 'plan_check'})['settlement_ticket']
            token = store.acquire_account_lease(account_id=run['account_id'], run_id=run['id'])
            self.assertTrue(token)
            origin = {**ticket, 'lease_token': token, 'lease_requirement': 'final'}
            intent = seal_intent(kind='terminal', origin=origin,
                                 payload={'status': 'success', 'result_summary': {'sample': 'terminal'}})
            prepared.append((ticket, intent))
        return prepared

    def test_two_runs_use_locked_terminal_chain_and_publish_exact_receipts(self):
        prepared = self.prepare(2)
        with patch.object(runtime, 'finish_run', side_effect=AssertionError('不应重复进入公共终态入口')):
            acknowledgements = [settlements.submit_intent(intent, domain=self.domain) for _, intent in prepared]
        for (ticket, intent), ack in zip(prepared, acknowledgements):
            facts = storage.facts(ticket)
            self.assertEqual(('success', 'completed'), (facts['task']['status'], facts['task']['target_status']))
            self.assertEqual('success', facts['run']['status'])
            self.assertEqual((0, 1, 1), (facts['leases'], facts['receipts'], len(facts['events'])))
            self.assertEqual(ack['transition_event_id'], facts['events'][0]['id'])
            self.assertEqual(ack['transition_event_uuid'], facts['events'][0]['event_uuid'])
            self.assertEqual('Codex 凭证已确认并保存', facts['events'][0]['message'])
            self.assertEqual(0, ack['blocking_count_hint'])
            self.assertTrue(ack['task_projection_applied'])
            replay = settlements.submit_intent(intent, domain=self.domain)
            self.assertEqual(ack['actual_result'], replay['actual_result'])
            self.assertNotIn('blocking_count_hint', replay)

    def test_run_and_task_data_stay_distinct_and_legacy_stage_context_survives(self):
        (ticket, intent), = self.prepare()
        storage.patch_data(ticket, run={'run_marker': 'original'},
                           task={'remote_intent': {'kind': 'task_only'}, 'task_marker': 'original'})
        event_id = storage.add_legacy_stage_failure(ticket)
        with patch.object(runtime, 'finish_run', side_effect=AssertionError('应复用已锁定的 Run 数据')):
            ack = settlements.submit_intent(intent, domain=self.domain)
        facts = storage.facts(ticket)
        for data in (facts['run']['data'], facts['task']['data'], ack['result_summary']):
            self.assertEqual('plan_check', data['failure_stage'])
            self.assertEqual(str(event_id), data['failure_event_id'])
            self.assertEqual('explicit', data['failure_evidence'])
        self.assertEqual('original', facts['run']['data']['run_marker'])
        self.assertNotIn('remote_intent', facts['run']['data'])
        self.assertEqual({'kind': 'task_only'}, facts['task']['data']['remote_intent'])

    def test_missing_required_sink_rolls_back_run_task_event_lease_and_receipt(self):
        for table in ('operation_runs', 'operation_tasks', 'operation_events', 'account_operation_leases'):
            with self.subTest(table=table):
                (ticket, intent), = self.prepare()
                before, chain = storage.facts(ticket), managed_claim_fast.chain_facts(self.batch)
                with storage.suppress_terminal_write(table), self.assertRaisesRegex(RuntimeError, '依赖写入缺少'):
                    settlements.submit_intent(intent, domain=self.domain)
                self.assertEqual(before, storage.facts(ticket))
                self.assertEqual(chain, managed_claim_fast.chain_facts(self.batch))

    def test_acquired_resource_keeps_blocking_cleanup_even_if_resource_update_is_suppressed(self):
        for suppressed in (False, True):
            with self.subTest(suppressed=suppressed):
                (ticket, intent), = self.prepare()
                store.register_resource(ticket['run_id'], resource_type='proxy_lease', provider='synthetic',
                    external_id='isolated-terminal-resource', detail={'execution_id': ticket['execution_id']})
                scope = storage.suppress_terminal_write('operation_resources') if suppressed else nullcontext()
                with scope, patch.object(runtime, 'finish_run', side_effect=AssertionError('应使用受管终态')):
                    ack = settlements.submit_intent(intent, domain=self.domain)
                facts = storage.facts(ticket)
                self.assertEqual('acquired' if suppressed else 'reconciliation_required', facts['resources'][0]['state'])
                self.assertEqual(1, ack['blocking_count_hint'])
                self.assertEqual(0, facts['leases'])
                self.assertIn({'action_kind': 'resource_release', 'state': 'pending', 'blocks_permit': True},
                              facts['cleanup'])

    def test_remote_write_keeps_original_attention_required_fallback(self):
        (ticket, intent), = self.prepare()
        storage.patch_data(ticket, run={'remote_intent': {'kind': 'remote_write', 'action': 'token_refresh',
                                                        'receipt_state': 'started'}})
        with patch.object(runtime, 'finish_run', wraps=runtime.finish_run) as original:
            ack = settlements.submit_intent(intent, domain=self.domain)
        original.assert_called_once()
        self.assertEqual('attention_required', ack['status'])
        self.assertEqual('request_unknown', ack['result_summary']['outcome'])

    def test_multiple_same_run_leases_preserve_unrelated_token_after_fallback(self):
        (ticket, intent), = self.prepare()
        storage.add_different_token_lease(ticket)
        self.assertEqual(2, storage.facts(ticket)['leases'])
        with patch.object(runtime, 'finish_run', wraps=runtime.finish_run) as original:
            ack = settlements.submit_intent(intent, domain=self.domain)
        original.assert_called_once()
        self.assertEqual('success', ack['status'])
        facts = storage.facts(ticket)
        self.assertEqual(1, facts['leases'])
        self.assertEqual(['isolated-extra-family'], facts['lease_families'])

    def test_registration_association_keeps_original_parent_reconciliation_fallback(self):
        (ticket, intent), = self.prepare()
        storage.patch_data(ticket, task={'source_job_id': 1073741823})
        with patch.object(runtime, 'finish_run', wraps=runtime.finish_run) as original:
            ack = settlements.submit_intent(intent, domain=self.domain)
        original.assert_called_once()
        self.assertEqual('success', ack['status'])
