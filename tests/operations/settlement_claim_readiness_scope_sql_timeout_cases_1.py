"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import call, patch
from core.operations import concurrency, settlement, task_gateway
from core.storage.operations import settlements, store
from tests.storage_support import settlement_borrowed_scope as probes


class SettlementClaimReadinessTestsPart1:
    def test_scope_sql_timeout_releases_claim_admission_lock(self):
        candidate = self.create_run(1)
        entered = Event()

        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending"):
            with probes.block_resources() as blocker:
                with patch.object(settlement, "_ATTEMPT_SECONDS", .1), \
                        probes.observe_borrowed_tail(entered), \
                        ThreadPoolExecutor(1) as pool:
                    result = pool.submit(task_gateway.admit_operation_run, candidate)
                    try:
                        self.assertTrue(entered.wait(2))
                        with self.assertRaises(concurrency.ConcurrencyStoreUnavailable) as failure:
                            result.result(timeout=1)
                        self.assertIn(getattr(failure.exception.__cause__, "sqlstate", None), {"55P03", "57014"})
                        self.assertIs(probes.admission_lock_available(), True)
                    finally:
                        blocker.release()
                        try:
                            result.result(timeout=2)
                        except concurrency.ConcurrencyStoreUnavailable:
                            pass
        self.assertEqual("queued", store.get_run(candidate["id"])["status"])
        self.assertFalse(concurrency.has_active_execution(f"operation_run:{candidate['id']}"))

    def test_scope_sql_restores_existing_transaction_timeouts(self):
        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending") as execution:
            with probes.borrowed_scope() as probe:
                before = probe.set_scope_timeouts()
                self.assertTrue(probe.isolate_tail(execution, deadline=settlement.time.monotonic() + .1))
                self.assertEqual(before, probe.after_scope_timeouts())

    def test_scope_sql_timeout_preserves_borrowed_transaction(self):
        entered = Event()

        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending") as execution:
            def read_scope():
                with probes.borrowed_scope() as probe:
                    before = probe.set_scope_timeouts()
                    with self.assertRaises(probes.Error) as failure:
                        probe.isolate_tail(execution, deadline=settlement.time.monotonic() + .1, entered=entered)
                    self.assertIn(failure.exception.sqlstate, {"55P03", "57014"})
                    self.assertEqual(before, probe.after_scope_timeouts())

            with probes.block_resources() as blocker:
                with ThreadPoolExecutor(1) as pool:
                    result = pool.submit(read_scope)
                    try:
                        self.assertTrue(entered.wait(2))
                        result.result(timeout=1)
                    finally:
                        blocker.release()

    def test_stale_candidate_account_rolls_back_claimed_run_and_task(self):
        actual = self.create_run(1)
        candidate = {**actual, "account_id": self.account_ids[2]}
        observed = []
        claim_run = store.claim_run

        def record_claim(*args, **kwargs):
            claimed = claim_run(*args, **kwargs)
            observed.append((claimed["status"], claimed["account_id"]))
            return claimed

        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending"):
            with patch.object(store, "claim_run", record_claim):
                rejected = task_gateway.admit_operation_run(candidate)
            try:
                self.assertEqual([("running", actual["account_id"])], observed)
                self.assertEqual(("account_busy",), rejected.blocked_by)
                rolled_back = store.get_run(actual["id"])
                self.assertEqual("queued", rolled_back["status"])
                self.assertEqual(actual.get("execution_id"), rolled_back.get("execution_id"))
                self.assertEqual("queued", store.get_task(actual["task_id"])["status"])
                self.assertFalse(concurrency.has_active_execution(f"operation_run:{actual['id']}"))
            finally:
                if rejected:
                    task_gateway.rollback_admission(rejected.context)
            retried = task_gateway.admit_operation_run(rolled_back)
            self.assertTrue(retried, retried.blocked_by)
            task_gateway.execute_admitted(retried.context, lambda: self.finish(retried.context))
        self.fixture.wait_for_execution_released(retried.context)

    def assert_independent_claim(self, owner, method, counter):
        candidate = self.create_run(1)
        with self.pending_settlement(owner, method, counter):
            detail = self.probe(200)
            self.assertEqual(1, detail["counts"][counter])
            other = task_gateway.admit_operation_run(candidate)
            self.assertTrue(other, other.blocked_by)
            result = task_gateway.execute_admitted(other.context, lambda: self.finish(other.context))
            self.assertEqual("success", (result or {}).get("status"))
            self.assertEqual("success", store.get_run(candidate["id"])["status"])
        self.fixture.wait_for_execution_released(other.context)

    def test_independent_account_claims_while_receipt_is_pending(self):
        self.assert_independent_claim(settlements, "submit_intent", "settlement_pending")

    def test_independent_account_claims_while_resource_handoff_is_pending(self):
        self.assert_independent_claim(settlements, "mark_cleanup_handoff", "resource_pending")

    def test_independent_account_claims_while_permit_release_is_pending(self):
        self.assert_independent_claim(settlement, "_release_execution", "permit_pending")

    def assert_independent_claim_after_requeue(self, transition):
        candidate = self.create_run(1)
        with self.pending_settlement(settlement, "_release_execution", "permit_pending",
                                     transition=transition) as original:
            run = store.get_run(original.claimed_run["id"])
            self.assertEqual("queued", run["status"])
            self.assertIsNone(run["execution_id"])
            self.assertEqual(1, self.probe(200)["counts"]["permit_pending"])
            other = task_gateway.admit_operation_run(candidate)
            self.assertTrue(other, other.blocked_by)
            result = task_gateway.execute_admitted(other.context, lambda: self.finish(other.context))
            self.assertEqual("success", result["status"])
            self.probe(200)
        self.fixture.wait_for_execution_released(other.context)

    def test_independent_account_claims_after_deferred_run_drops_execution_id(self):
        def defer(execution):
            def callback():
                handler = task_gateway.OperationHandlerContext(
                    execution.claimed_run, execution_id=execution.execution_id,
                )
                handler.acquire_lease(scope_kind="final")
                return handler.defer(delay_seconds=30, reason="等待下次调度")

            result = task_gateway.execute_admitted(execution, callback)
            self.assertEqual("deferred", result["status"])

        self.assert_independent_claim_after_requeue(defer)

    def test_independent_account_claims_after_unstarted_rollback_drops_execution_id(self):
        self.assert_independent_claim_after_requeue(task_gateway.rollback_admission)

    def test_remaining_receipt_jobs_keep_admission_open_between_cleanup_passes(self):
        has_waiting_cleanup = Event()
        cleanup_blocks = settlements.cleanup_blocks_permit
        run_cleanup = settlements.run_cleanup_once
        original_permit, completed_steps, resume = [None], [0], [False]

        def pause_remaining_jobs(**kwargs):
            if original_permit[0] is None:
                original_permit[0] = kwargs.get("permit_id")
            if kwargs.get("permit_id") == original_permit[0]:
                if completed_steps[0] >= 1 and not resume[0]:
                    return None
                completed_steps[0] += 1
            return run_cleanup(**kwargs)

        def observe_cleanup(*args, **kwargs):
            blocks = cleanup_blocks(*args, **kwargs)
            if blocks:
                has_waiting_cleanup.set()
            return blocks

        gate = settlement._ADMISSION
        with patch.object(settlements, "cleanup_blocks_permit", observe_cleanup), \
                patch.object(settlement, "_scan_domains"), \
                patch.object(settlements, "cleanup_receipt_blocking", return_value=None), \
                patch.object(settlements, "run_cleanup_once", pause_remaining_jobs), \
                patch.object(gate, "block", wraps=gate.block) as block:
            with self.pending_settlement(settlements, "cleanup_blocks_permit", "resource_pending") as original:
                try:
                    self.assertTrue(observe_cleanup(original.permit_id, original.execution_id,
                                                    domain=original.settlement_domain))
                    self.assertTrue(has_waiting_cleanup.wait(1))
                    self.probe(200)
                finally:
                    resume[0] = True
        self.assertNotIn(call("settlement"), block.call_args_list)

    def test_account_family_and_legacy_conflicts_remain_queued(self):
        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending"):
            self.probe(200)
            for index, family in ((0, "openai_interactive"), (0, "other_family"), (1, "other_family")):
                with self.subTest(index=index, family=family):
                    self.assert_queued(self.create_run(index, family))
            legacy = concurrency.try_admit_and_claim(
                execution_key="legacy-readiness", task_type="plan_check",
                claim=lambda conn, owner_id: {"execution_id": owner_id},
            )
            try:
                self.assertFalse(legacy)
            finally:
                if legacy:
                    concurrency.release_execution(legacy.context)

    def test_shared_resource_limit_still_applies_to_other_account(self):
        shared = (lambda run: "shared", lambda key: 1)
        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending",
                                     capacity_handler=shared):
            self.probe(200)
            self.assertIn("resource_capacity", self.assert_queued(self.create_run(1), shared))

    def test_late_database_resource_revokes_independence(self):
        candidate = self.create_run(1)
        with self.pending_settlement(settlements, "submit_intent", "settlement_pending") as execution:
            self.probe(200)
            resource = store.register_resource(execution.claimed_run["id"], resource_type="browser",
                                               external_id="local-browser")
            try:
                self.probe(503)
                self.assert_queued(candidate)
            finally:
                self.assertTrue(store.release_resource(resource["id"]))
        self.probe(200)
