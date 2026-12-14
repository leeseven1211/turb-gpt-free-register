"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import call, patch
from core.operations import concurrency, settlement, task_gateway
from core.storage import postgres
from core.storage.operations import common, permits, settlements, store


class SettlementClaimReadinessTestsPart1:
    def test_scope_sql_timeout_releases_claim_admission_lock(self):
        candidate = self.create_run(1)
        entered = Event()
        actual = settlements.account_tail_isolated

        def observe_scope(*args, **kwargs):
            if kwargs.get("conn") is not None:
                entered.set()
            return actual(*args, **kwargs)

        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending"):
            with postgres.connect() as blocker, blocker.cursor() as cur:
                cur.execute(f"LOCK TABLE {common._table('operation_resources')} IN ACCESS EXCLUSIVE MODE")
                with patch.object(settlement, "_ATTEMPT_SECONDS", .1), \
                        patch.object(settlements, "account_tail_isolated", observe_scope), \
                        ThreadPoolExecutor(1) as pool:
                    result = pool.submit(task_gateway.admit_operation_run, candidate)
                    try:
                        self.assertTrue(entered.wait(2))
                        with self.assertRaises(concurrency.ConcurrencyStoreUnavailable) as failure:
                            result.result(timeout=1)
                        self.assertIn(getattr(failure.exception.__cause__, "sqlstate", None), {"55P03", "57014"})
                        with postgres.connect() as observer, observer.cursor() as check:
                            check.execute("SELECT pg_try_advisory_xact_lock(hashtextextended(%s,0))",
                                          (f"operation-execution-admission:{permits._settlement_domain().permit_schema}",))
                            self.assertIs(check.fetchone()[0], True)
                    finally:
                        blocker.rollback()
                        try:
                            result.result(timeout=2)
                        except concurrency.ConcurrencyStoreUnavailable:
                            pass
        self.assertEqual("queued", store.get_run(candidate["id"])["status"])
        self.assertFalse(concurrency.has_active_execution(f"operation_run:{candidate['id']}"))

    def test_scope_sql_restores_existing_transaction_timeouts(self):
        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending") as execution:
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute("SELECT set_config('statement_timeout','2s',true), "
                            "set_config('lock_timeout','1500ms',true), txid_current()")
                before = cur.fetchone()
                self.assertTrue(settlements.account_tail_isolated(
                    execution.settlement_ticket, domain=execution.settlement_domain,
                    account_id=execution.claimed_run["account_id"],
                    resource_family=execution.claimed_run["resource_family"],
                    deadline=settlement.time.monotonic() + .1, conn=conn))
                cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout'), "
                            "txid_current(), pg_sleep(.15)")
                self.assertEqual(before, cur.fetchone()[:3])

    def test_scope_sql_timeout_preserves_borrowed_transaction(self):
        entered = Event()
        actual = settlements.account_tail_isolated

        def observe_scope(*args, **kwargs):
            entered.set()
            return actual(*args, **kwargs)

        with self.pending_settlement(settlements, "mark_cleanup_handoff", "resource_pending") as execution:
            def read_scope():
                from psycopg import Error

                with postgres.connect() as conn, conn.cursor() as cur:
                    cur.execute("SELECT set_config('statement_timeout','2s',true), "
                                "set_config('lock_timeout','1500ms',true), txid_current()")
                    before = cur.fetchone()
                    with self.assertRaises(Error) as failure:
                        observe_scope(
                            execution.settlement_ticket, domain=execution.settlement_domain,
                            account_id=execution.claimed_run["account_id"],
                            resource_family=execution.claimed_run["resource_family"],
                            deadline=settlement.time.monotonic() + .1, conn=conn)
                    self.assertIn(failure.exception.sqlstate, {"55P03", "57014"})
                    cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout'), "
                                "txid_current(), pg_sleep(.15)")
                    self.assertEqual(before, cur.fetchone()[:3])

            with postgres.connect() as blocker, blocker.cursor() as cur:
                cur.execute(f"LOCK TABLE {common._table('operation_resources')} IN ACCESS EXCLUSIVE MODE")
                with ThreadPoolExecutor(1) as pool:
                    result = pool.submit(read_scope)
                    try:
                        self.assertTrue(entered.wait(2))
                        result.result(timeout=1)
                    finally:
                        blocker.rollback()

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

        def observe_cleanup(*args, **kwargs):
            blocks = cleanup_blocks(*args, **kwargs)
            if blocks:
                has_waiting_cleanup.set()
            return blocks

        gate = settlement._ADMISSION
        with patch.object(settlements, "cleanup_blocks_permit", observe_cleanup), \
                patch.object(gate, "block", wraps=gate.block) as block:
            with self.pending_settlement(settlement, "_release_execution", "permit_pending"):
                self.assertTrue(has_waiting_cleanup.is_set())
                self.probe(200)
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
