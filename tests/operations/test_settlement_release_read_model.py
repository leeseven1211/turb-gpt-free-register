"""真实 PostgreSQL 核对许可释放读模型的单快照及失败关闭边界。"""
from core.operations.settlement_contracts import OperationSettlementConflict
from core.storage.operations import settlements, store
from tests.operations.support_recovery_postgres import RecoveryPostgresFixture
from tests.storage_support import settlement_release_read_model as facts


class SettlementReleaseReadModelTests(RecoveryPostgresFixture):
    def blocked(self, ticket, *, execution_id=None):
        return settlements.cleanup_blocks_permit(ticket["permit_id"], execution_id or ticket["execution_id"],
                                                 domain=self.domain)

    def test_normal_receipt_uses_one_statement(self):
        ticket = facts.receipt(self.domain)
        with facts.statements() as observed:
            self.assertFalse(self.blocked(ticket))
        self.assertEqual(1, observed["count"])

    def test_missing_ticket_wrong_generation_and_mismatched_receipt_remain_blocking(self):
        ticket = facts.receipt(self.domain)
        self.assertTrue(self.blocked(ticket, execution_id="other-generation"))
        for changes in ({"ticket_id": "other-ticket"}, {"run_uuid": "other-run"}, {"version": 2}):
            with self.subTest(changes=changes):
                facts.metadata(ticket, self.domain, patch_ticket=changes)
                self.assertTrue(self.blocked(ticket))
        facts.metadata(ticket, self.domain, absent=True)
        self.assertTrue(self.blocked(ticket))

    def test_blocking_cleanup_must_be_done_or_superseded(self):
        ticket = facts.receipt(self.domain)
        for state, expected in (("pending", True), ("claimed", True), ("reconciliation_required", True),
                                ("done", False), ("superseded", False)):
            with self.subTest(state=state):
                facts.cleanup_state(ticket, state)
                self.assertEqual(expected, self.blocked(ticket))

    def test_resource_confirmation_keeps_exact_grizzly_exception(self):
        cases = (("proxy_lease", "synthetic", "active", False, True),
                 ("proxy_lease", "synthetic", "released", False, False),
                 ("sms_activation", "grizzly", "completed", True, False),
                 ("sms_activation", "grizzly", "completed", False, True),
                 ("sms_activation", "synthetic", "completed", True, True))
        for kind, provider, state, confirmed, expected in cases:
            with self.subTest(kind=kind, provider=provider, state=state, confirmed=confirmed):
                ticket = facts.receipt(self.domain)
                facts.resource(ticket, kind=kind, provider=provider, state=state, confirmed=confirmed)
                self.assertEqual(expected, self.blocked(ticket))

    def test_string_metadata_keeps_receipt_compatibility(self):
        ticket = facts.receipt(self.domain)
        facts.metadata(ticket, self.domain, as_string=True)
        self.assertFalse(self.blocked(ticket))
        facts.cleanup_state(ticket, "pending")
        self.assertTrue(self.blocked(ticket))

    def test_disposition_still_checks_digest_resources_and_confirmation(self):
        valid, _ = facts.disposition(self.domain)
        self.assertFalse(self.blocked(valid))
        facts.resource(valid)
        self.assertTrue(self.blocked(valid))
        invalid, _ = facts.disposition(self.domain, bad_digest=True)
        self.assertTrue(self.blocked(invalid))
        pending, disposition_id = facts.disposition(self.domain, pending=True)
        self.assertTrue(self.blocked(pending))
        facts.confirmation(pending, disposition_id)
        self.assertFalse(self.blocked(pending))
        corrupt, disposition_id = facts.disposition(self.domain, pending=True)
        facts.confirmation(corrupt, disposition_id, bad_digest=True)
        with self.assertRaises(OperationSettlementConflict):
            self.blocked(corrupt)
