"""容量观察测试的许可、运行上下文与托管日志装配。"""
from __future__ import annotations
import os
from types import SimpleNamespace
from unittest.mock import Mock, patch
from cryptography.fernet import Fernet
from core.operations import concurrency, operation_run_dispatcher, task_gateway
from core.storage import runtime_config
from core.storage.operations import legacy_task_store, permits, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_wait_facts as fixture
from tests.support_settlement import install_native_settlement_fixture


class ConcurrencyWaitFixture(PostgresTestCase):
    def setUp(self):
        super().setUp()
        encryption = patch.dict(os.environ, {"TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode()})
        encryption.start()
        self.addCleanup(encryption.stop)
        for name, value in (("_SCHEMA", self.schema), ("_READY_KEY", "")):
            legacy = patch.object(legacy_task_store, name, value)
            legacy.start()
            self.addCleanup(legacy.stop)
        legacy_task_store.init()
        store.reset_ready()
        store.init()
        self.settlement_fixture = install_native_settlement_fixture(self)
        self.contexts = []


    def tearDown(self):
        self._release_contexts()


    def _release_contexts(self, contexts=None):
        for context in self.contexts if contexts is None else contexts:
            if context.settlement_ticket:
                if not context.released:
                    task_gateway.rollback_admission(context, reason="test_observation_complete")
                self.settlement_fixture.wait_for_run_released(int(context.claimed_run["id"]))
            else:
                concurrency.release_execution(context)


    def policy(self, **updates):
        from config.concurrency import policy_values

        values = policy_values({})
        values.update(updates)
        runtime_config.write_values({key: str(value) for key, value in values.items()}, activate=True, source="test")


    def queued(self, kind):
        task = store.create_runtime_task(task_type=kind, account_id=None, email="", data={})
        return store.get_run(task["run"]["id"])


    def admit(self, run):
        admitted = task_gateway.admit_operation_run(run)
        self.assertTrue(admitted)
        self.contexts.append(admitted.context)
        return admitted.context


    def request(self, run_id):
        return fixture.execution_request(run_id)


    def dispatch_full(self, types):
        full = SimpleNamespace(available_slots=lambda: 0, try_submit=Mock())
        handlers = {kind: (Mock(), ("native_operations",)) for kind in types}
        before = permits.dispatch_cursor()
        operation_run_dispatcher._RUN_DISPATCH_WAKE.clear()
        with patch.object(task_gateway, "_executor", return_value=full), patch.dict(task_gateway._DISPATCH_HANDLERS, handlers, clear=True), patch.dict(
            task_gateway._DISPATCH_CAPACITY_HANDLERS, {}, clear=True
        ), patch.object(store, "claim_run", wraps=store.claim_run) as claim:
            for _ in range(2):
                self.assertEqual(0, task_gateway.dispatch_registered_once(limit=8))
                self.assertFalse(operation_run_dispatcher._RUN_DISPATCH_WAKE.is_set())
        claim.assert_not_called()
        full.try_submit.assert_not_called()
        self.assertEqual(before, permits.dispatch_cursor())
