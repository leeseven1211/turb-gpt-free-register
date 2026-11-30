"""在隔离的 PostgreSQL 上验证收尾期间的实际认领、冲突保护和许可释放。"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
from types import SimpleNamespace
from unittest.mock import call, patch

from flask import Flask

from core.operations import concurrency, run_log, settlement, task_gateway
from core.runtime import assembly, process, readiness
from core.runtime.composition import ComponentHooks, RuntimeController
from core.runtime.context import RuntimeContext
from core.runtime.manifest import COMPONENTS
from core.storage import postgres, records
from core.storage.operations import common, legacy_task_store, permits, settlements, store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui.routes import health


class SettlementClaimReadinessCase(PostgresTestCase):
    def setUp(self):
        log_root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", log_root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        legacy_task_store.init()
        store.reset_ready()
        store.init()
        permits.ensure_tables()
        self.account_ids = self.seed(records.ACCOUNTS, [
            {"email": f"settlement-{index}@example.test"} for index in range(3)
        ])
        context = RuntimeContext("combined")
        hooks = {spec.name: ComponentHooks(lambda ctx: None, lambda ctx, budget: True)
                 for spec in COMPONENTS}
        owner = SimpleNamespace(start=lambda: None, require_owner=lambda: None, close=lambda timeout: True,
                                status=lambda: SimpleNamespace(identity=None))
        runtime = RuntimeController(context, hooks, owner=owner)
        runtime.start()
        self.addCleanup(runtime.stop)
        self.enterContext(patch.object(process, "_RUNTIME", runtime))
        self.fixture = install_native_settlement_fixture(self)
        self.assertTrue(settlement.start_runtime(admission=context.admission))
        worker = assembly.InstalledRuntime(
            bootstrap=SimpleNamespace(mode="combined"), controller=runtime, observer=None, owner=owner,
            manager=SimpleNamespace(status=lambda: {"state": "running"}),
            heartbeat=SimpleNamespace(status=lambda: {"healthy": True}),
        )
        healthy = {key: {"started": True, "alive": True} for key in readiness.REQUIRED_COMPONENTS}
        healthy["config_observer"]["state"] = "applied"
        self.enterContext(patch.object(worker, "component_status", lambda: {
            **healthy, "settlement": settlement.runtime_status(),
        }))
        self.enterContext(patch.object(assembly, "_business_counts", return_value={}))
        self.enterContext(patch.object(health.runtime, "runtime_status", worker.status))
        app = Flask(__name__)
        app.register_blueprint(health.create_health_blueprint(None))
        self.client = app.test_client()

    def create_run(self, account_index, family="openai_interactive"):
        task = store.create_runtime_task(
            task_type="plan_check", account_id=self.account_ids[account_index],
            email=f"settlement-{account_index}@example.test", trigger="test", resource_family=family,
        )
        return store.get_run(task["run"]["id"])

    @staticmethod
    def finish(execution):
        handler = task_gateway.OperationHandlerContext(
            execution.claimed_run, execution_id=execution.execution_id,
        )
        handler.acquire_lease(scope_kind="final")
        return handler.finish(status="success")

    def probe(self, expected_status):
        response = self.client.get("/readyz")
        self.assertEqual(expected_status, response.status_code, response.get_json())
        return response.get_json()["checks"]["runtime"]["settlement"]

    @contextmanager
    def pending_settlement(self, owner, method, counter, *, capacity_handler=None, transition=None):
        original = self.create_run(0)
        admitted = task_gateway.admit_operation_run(original, capacity_handler)
        self.assertTrue(admitted, admitted.blocked_by)
        execution = admitted.context
        entered, resume = Event(), Event()
        actual_method = getattr(owner, method)

        def pause_once(*args, **kwargs):
            if not entered.is_set():
                entered.set()
                if not resume.wait(10):
                    raise AssertionError("未及时恢复收尾步骤")
            return actual_method(*args, **kwargs)

        def complete(execution):
            result = task_gateway.execute_admitted(execution, lambda: self.finish(execution))
            self.assertEqual("success", result["status"])

        with patch.object(owner, method, pause_once), ThreadPoolExecutor(max_workers=1) as pool:
            finished = pool.submit(transition or complete, execution)
            try:
                self.assertTrue(entered.wait(5), method)
                self.assertEqual(1, settlement.active_counts()[counter])
                self.assertTrue(permits.validate(execution.permit_id, execution.execution_id))
                yield execution
            finally:
                resume.set()
                finished.result(timeout=5)
        self.fixture.wait_for_execution_released(execution)
        self.assertFalse(permits.validate(execution.permit_id, execution.execution_id))

    def assert_queued(self, run, capacity_handler=None):
        result = task_gateway.admit_operation_run(run, capacity_handler)
        try:
            self.assertFalse(result)
            self.assertEqual("queued", store.get_run(run["id"])["status"])
            self.assertFalse(concurrency.has_active_execution(f"operation_run:{run['id']}"))
            return result.blocked_by
        finally:
            if result:
                task_gateway.rollback_admission(result.context)


class SettlementClaimReadinessTests(SettlementClaimReadinessCase):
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

    def test_overdue_release_blocks_probe_and_claim_until_original_permit_is_released(self):
        candidate = self.create_run(1)
        budget = 1.0
        with patch.object(settlement, "_ATTEMPT_SECONDS", budget):
            with self.pending_settlement(settlement, "_release_execution", "permit_pending"):
                self.probe(200)
                sleep(budget)
                detail = self.probe(503)
                self.assertEqual("settlement_io_timeout", detail["error_code"])
                self.assert_queued(candidate)
        self.probe(200)
        admitted = task_gateway.admit_operation_run(candidate)
        self.assertTrue(admitted, admitted.blocked_by)
        result = task_gateway.execute_admitted(admitted.context, lambda: self.finish(admitted.context))
        self.assertEqual("success", result["status"])
        self.fixture.wait_for_execution_released(admitted.context)


class BorrowedScopeCursorTests(PostgresTestCase):
    def test_short_lock_timeout_does_not_shorten_unlocked_statement(self):
        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','2s',true), "
                        "set_config('lock_timeout','20ms',true)")
            with settlements._account_tail_cursor(conn, borrowed=True, deadline=monotonic() + .5) as scoped:
                scoped.execute("SELECT pg_sleep(.08)")
            cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout')")
            self.assertEqual(("2s", "20ms"), cur.fetchone())

    def test_idle_borrowed_connection_retains_callers_transaction(self):
        from psycopg.pq import TransactionStatus

        with postgres.connect() as conn:
            self.assertEqual(TransactionStatus.IDLE, conn.info.transaction_status)
            with settlements._account_tail_cursor(conn, borrowed=True, deadline=monotonic() + .5) as cur:
                cur.execute("SELECT txid_current()")
                transaction_id = cur.fetchone()[0]
            self.assertEqual(TransactionStatus.INTRANS, conn.info.transaction_status)
            with conn.cursor() as cur:
                cur.execute("SELECT txid_current()")
                self.assertEqual(transaction_id, cur.fetchone()[0])

    def test_existing_statement_budget_remains_stricter_than_scope(self):
        from psycopg.errors import QueryCanceled

        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout','20ms',true), "
                        "set_config('lock_timeout','2s',true), txid_current()")
            before = cur.fetchone()
            with self.assertRaises(QueryCanceled):
                with settlements._account_tail_cursor(conn, borrowed=True, deadline=monotonic() + .5) as scoped:
                    scoped.execute("SELECT pg_sleep(.08)")
            cur.execute("SELECT current_setting('statement_timeout'), current_setting('lock_timeout'), txid_current()")
            self.assertEqual(before, cur.fetchone())

    def test_existing_deadline_wrapper_retains_earlier_budget(self):
        from psycopg.errors import QueryCanceled

        with postgres.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT txid_current()")
            transaction_id = cur.fetchone()[0]
            bounded = postgres._DeadlineConnection(conn, monotonic() + .05)
            with self.assertRaises(QueryCanceled):
                with settlements._account_tail_cursor(bounded, borrowed=True, deadline=monotonic() + .5) as scoped:
                    scoped.execute("SELECT pg_sleep(.15)")
            cur.execute("SELECT txid_current()")
            self.assertEqual(transaction_id, cur.fetchone()[0])
