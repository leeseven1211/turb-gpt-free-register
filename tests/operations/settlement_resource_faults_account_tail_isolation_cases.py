"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
import os
import time
import uuid
from unittest.mock import patch
from tests.storage_support import bulk_record_facts
from tests.storage_support import settlement_resource_faults_facts as facts
from cryptography.fernet import Fernet
from config.concurrency import policy_values
from core.operations import concurrency, settlement, task_gateway as gateway
from core.storage import runtime_config
from core.storage.operations import store, legacy_task_store
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import settlement_resource_faults_account_tail_isolation_cases_isolated_facts as isolated_facts
from tests.storage_support import settlement_resource_tail as tail


class ResourceFaultNativePostgresTestsPart1:
    def setUp(self):
        super().setUp()
        counts = settlement.active_counts()
        self.assertTrue(counts)
        self.assertTrue(all(value == 0 for value in counts.values()), counts)
        self.assertFalse(settlement._THREAD is not None and settlement._THREAD.is_alive())
        self.assertFalse(settlement._EXPECTED)
        self.assertFalse(settlement._SCAN_BLOCKED)
        self.assertFalse(any(not item.released for item in settlement._REGISTRY.values()))
        self.assertTrue(settlement.stop_runtime(time.monotonic() + 2))
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.dict(os.environ, {
            "TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode(),
        }))
        for name, value in (
            ("_REGISTRY", {}), ("_EXPECTED", set()), ("_REGISTRY_ERROR", ""),
            ("_DOMAINS", {}), ("_DEADLINE", None), ("_THREAD", None),
            ("_STOP", False), ("_STARTED", False), ("_STOP_WITH_PENDING", False),
            ("_ADMISSION", None), ("_SCAN_NEXT", {}), ("_SCAN_FAILURES", {}),
            ("_SCAN_BLOCKED", {}),
        ):
            self.stack.enter_context(patch.object(settlement, name, value))
        self.stack.enter_context(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.stack.enter_context(patch.object(legacy_task_store, "_READY_KEY", ""))
        legacy_task_store.init()
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        values = policy_values({})
        values.update(GLOBAL_TASK_WORKERS=3, ACCOUNT_PLAN_CHECK_WORKERS=3,
                      MAINTENANCE_CHECK_WORKERS=3)
        runtime_config.write_values({k: str(v) for k, v in values.items()},
                                    activate=True, source="test")
        self.contexts, self.handles, self.resource_runs = [], [], []
        self.handler_contexts = {}
        self.addCleanup(self._close_originals)

    def _close_originals(self):
        for execution in self.contexts:
            item = settlement.responsibility(execution)
            if item.intent is None:
                if not item._callback_started:
                    gateway.rollback_admission(execution, reason="resource_fixture_exit")
                else:
                    # Resume the original context and its exact lease and
                    # renewal handles after the callback scope has exited.
                    # A new execution_scope would register a second renewal
                    # under the same immutable cleanup key.
                    context = self.handler_contexts[execution.execution_id]
                    self.assertIs(context._execution, execution)
                    try:
                        context.finish(status="cancelled")
                    except gateway.OperationSettlementPending:
                        pass  # The same intent is drained below.
            if item._callback_started:
                settlement.callback_exited(execution)
            settlement.request_release(execution)
            self._until(execution, lambda: execution.released)
        for handle in self.handles:
            if not handle.released:
                handle.release()
            self.assertTrue(handle.join(deadline=time.monotonic() + 2))
        for run_id, execution_id in self.resource_runs:
            if store.get_run(run_id)["status"] in {"running", "cancelling", "settling"}:
                store.finish_run(run_id, status="cancelled", execution_id=execution_id)
        self.assertTrue(settlement.stop_runtime(time.monotonic() + 2))
        self.assertTrue(concurrency.stop_release_runtime(time.monotonic() + 2))
        self.assertTrue(all(value == 0 for value in settlement.active_counts().values()))
        self.assertFalse(settlement._SCAN_BLOCKED)
        self.assertFalse(settlement._THREAD is not None and settlement._THREAD.is_alive())

    def _until(self, execution, predicate, timeout=20):
        deadline = time.monotonic() + timeout
        while not predicate() and time.monotonic() < deadline:
            settlement._progress(settlement.responsibility(execution))
            time.sleep(.01)
        self.assertTrue(predicate(), settlement.runtime_status())

    def _progress_once(self, execution):
        item = settlement.responsibility(execution)
        delay = item.next_attempt - time.monotonic()
        if delay > 0:
            time.sleep(delay + .005)
        settlement._progress(item)

    def _create(self, *, account=True, task_type="plan_check"):
        account_id = bulk_record_facts.create_account( {
            "email": f"resource-{uuid.uuid4().hex}@example.test",
        }) if account else None
        task = store.create_runtime_task(task_type=task_type, account_id=account_id,
            email="", resource_family="resource_fault", trigger="test")
        admitted = gateway.admit_operation_run(store.get_run(task["run"]["id"]))
        self.assertTrue(admitted.admitted, admitted.blocked_by)
        self.contexts.append(admitted.context)
        return task, admitted.context

    def _permit_row(self, execution):
        with isolated_facts.transaction_1():
            observed_database_1 = isolated_facts.read_or_mutate_1(execution, self.schema)
            return dict(observed_database_1)

    def test_account_tail_isolation_checks_original_permit_scope_and_resources(self):
        task, execution = self._create()
        ticket = execution.settlement_ticket
        run = task["run"]
        account_id = execution.claimed_run["account_id"]
        family = execution.claimed_run["resource_family"]

        def isolated(ticket=ticket, account_id=account_id, family=family):
            return tail.isolated(execution, ticket=ticket, account_id=account_id, family=family)

        self.assertTrue(isolated())
        self.assertFalse(isolated(account_id=account_id + 1))
        self.assertFalse(isolated(family='other'))
        self.assertFalse(isolated(ticket={**ticket, 'ticket_id': 'other'}))
        resource = store.register_resource(run["id"], resource_type="sms_activation",
                                           provider="grizzly", external_id="local-test")
        self.assertFalse(isolated())
        store.release_resource(resource["id"], state="completed")
        self.assertTrue(isolated())
        # 用另一个连接复查事务边界：未提交的附加账号必须只在原连接可见。
        with tail.scope(execution, dictionary_rows=True) as probe:
            probe.add_foreign_scope()
            self.assertFalse(probe.isolated())
            self.assertTrue(isolated())
            probe.rollback()
        self.assertTrue(isolated())

    def test_requeued_account_tail_requires_original_defer_receipt_and_no_successor(self):
        task, execution = self._create()
        run_id = task["run"]["id"]


        def callback():
            context = gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
            self.handler_contexts[execution.execution_id] = context
            with tail.scope(execution) as probe:
                probe.requeue_without_receipt(run_id)
                self.assertFalse(probe.isolated())
                probe.rollback()
                deferred = context.defer(delay_seconds=30, reason="等待下次调度")
                self.assertEqual(deferred["database_status"], "queued")
                self.assertEqual(probe.run_identity(run_id), ("queued", None))
                self.assertTrue(probe.isolated())
                self.assertEqual(probe.foreign_ticket(), 1)
                self.assertFalse(probe.isolated())
                probe.rollback()
                probe.successor(run_id)
                self.assertFalse(probe.isolated())
                probe.rollback()

        gateway.execute_admitted(execution, callback)

    def test_account_tail_waits_for_receipt_resource_release_confirmation(self):
        task, execution = self._create()
        resource = store.register_resource(task["run"]["id"], resource_type="sms_activation",
                                           provider="grizzly", external_id="local-test")

        def callback():
            context = gateway.OperationHandlerContext(execution.claimed_run, execution_id=execution.execution_id)
            self.handler_contexts[execution.execution_id] = context
            context.finish(status="success")
            store.release_resource(resource["id"], state="completed")
            # 物理资源已归还，仍须等原收据里的释放义务得到确认。
            with tail.scope(execution) as probe:
                for state in ('pending', 'claimed', 'reconciliation_required', 'done', 'superseded'):
                    with self.subTest(state=state):
                        self.assertEqual(probe.cleanup_state(state), 1)
                        isolated = probe.isolated()
                        self.assertEqual(isolated, state in ('done', 'superseded'))
                probe.rollback()

        gateway.execute_admitted(execution, callback)

    def _lease_row(self, run_id):
        with facts.scope_3():
            observed_3 = facts._lease_row_facts_3(run_id)
            row = observed_3
            return dict(row) if row else None
