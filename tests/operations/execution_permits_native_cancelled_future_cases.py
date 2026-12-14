"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from core.operations import concurrency, operation_run_dispatcher, settlement, task_gateway
from core.storage import postgres
from core.storage.operations import store
from core.storage.operations import common as operation_common
from tests.storage_support import execution_permits_scenario
from tests.storage_support import execution_permits_facts as facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class ExecutionPermitTestsPart3:
    def test_native_cancelled_future_rollback_failure_and_ack_loss_never_starts_callback(self):
        from concurrent.futures import Future
        from core.storage.operations import settlements
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = store.create_runtime_task(task_type="maintenance_check", account_id=None, email="", data={})
        row = store.get_run(created["run"]["id"])
        execution = task_gateway.admit_operation_run(row).context
        self.contexts.append(execution)
        future = Future()
        callback_count, transitions = [], []
        original_submit = settlements.submit_intent
        allow_submit = threading.Event()
        committed = threading.Event()
        scheduled = []
        def submit_with_faults(intent, **kwargs):
            transitions.append(intent)
            if not allow_submit.is_set():
                raise OSError("synthetic rollback unavailable before commit")
            result = original_submit(intent, **kwargs)
            if not committed.is_set():
                committed.set()
                raise OSError("synthetic rollback commit ACK lost")
            return result
        class Carrier:
            def available_slots(self):
                return 1
            def try_submit(self, callback, run_id):
                scheduled.append(lambda: callback(run_id))
                return future
        try:
            with patch.object(task_gateway, "admit_operation_run", return_value=concurrency.AdmissionResult(execution)), \
                    patch.object(store, "list_dispatchable_runs", return_value=[row]), \
                    patch.object(settlements, "submit_intent", side_effect=submit_with_faults):
                submitted = task_gateway._dispatch_registered_group(
                    {"maintenance_check": (lambda run_id: callback_count.append(run_id), None)}, {}, Carrier(), limit=1,
                )
                self.assertEqual(1, submitted)
                with self.assertLogs("concurrent.futures", level="ERROR"):
                    self.assertTrue(future.cancel())
                item = settlement.responsibility(execution)
                self.assertEqual("unstarted_rollback", item.intent.payload["subtype"])
                self.assertEqual("submission_cancelled", item.intent.payload["reason"])
                self.assertFalse(execution.released)
                self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
                allow_submit.set()
                self.assertIsNone(scheduled[0]())
                self.assertTrue(committed.wait(5))
                self._await_permit_cleanup()
            self.assertEqual([], callback_count)
            self.assertEqual(1, len({intent.transition_id for intent in transitions}))
            self.assertTrue(all(intent is transitions[0] for intent in transitions))
            self.assertEqual("queued", store.get_run(row["id"])["status"])
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT count(*),min(transition_kind) FROM {operation_common._table('operation_settlement_receipts')} "
                            "WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
                self.assertEqual((1, "defer"), cur.fetchone())
                cur.execute(f"SELECT count(*) FROM {operation_common._table('operation_events')} "
                            "WHERE run_id=%s AND event_type='run.running'", (row["id"],))
                self.assertEqual(1, cur.fetchone()[0])
        finally:
            allow_submit.set()
            task_gateway.release_dispatch(row["id"])

    def test_native_running_callback_rejects_future_rollback_after_cancel(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = store.create_runtime_task(task_type="maintenance_check", account_id=None, email="", data={})
        execution = task_gateway.admit_operation_run(store.get_run(created["run"]["id"])).context
        self.contexts.append(execution)
        entered, finish = threading.Event(), threading.Event()
        callback_count = []
        def callback():
            callback_count.append(1)
            entered.set()
            self.assertTrue(finish.wait(5))
            context = task_gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
            context.finish(status="cancelled")
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(task_gateway.execute_admitted, execution, callback)
            try:
                self.assertTrue(entered.wait(3))
                store.request_run_cancel(execution.claimed_run["id"])
                with self.assertRaises(task_gateway.OperationSettlementConflict):
                    task_gateway.rollback_admission(execution, reason="submission_cancelled")
                self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
                self.assertFalse(concurrency.release_execution(execution))
                self.assertIsNone(settlement.responsibility(execution).intent)
            finally:
                finish.set()
            future.result(timeout=5)
        self._await_permit_cleanup()
        self.assertEqual([1], callback_count)
        self.assertEqual("cancelled", store.get_run(execution.claimed_run["id"])["status"])
        with facts.scope_1():
            observed_5 = facts.native_running_callback_rejects_future_rollback_after_cancel_facts_5(execution)
            self.assertEqual((1, "terminal"), observed_5)

    def test_delayed_runs_are_separate_from_ready_queue_and_unknown_types_are_visible(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        delayed = store.create_runtime_task(task_type="plan_check", account_id=None, email="", data={})
        regular = store.create_runtime_task(task_type="live_check", account_id=None, email="", data={})
        store.create_runtime_task(task_type="unsupported_old_task", account_id=None, email="", data={})
        execution_permits_scenario.delayed_runs_are_separate_from_ready_queue_and_unknown_types_are_visible_database_5(delayed, regular)
        status = concurrency.get_concurrency_status()
        self.assertEqual(0, status["queued"])
        self.assertEqual(2, status["scheduled"])
        self.assertEqual([{"task_type": "unsupported_old_task", "queued": 1, "code": "concurrency_policy_missing"}], status["unknown_types"])

    def test_gateway_single_local_slot_rotates_types_with_durable_cursor(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = []
        for kind in ("live_check", "live_check", "plan_check"):
            created.append(store.create_runtime_task(task_type=kind, account_id=None, email="", data={}))
        seen = []
        for kind in ("live_check", "plan_check"):
            task_gateway.register_operation_handler(kind, lambda context: (seen.append(context.task_type), task_gateway.OperationResult.success({}))[1])
            self.addCleanup(task_gateway.unregister_operation_handler, kind)
        for _ in range(2):
            self.assertEqual(1, task_gateway.dispatch_registered_once(limit=8))
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                if not concurrency.active_execution_keys():
                    break
                time.sleep(.02)
        self.assertEqual(["live_check", "plan_check"], seen)

    def test_context_release_remains_in_its_original_schema(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        admitted = self.admit("domain-bound")
        other_schema = self.schema + "_other"
        from tests.support_pg import drop_schema

        try:
            with patch.dict(os.environ, {"TURB_DB_SCHEMA": other_schema}):
                lifecycle.initialize_execution_permits()
                self.policy(GLOBAL_TASK_WORKERS=1)
                next_domain = self.admit("domain-bound")
                self.assertTrue(next_domain)
                self.assertTrue(concurrency.validate_execution(admitted.context))
                self.assertTrue(concurrency.release_execution(admitted.context))
                self.assertTrue(concurrency.validate_execution(next_domain.context))
                concurrency.release_execution(next_domain.context)
        finally:
            drop_schema(other_schema)
        self.assertEqual(0, concurrency.get_concurrency_status()["global"]["occupied"])

    def test_dispatcher_survives_a_store_outage_without_unlimited_fallback(self):
        ready = threading.Event()
        calls = []

        def dispatch():
            calls.append(1)
            if len(calls) == 1:
                raise concurrency.ConcurrencyStoreUnavailable("测试数据库暂不可用")
            ready.set()
            return 0

        try:
            with patch.object(task_gateway, "dispatch_registered_once", side_effect=dispatch), patch.object(
                operation_run_dispatcher, "_recover_stale_runtime_runs_if_due"
            ):
                task_gateway.start_dispatcher(interval_seconds=.05)
                self.assertTrue(ready.wait(2))
                self.assertTrue(task_gateway.dispatcher_status()["alive"])
        finally:
            task_gateway.stop_dispatcher()
