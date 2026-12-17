"""受管认领复用原锁内事实，减少指令而保留 Task、Run 与账号链结果。"""
from core.operations import task_gateway
from core.storage.operations import store
from core.storage.operations.permits import ClaimUnavailable
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import managed_claim_fast as facts


class ManagedClaimFastTests(SettlementClaimReadinessCase):
    def test_round_table_lock_keeps_fused_claim_closed(self):
        batch, (run,) = facts.prepare(self.account_ids[:1])
        self.assertEqual("not_claimable", facts.claim_with_round_table_locked(run["id"]))
        self.assertEqual("queued", store.get_run(run["id"])["status"])
        self.assertEqual([False], facts.chain_facts(batch)["started"])

    def test_missing_batch_control_cannot_fall_back_to_unmanaged_claim(self):
        batch, (run,) = facts.prepare(self.account_ids[:1])
        self.assertEqual("not_found", facts.claim_without_control(batch, run["id"]))
        self.assertEqual("queued", store.get_run(run["id"])["status"])

    def test_managed_claim_uses_bounded_statements_and_keeps_result_and_chain(self):
        batch, (run,) = facts.prepare(self.account_ids[:1])
        before = facts.chain_facts(batch)
        facts.ready_cursor()
        with facts.count_statements() as observed:
            admitted = task_gateway.admit_operation_run(run)
        self.assertTrue(admitted, admitted.blocked_by)
        try:
            self.assertLessEqual(observed["statements"], 22, observed)
            claimed = admitted.context.claimed_run
            self.assertEqual("running", claimed["status"])
            task = store.get_task(claimed["task_id"])
            for key in ("task_type", "trigger", "parent_task_id", "task_uuid"):
                self.assertEqual(task[key], claimed[key])
            chain = facts.chain_facts(batch)
            self.assertEqual(["started"], chain["states"])
            self.assertEqual([True], chain["started"])
            self.assertEqual([False], chain["closed"])
            self.assertEqual(before["revisions"][0] + 1, chain["revisions"][0])
            self.assertEqual(before["events"] + 1, chain["events"])
            writes = facts.write_facts(batch, run["id"])
            self.assertEqual(1, writes["events"])
            self.assertEqual("running", writes["task"]["status"])
        finally:
            task_gateway.rollback_admission(admitted.context, reason="managed_claim_test_complete")
            self.fixture.wait_for_execution_released(admitted.context)

    def test_managed_deactivated_account_keeps_settling_boundary(self):
        batch, (run,) = facts.prepare(self.account_ids[:1])
        from tests.storage_support import bulk_record_facts
        bulk_record_facts.update_account(self.account_ids[0], {"account_status": "deactivated"})
        claimed = facts.claim_in_rollback(run["id"])
        self.assertEqual("settling", claimed["status"])
        self.assertTrue(claimed["_deactivated_before_execution"])
        self.assertEqual("queued", store.get_run(run["id"])["status"])

    def test_busy_lease_prevents_all_dependent_writes(self):
        batch, (run,) = facts.prepare(self.account_ids[:1])
        facts.occupy_account(run)
        before = facts.write_facts(batch, run["id"])
        with self.assertRaisesRegex(ClaimUnavailable, "^account_busy$"):
            facts.claim_in_rollback(run["id"])
        self.assertEqual(before, facts.write_facts(batch, run["id"]))

    def test_missing_task_or_target_write_rolls_back_all_five_facts(self):
        for index, table in enumerate(("operation_tasks", "operation_events", "operation_batch_target_rounds")):
            with self.subTest(table=table):
                batch, (run,) = facts.prepare(self.account_ids[index:index + 1])
                before = facts.write_facts(batch, run["id"])
                with facts.prevent_claim_write(table), self.assertRaisesRegex(RuntimeError, "依赖写入缺少"):
                    facts.claim_in_rollback(run["id"])
                self.assertEqual(before, facts.write_facts(batch, run["id"]))

    def test_special_admission_state_uses_original_chain_priority(self):
        batch, (run,) = facts.prepare(self.account_ids[:1])
        facts.set_admission_state(batch, "cancelled")
        claimed = facts.claim_in_rollback(run["id"])
        self.assertEqual("running", claimed["status"])

    def test_existing_outbox_key_keeps_original_conflict_tolerance(self):
        batch, (run,) = facts.prepare(self.account_ids[:1])
        facts.seed_next_outbox(batch)
        claimed = facts.claim_in_rollback(run["id"])
        self.assertEqual("running", claimed["status"])
