"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
import multiprocessing
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from core.operations import concurrency, permit_lifecycle, settlement, task_gateway
from core.storage import postgres
from core.storage.operations import permits, store
from core.storage.operations import common as operation_common
from tests.storage_support import execution_permits_scenario
from tests.operations.execution_permits_support import (
    _compete_for_last_slot,
)


class ExecutionPermitTestsPart2:
    def test_two_processes_share_the_last_slot(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        context = multiprocessing.get_context("spawn")
        start, stop, results = context.Event(), context.Event(), context.Queue()
        processes = [context.Process(target=_compete_for_last_slot,
                                     args=(start, stop, results, f"process:{index}")) for index in range(2)]
        try:
            for process in processes:
                process.start()
            start.set()
            outcomes = [results.get(timeout=20), results.get(timeout=20)]
            self.assertEqual([False, True], sorted(outcomes))
            self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
        finally:
            stop.set()
            for process in processes:
                process.join(timeout=10)
                if process.is_alive():
                    process.terminate()
                    process.join(timeout=3)

    def test_native_wrapper_uses_exactly_one_claim_and_blocks_defer_reentry(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = store.create_runtime_task(task_type="maintenance_check", account_id=None, email="", data={})
        run_id = created["run"]["id"]
        calls = []

        def handle(context):
            calls.append(context.execution_id)
            context.defer(delay_seconds=0, reason="测试续查")
            concurrent = task_gateway.admit_operation_run(store.get_run(run_id))
            self.assertIn("execution_active", concurrent.blocked_by)
            return None

        task_gateway.register_operation_handler("maintenance_check", handle)
        self.addCleanup(task_gateway.unregister_operation_handler, "maintenance_check")
        with patch.object(store, "claim_run", wraps=store.claim_run) as claim:
            result = task_gateway._execute_operation_handler("maintenance_check", run_id)
        self.assertEqual("deferred", result["status"])
        self.assertEqual(1, len(calls))
        self.assertEqual(1, claim.call_count)
        self.assertIn("conn", claim.call_args.kwargs)
        self._await_permit_cleanup()
        self.assertEqual(0, concurrency.get_concurrency_status()["global"]["occupied"])

    def test_unknown_task_type_cannot_register_a_handler(self):
        with self.assertRaises(concurrency.ConcurrencyPolicyError) as caught:
            task_gateway.register_dispatch_handler("missing_policy", lambda run_id: None)
        self.assertEqual("concurrency_policy_missing", caught.exception.code)

    def test_account_busy_candidate_does_not_block_another_type(self):
        self.policy(GLOBAL_TASK_WORKERS=1)

        def busy(conn, execution_id):
            raise permits.ClaimUnavailable("account_busy")

        self.assertIn("account_busy", self.admit("busy-account", "live_check", claim=busy).blocked_by)
        self.assertTrue(self.admit("free-account", "token_refresh"))

    def test_queued_count_reads_durable_queue_before_first_dispatch(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        store.create_runtime_task(task_type="live_check", account_id=None, email="", data={})
        store.create_runtime_task(task_type="plan_check", account_id=None, email="", data={})
        status = concurrency.get_concurrency_status()
        types = {row["key"]: row for row in status["types"]}
        self.assertEqual(1, types["live_check"]["queued"])
        self.assertEqual(1, types["plan_check"]["queued"])

    def test_different_type_is_visible_beyond_old_batch_scan_window(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        for index in range(70):
            batch = store.create_runtime_batch(batch_type="live_check", title="测试批次", requested_count=1)
            store.create_runtime_task(task_type="live_check", account_id=None, email="", data={}, batch_id=batch["id"])
        later = store.create_runtime_task(task_type="plan_check", account_id=None, email="", data={})
        candidates = store.list_dispatchable_runs(limit=8, task_types=("live_check", "plan_check"))
        self.assertIn(later["run"]["id"], [row["id"] for row in candidates])

    def test_cancel_and_terminal_cleanup_keep_permit_until_worker_exit(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = store.create_runtime_task(task_type="live_check", account_id=None, email="", data={})
        run = store.get_run(created["run"]["id"])
        admitted = task_gateway.admit_operation_run(run)
        self.contexts.append(admitted.context)
        store.request_run_cancel(run["id"])
        self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
        terminal_confirmed, allow_callback_exit, callback_done = threading.Event(), threading.Event(), threading.Event()
        callback_count = []

        def callback():
            try:
                callback_count.append(1)
                context = task_gateway.OperationHandlerContext(
                    admitted.context.claimed_run, execution_id=admitted.context.execution_id,
                )
                context.finish(status="cancelled")
                terminal_confirmed.set()
                self.assertTrue(allow_callback_exit.wait(5))
            finally:
                callback_done.set()

        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(task_gateway.execute_admitted, admitted.context, callback)
            try:
                deadline = time.monotonic() + 5
                while not terminal_confirmed.is_set() and not callback_done.is_set() and time.monotonic() < deadline:
                    terminal_confirmed.wait(.01)
                if callback_done.is_set() and not terminal_confirmed.is_set():
                    # Preserve the original typed storage fence in the test
                    # result; a barrier timeout must not hide callback failure.
                    future.result(timeout=1)
                self.assertTrue(terminal_confirmed.is_set())
                self.assertEqual("cancelled", store.get_run(run["id"])["status"])
                responsibility = settlement.responsibility(admitted.context)
                self.assertIsNotNone(responsibility.receipt)
                self.assertTrue(responsibility.callback_active)
                self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
                concurrency.set_execution_state(admitted.context, "cleaning")
                self.assertEqual(1, concurrency.get_concurrency_status()["global"]["cleaning"])
                self.assertFalse(self.admit("cannot-start-during-cleanup", "plan_check"))
                self.assertFalse(concurrency.release_execution(admitted.context))
            finally:
                allow_callback_exit.set()
            future.result(timeout=5)
        self.assertEqual([1], callback_count)
        self._await_permit_cleanup()
        self.assertTrue(admitted.context.released)
        self.assertTrue(self.admit("cannot-start-during-cleanup", "plan_check"))

    def test_old_recovery_does_not_replace_a_live_owner(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = store.create_runtime_task(task_type="live_check", account_id=None, email="", data={})
        run_id = created["run"]["id"]
        admitted = task_gateway.admit_operation_run(store.get_run(run_id))
        self.contexts.append(admitted.context)
        execution_permits_scenario.old_recovery_does_not_replace_a_live_owner_database_6(run_id)
        self.assertEqual(0, store.recover_interrupted_runtime_runs(stale_after_seconds=1))
        current = store.get_run(run_id)
        self.assertEqual("running", current["status"])
        self.assertEqual(admitted.context.execution_id, current["execution_id"])

    def test_submit_rejection_requeues_without_permit_leak(self):
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = store.create_runtime_task(task_type="maintenance_check", account_id=None, email="", data={})
        run_id = created["run"]["id"]
        admitted = task_gateway.admit_operation_run(store.get_run(run_id))
        task_gateway.rollback_admission(admitted.context)
        self.assertEqual("queued", store.get_run(run_id)["status"])
        self._await_permit_cleanup()
        self.assertEqual(0, concurrency.get_concurrency_status()["global"]["occupied"])

    def test_native_resource_cleanup_then_permit_precommit_failure_and_ack_loss_releases_once(self):
        from core.storage.operations import settlements
        self.policy(GLOBAL_TASK_WORKERS=1)
        created = store.create_runtime_task(task_type="maintenance_check", account_id=None, email="", data={})
        execution = task_gateway.admit_operation_run(store.get_run(created["run"]["id"])).context
        self.contexts.append(execution)
        allow_resource, resource_attempted = threading.Event(), threading.Event()
        permit_committed = threading.Event()
        callback_count, permit_attempts = [], []
        original_release = permit_lifecycle.release_permit
        class Resource:
            release_confirmed = False
            def release(resource, *, deadline=None):
                resource_attempted.set()
                if not allow_resource.is_set():
                    return False
                resource.release_confirmed = True
                return True
        resource = Resource()
        def release_with_faults(*args, **kwargs):
            permit_attempts.append((args[0], args[1]))
            if len(permit_attempts) == 1:
                raise OSError("synthetic permit failure before commit")
            result = original_release(*args, **kwargs)
            if len(permit_attempts) == 2:
                self.assertTrue(result)
                permit_committed.set()
                raise OSError("synthetic permit commit ACK lost")
            return result
        def callback():
            callback_count.append(1)
            context = task_gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
            context.register_cleanup(resource, key=f"synthetic-resource:{execution.permit_id}")
            context.finish(status="success", result_summary={"synthetic_writeback": "confirmed"})
        try:
            with patch.object(permit_lifecycle, "release_permit", side_effect=release_with_faults):
                task_gateway.execute_admitted(execution, callback)
                self.assertTrue(resource_attempted.wait(3))
                self.assertFalse(execution.released)
                self.assertEqual([], permit_attempts)
                self.assertEqual(1, concurrency.get_concurrency_status()["global"]["occupied"])
                permits.mark_execution_exited(execution.permit_id, execution.execution_id)
                self.assertFalse(concurrency.release_execution(execution))
                self.assertEqual(0, concurrency.recover_execution_permits()["released"])
                allow_resource.set()
                self.assertTrue(permit_committed.wait(5))
                self._await_permit_cleanup()
            responsibility = settlement.responsibility(execution)
            receipt = settlements.read_receipt(responsibility.intent, domain=execution.settlement_domain)
            self.assertEqual([1], callback_count)
            self.assertEqual(3, len(permit_attempts))
            self.assertEqual({(execution.permit_id, execution.execution_id)}, set(permit_attempts))
            self.assertEqual("success", receipt["actual_result"]["status"])
            self.assertTrue(resource.release_confirmed)
            with postgres.connect() as conn, conn.cursor() as cur:
                cur.execute(f"SELECT count(*) FROM {operation_common._table('operation_settlement_receipts')} "
                            "WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
                self.assertEqual(1, cur.fetchone()[0])
                cur.execute(f"SELECT count(*) FROM {operation_common._table('operation_events')} "
                            "WHERE run_id=%s AND event_type='run.success'", (execution.claimed_run["id"],))
                self.assertEqual(1, cur.fetchone()[0])
                cur.execute(f"SELECT released_at IS NOT NULL FROM {postgres.qualified('operation_execution_permits')} "
                            "WHERE permit_id=%s AND execution_id=%s", (execution.permit_id, execution.execution_id))
                self.assertTrue(cur.fetchone()[0])
        finally:
            allow_resource.set()
            permits.clear_execution_exit(execution.permit_id, execution.execution_id)
