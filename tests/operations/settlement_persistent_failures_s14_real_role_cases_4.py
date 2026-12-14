"""按既有职责分组的回归场景；由原测试入口统一收集。"""
from __future__ import annotations
from contextlib import ExitStack
import os
import uuid
import time
from unittest.mock import patch
import psycopg
from core.operations import concurrency, settlement
from core.operations.settlement_contracts import OperationSettlementPending
from core.storage.operations import settlements
from cryptography.fernet import Fernet
from core.operations import task_gateway
from core.storage.operations import store
from tests.storage_support import bulk_lifecycle_facts as lifecycle
from tests.storage_support import settlement_persistent_failures_s14_real_role_cases_4_isolated_facts as isolated_facts
from tests.storage_support import proxy_expiry_role as roles


class PersistentSettlementPermissionPostgresTestsPart1:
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
            ("_SCAN_BLOCKED", {}), ("_SCAN_ERROR", ""), ("_SCAN_INFLIGHT", 0),
        ):
            self.stack.enter_context(patch.object(settlement, name, value))
        self.role = "s14_denied_" + uuid.uuid4().hex[:16]
        self.role_created = False
        self.execution = None
        self.original_submit = settlements.submit_intent
        self.addCleanup(self.cleanup_exact_test_resources)
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        lifecycle.initialize_execution_permits()
        if not roles.role_creation_available():
            self.skipTest("actual S14 role test requires exclusive disposable DB CREATEROLE")
        roles.create_permit_only_role(self.role)
        self.role_created = True

    def cleanup_exact_test_resources(self):
        if self.execution is not None and not self.execution.released:
            item = settlement.responsibility(self.execution)
            if item.intent is None:
                task_gateway.rollback_admission(self.execution, reason="s14_native_cleanup_unstarted")
            else:
                settlement.settle(self.execution, item.intent,
                    lambda intent, deadline: self.original_submit(
                        intent, domain=self.execution.settlement_domain, deadline=deadline))
            settlement.request_release(self.execution)
            deadline = time.monotonic() + 5
            while not self.execution.released and time.monotonic() < deadline:
                settlement._progress(item)
                time.sleep(.01)
            self.assertTrue(self.execution.released)
        self.assertTrue(settlement.stop_runtime(time.monotonic() + 2))
        self.assertTrue(concurrency.stop_release_runtime(time.monotonic() + 2))
        self.assertTrue(all(value == 0 for value in settlement.active_counts().values()))
        self.assertFalse(settlement._EXPECTED)
        self.assertFalse(settlement._SCAN_BLOCKED)
        self.assertFalse(settlement._THREAD is not None and settlement._THREAD.is_alive())
        if self.role_created:
            roles.drop_restricted_role(self.role)

    def test_s14_real_role_permission_denial_preserves_original_run_then_explicitly_recovers(self):
        from config.concurrency import policy_values
        from core.storage import runtime_config
        values = policy_values({})
        runtime_config.write_values({key: str(value) for key, value in values.items()},
                                    activate=True, source="s14-root-fixture")
        created = store.create_runtime_task(task_type="maintenance_check", account_id=None, email="", data={})
        self.execution = task_gateway.admit_operation_run(store.get_run(created["run"]["id"])).context
        self.assertIsNotNone(self.execution)
        callback_count, native_sqlstates = [], []
        def submit_as_denied_role(intent, *, domain, deadline=None):
            try:
                with roles.denied_resource_writes(self.role, []):
                    return self.original_submit(intent, domain=domain, deadline=deadline)
            except psycopg.Error as exc:
                native_sqlstates.append(exc.sqlstate)
                raise
        def callback():
            callback_count.append(1)
            context = task_gateway.OperationHandlerContext(
                self.execution.claimed_run, execution_id=self.execution.execution_id)
            context.finish(status="success", result_summary={"local_business": "confirmed"})
        with patch.object(settlements, "submit_intent", side_effect=submit_as_denied_role):
            with self.assertRaises(OperationSettlementPending):
                task_gateway.execute_admitted(self.execution, callback)
        item = settlement.responsibility(self.execution)
        self.assertEqual(["42501"], native_sqlstates)
        self.assertEqual("settlement_storage_permission_denied", item.error_code)
        self.assertEqual([1], callback_count)
        self.assertFalse(self.execution.released)
        self.assertEqual("running", store.get_run(self.execution.claimed_run["id"])["status"])
        with isolated_facts.transaction_1():
            observed_database_1 = isolated_facts.read_or_mutate_1(self.execution)
            self.assertEqual(0, observed_database_1[0])
            observed_database_2 = isolated_facts.read_or_mutate_2(self.execution)
            self.assertIsNone(observed_database_2[0])
        intent = item.intent
        settlement.settle(self.execution, intent,
            lambda frozen, deadline: self.original_submit(
                frozen, domain=self.execution.settlement_domain, deadline=deadline))
        settlement.request_release(self.execution)
        deadline = time.monotonic() + 5
        while not self.execution.released and time.monotonic() < deadline:
            settlement._progress(item)
            time.sleep(.01)
        self.assertTrue(self.execution.released)
        self.assertEqual([1], callback_count)
        self.assertEqual(["42501"], native_sqlstates)
        self.assertEqual("success", store.get_run(self.execution.claimed_run["id"])["status"])
        with isolated_facts.transaction_2():
            observed_database_4 = isolated_facts.read_or_mutate_4(self.execution)
            self.assertEqual(1, observed_database_4[0])
