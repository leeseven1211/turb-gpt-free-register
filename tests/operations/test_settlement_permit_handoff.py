"""真实数据库验证持久移交与精确许可归还在一笔事务完成。"""
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from time import monotonic
from unittest.mock import patch

from core.operations import permit_handoff
from core.operations.settlement_contracts import OperationSettlementFenced
from core.storage.operations import permits, settlements
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.operations import test_managed_terminal_write as _terminal
from tests.storage_support import settlement_permit_handoff as storage
from tests.storage_support import settlement_release_read_model as fixture


class SettlementPermitHandoffTests(RecoveryPostgresFixture):
    prepare = _terminal.ManagedTerminalWriteTests.prepare

    def ready(self):
        (ticket, intent), = self.prepare()
        acknowledgement = settlements.submit_intent(intent, domain=self.domain)
        self.enterContext(patch.object(permit_handoff, 'actors_ready_for_ticket', return_value=True))
        return ticket, acknowledgement

    def release(self, ticket, **kwargs):
        return permits.release(ticket['permit_id'], ticket['execution_id'], handoff_ticket=ticket,
            schema=self.domain.permit_schema, database_url=self.domain.database_url, **kwargs)

    def test_normal_release_uses_one_checkout_and_exact_ack_replays(self):
        ticket, _ = self.ready()
        with storage.measured() as measured:
            self.assertTrue(self.release(ticket))
        facts = storage.facts(ticket)
        self.assertEqual(1, measured['checkouts'])
        self.assertLessEqual(measured['queries'], 8)
        self.assertEqual('released', facts['permit']['state'])
        self.assertIsNotNone(facts['permit']['released_at'])
        self.assertEqual(1, len(facts['handoffs']))
        self.assertTrue(self.release(ticket))
        self.assertEqual(facts, storage.facts(ticket))

    def test_blocking_job_and_resource_are_not_bypassed(self):
        for kind in ('cleanup', 'resource'):
            with self.subTest(kind=kind):
                ticket, _ = self.ready()
                if kind == 'cleanup':
                    fixture.cleanup_state(ticket, 'pending', blocking_only=False)
                    from tests.storage_support.settlement_receipt_cleanup import alter_job
                    alter_job(ticket, 'dependency_ready', {'blocks_permit': True})
                else:
                    fixture.resource(ticket, state='acquired')
                self.assertFalse(self.release(ticket))
                facts = storage.facts(ticket)
                self.assertIsNone(facts['permit']['released_at'])
                self.assertEqual(1, len(facts['handoffs']))

    def test_handoff_trigger_blocker_is_seen_by_fresh_final_statement(self):
        ticket, _ = self.ready()
        with storage.altered_sink('handoff_adds_blocker'):
            self.assertFalse(self.release(ticket))
        facts = storage.facts(ticket)
        self.assertIsNone(facts['permit']['released_at'])
        self.assertEqual(1, len(facts['handoffs']))

    def test_suppressed_or_corrupt_required_sink_rolls_back_handoff_and_permit(self):
        for kind in ('handoff_suppressed', 'permit_suppressed', 'handoff_corrupt_owner', 'handoff_changes_permit',
                     'handoff_releases_and_adds_blocker'):
            with self.subTest(kind=kind):
                ticket, _ = self.ready()
                before = storage.facts(ticket)
                with storage.altered_sink(kind), self.assertRaises((RuntimeError, OperationSettlementFenced)):
                    self.release(ticket)
                self.assertEqual(before, storage.facts(ticket))

    def test_ticket_bool_number_confusion_is_rejected_before_released_ack(self):
        ticket, _ = self.ready()
        self.assertTrue(self.release(ticket))
        before = storage.facts(ticket)
        with self.assertRaises(OperationSettlementFenced):
            self.release({**ticket, 'owner': {**ticket['owner'], 'pid': True}})
        self.assertEqual(before, storage.facts(ticket))

    def test_local_authority_or_renewal_busy_keeps_original_permit_active(self):
        ticket, _ = self.ready()
        with patch.object(permit_handoff, 'actors_ready_for_ticket', return_value=False):
            self.assertFalse(self.release(ticket))
        self.assertIsNone(storage.facts(ticket)['permit']['released_at'])
        with patch('core.operations.concurrency.local_renewal_pending', return_value=True):
            self.assertFalse(self.release(ticket))
        self.assertIsNone(storage.facts(ticket)['permit']['released_at'])

    def test_actual_commit_or_rollback_with_lost_ack_is_resolved_by_exact_retry(self):
        for committed in (True, False):
            with self.subTest(committed=committed):
                ticket, _ = self.ready()
                with storage.lost_commit_ack(committed=committed), self.assertRaisesRegex(RuntimeError, '回执丢失'):
                    self.release(ticket)
                self.assertEqual(committed, storage.facts(ticket)['permit']['released_at'] is not None)
                self.assertTrue(self.release(ticket))
                self.assertEqual(1, len(storage.facts(ticket)['handoffs']))

    def test_original_permit_lock_serializes_releases_and_other_permit_proceeds(self):
        first, _ = self.ready()
        second, _ = self.ready()
        entered = Event()

        def release():
            entered.set()
            return self.release(first, deadline=monotonic() + 3)

        with ThreadPoolExecutor(1) as pool:
            with storage.permit_share(first):
                future = pool.submit(release)
                self.assertTrue(entered.wait(1))
                self.assertTrue(self.release(second, deadline=monotonic() + 1))
                self.assertFalse(future.done())
            self.assertTrue(future.result(timeout=2))
