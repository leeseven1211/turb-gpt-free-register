"""真实 PostgreSQL 核对移交与清理快照同事务及最终归还围栏。"""
from unittest.mock import patch

from core.operations import settlement
from core.operations.settlement_contracts import OperationSettlementFenced
from core.storage.operations import permits, settlements
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import settlement_handoff_snapshot as storage
from tests.storage_support import settlement_release_read_model as fixture


class HandoffSnapshotTests(RecoveryPostgresFixture):
    def setUp(self):
        super().setUp()
        self.ticket = fixture.receipt(self.domain)
        # 此合成失主没有本地句柄；原移交权限的真实协调器契约由既有用例覆盖。
        self.enterContext(patch.object(settlement, 'cleanup_handoff_ready', return_value=True))

    def handoff(self, **kwargs):
        return settlements.mark_cleanup_handoff(self.ticket, domain=self.domain, **kwargs)

    def test_new_handoff_and_blocking_snapshot_share_one_connection(self):
        with storage.measured() as measured:
            result = self.handoff(check_blocking=True)
        self.assertEqual({'connections': 1, 'snapshots': 1, 'same_connection': True}, measured)
        self.assertIs(False, result['blocking_cleanup'])
        self.assertTrue(result['callback_exited'])
        self.assertTrue(result['actors_stopped'])
        self.assertEqual(self.ticket['permit_id'], result['permit_id'])
        self.assertEqual(1, len(storage.facts(self.ticket)['handoffs']))
        self.assertIsNone(storage.facts(self.ticket)['released_at'])

    def test_existing_default_return_keeps_original_fields_and_no_extra_snapshot(self):
        with storage.measured() as measured:
            original = self.handoff()
            repeated = self.handoff()
        self.assertEqual(2, measured['connections'])
        self.assertEqual(0, measured['snapshots'])
        self.assertNotIn('blocking_cleanup', original)
        self.assertEqual(original, repeated)
        combined = self.handoff(check_blocking=True)
        self.assertIs(False, combined.pop('blocking_cleanup'))
        self.assertEqual(original, combined)
        self.assertEqual(original, self.handoff())

    def test_real_blocking_job_or_resource_is_not_hidden_by_combined_read(self):
        fixture.cleanup_state(self.ticket, 'pending')
        self.assertIs(True, self.handoff(check_blocking=True)['blocking_cleanup'])
        fixture.cleanup_state(self.ticket, 'done')
        self.assertIs(False, self.handoff(check_blocking=True)['blocking_cleanup'])
        fixture.resource(self.ticket, state='active')
        self.assertIs(True, self.handoff(check_blocking=True)['blocking_cleanup'])
        self.assertIsNone(storage.facts(self.ticket)['released_at'])

    def test_suppressed_handoff_cannot_return_a_successful_snapshot(self):
        before = storage.facts(self.ticket)
        with storage.suppress_handoff(), storage.measured() as measured:
            with self.assertRaises(OperationSettlementFenced):
                self.handoff(check_blocking=True)
        self.assertEqual(0, measured['snapshots'])
        self.assertEqual(before, storage.facts(self.ticket))

    def test_snapshot_failure_rolls_back_the_new_handoff(self):
        before = storage.facts(self.ticket)
        with storage.fail_after_snapshot(), self.assertRaisesRegex(RuntimeError, '模拟快照返回前失败'):
            self.handoff(check_blocking=True)
        self.assertEqual(before, storage.facts(self.ticket))
        self.assertIs(False, self.handoff(check_blocking=True)['blocking_cleanup'])

    def test_combined_snapshot_cannot_replace_release_transaction_proof(self):
        self.assertIs(False, self.handoff(check_blocking=True)['blocking_cleanup'])
        fixture.cleanup_state(self.ticket, 'pending')
        self.assertFalse(permits.release(self.ticket['permit_id'], self.ticket['execution_id'],
                                         settlement_verified=True))
        self.assertIsNone(storage.facts(self.ticket)['released_at'])
        fixture.cleanup_state(self.ticket, 'done')
        self.assertTrue(permits.release(self.ticket['permit_id'], self.ticket['execution_id'],
                                        settlement_verified=True))
