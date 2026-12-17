"""只在重新认领后修正未开工耗时，保留已开工流程和原始回执。"""
import os
from datetime import datetime
from unittest.mock import patch

from core.bulk_operations import adapters
from core.operations import settlement, task_gateway
from core.storage.operations import bulk, settlements, store
from core.storage.operations.bulk_selection_freeze import freeze_account_selection
from tests.operations.settlement_claim_readiness_support import SettlementClaimReadinessCase
from tests.storage_support import bulk_control_snapshots, bulk_lifecycle_facts, bulk_record_facts
from tests.support_pg import drop_schema


class _TimingCase(SettlementClaimReadinessCase):
    def _claim(self, run):
        admitted = task_gateway.admit_operation_run(run)
        self.assertTrue(admitted, admitted.blocked_by)
        return admitted.context

    def _rollback(self, execution, reason):
        task_gateway.rollback_admission(execution, reason=reason)
        self.fixture.wait_for_execution_released(execution)
        queued = store.get_run(execution.claimed_run["id"])
        self.assertEqual("queued", queued["status"])
        self.assertIsNone(queued["execution_id"])
        item = settlement.responsibility(execution)
        receipt = item.receipt["actual_result"]
        self.assertEqual("unstarted_rollback", receipt["defer_subtype"])
        self.assertEqual(execution.claimed_run["started_at"], queued["started_at"])
        self.assertEqual(queued["started_at"], receipt["started_at"])
        return queued, item


class UnstartedRunTimingTests(_TimingCase):
    def test_repeated_unstarted_rollback_restarts_clock_and_replay_preserves_new_claim(self):
        run = self.create_run(0)
        starts = []
        for reason in ("runtime_execution_paused", "executor_submit_failed"):
            previous = self._claim(run)
            run, item = self._rollback(previous, reason)
            starts.append(run["started_at"])

        current = self._claim(run)
        try:
            replay = settlements.submit_intent(item.intent, domain=previous.settlement_domain)
            active = store.get_run(run["id"])
        finally:
            task_gateway.execute_admitted(current, lambda: self.finish(current))
            self.fixture.wait_for_execution_released(current)
        self.assertEqual(item.receipt, replay)
        start = current.claimed_run["started_at"]
        self.assertGreater(starts[1], starts[0])
        self.assertGreater(start, starts[1])
        self.assertEqual(start, active["started_at"])
        terminal = store.get_run(run["id"])
        self.assertEqual("success", terminal["status"])
        self.assertEqual(start, terminal["started_at"])
        elapsed = datetime.fromisoformat(terminal["completed_at"]) - datetime.fromisoformat(start)
        self.assertAlmostEqual(elapsed.total_seconds() * 1000, terminal["duration_ms"], delta=1)

    def _business_defer(self, first):
        def defer():
            handler = task_gateway.OperationHandlerContext(
                first.claimed_run, execution_id=first.execution_id,
            )
            handler.acquire_lease(scope_kind="final")
            return handler.defer(delay_seconds=0, reason="等待子任务", stage="dispatch")

        result = task_gateway.execute_admitted(first, defer)
        self.fixture.wait_for_execution_released(first)
        self.assertEqual("deferred", result["status"])
        return store.get_run(first.claimed_run["id"])

    def test_rollback_after_business_defer_keeps_original_start_even_for_dispatch_stage(self):
        first = self._claim(self.create_run(0))
        queued = self._business_defer(first)
        start = first.claimed_run["started_at"]
        self.assertIsNotNone(start)
        self.assertEqual(start, queued["started_at"])
        queued, _ = self._rollback(self._claim(queued), "execution_scope_entry_failed")
        self.assertEqual(start, queued["started_at"])
        current = self._claim(queued)
        task_gateway.execute_admitted(current, lambda: self.finish(current))
        self.fixture.wait_for_execution_released(current)
        self.assertEqual(start, store.get_run(queued["id"])["started_at"])

    def test_legacy_start_with_later_business_receipt_is_preserved(self):
        original = self._claim(self.create_run(0))
        queued, _ = self._rollback(original, "executor_submit_failed")
        start = queued["started_at"]
        # 模拟旧版在第一次回队后继续沿用原计时起点，再进入真实业务延期。
        with patch("core.storage.operations.runtime_claim._claim_start", return_value=datetime.fromisoformat(start)):
            business = self._claim(queued)
        queued = self._business_defer(business)
        current = self._claim(queued)
        task_gateway.execute_admitted(current, lambda: self.finish(current))
        self.fixture.wait_for_execution_released(current)
        self.assertEqual(start, store.get_run(queued["id"])["started_at"])

    def test_managed_run_rollback_preserves_chain_and_cancel_not_started_boundary(self):
        bulk_lifecycle_facts.reset_bulk_readiness()
        bulk_lifecycle_facts.initialize_bulk_store()
        bulk_record_facts.update_account(self.account_ids[0], {"status": "success", "access_token": "isolated"})
        self.enterContext(patch("core.bulk_operations.catalog.capture_settings", return_value={
            "config_revision": "timing", "effective_settings": {},
        }))
        selection = bulk.create_selection(
            request_key="timing-selection", source={"kind": "ids", "ids": [self.account_ids[0]]},
            operation_key="plan_check", parameters={}, config_revision="timing",
            config_snapshot={"config_snapshot_revision": 1},
        )
        freeze_account_selection(selection["id"])
        batch = bulk.create_batch(
            request_key="timing-batch", selection_id=selection["id"], selection_revision=1,
            operation_key="plan_check", parameters={}, config_revision="timing", max_concurrency=50,
        )
        self.assertEqual(1, bulk.process_batch(batch["id"], adapters.submit_chunk)["submitted"])
        run = bulk_control_snapshots.runs_all()[0]
        execution = self._claim(store.get_run(run["id"]))
        queued, _ = self._rollback(execution, "executor_submit_failed")
        chain = bulk_control_snapshots.batch_target_rounds_batch_id(batch["id"])[0]
        self.assertIsNotNone(chain["chain_started_at"])
        command = bulk.request_control(
            batch["id"], request_key="timing-control", action="cancel_not_started", expected_control_revision=1,
        )
        bulk.settle_control(command["id"])
        self.assertEqual("queued", store.get_run(queued["id"])["status"])


class SplitSchemaRunTimingTests(_TimingCase):
    def setUp(self):
        operation_schema = self.schema + "_operation"
        self.addCleanup(drop_schema, operation_schema)
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": operation_schema}))
        super().setUp()

    def test_split_schema_reclaim_uses_original_permit_and_receipt(self):
        first = self._claim(self.create_run(0))
        queued, _ = self._rollback(first, "executor_submit_failed")
        current = self._claim(queued)
        task_gateway.execute_admitted(current, lambda: self.finish(current))
        self.fixture.wait_for_execution_released(current)
        self.assertNotEqual(current.settlement_domain.operation_schema, current.settlement_domain.permit_schema)
        self.assertGreater(current.claimed_run["started_at"], queued["started_at"])
