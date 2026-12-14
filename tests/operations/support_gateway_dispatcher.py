"""Gateway 调度回归的原生许可装配、资源回收和未启动 Future。"""
from __future__ import annotations
import os
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from cryptography.fernet import Fernet
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_gateway_facts as fixture
from tests.support_settlement import install_native_settlement_fixture


class _UnstartedDispatchFuture:
    """The scheduler fake never invokes its callback, so completion is cancellation."""

    def __init__(self, callbacks=None):
        self.callbacks = callbacks
        self._cancelled = False

    def cancelled(self):
        return self._cancelled

    def add_done_callback(self, callback):
        def cancel(_unused=None):
            if not self._cancelled:
                self._cancelled = True
                callback(self)

        if self.callbacks is None:
            cancel()
        else:
            self.callbacks.append(cancel)


class GatewayDispatcherFixture(PostgresTestCase):
    def setUp(self):
        super().setUp()
        from config.concurrency import policy_values
        from core.operations import task_gateway, concurrency
        from core import account_task_store
        from core.operations import run_log
        from core.storage import runtime_config
        from core.storage.operations import store

        self.resources = ExitStack()
        self.contexts = []
        self.addCleanup(self._close_test_resources)
        self.resources.enter_context(patch.dict(os.environ, {
            "TURB_CONFIG_ENCRYPTION_KEY": Fernet.generate_key().decode(),
            "OPERATION_TASK_DB_SCHEMA": self.schema,
        }))
        log_root = Path(self.resources.enter_context(tempfile.TemporaryDirectory()))
        self.resources.enter_context(patch.object(run_log, "_LOG_ROOT", log_root))
        self.resources.enter_context(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.resources.enter_context(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.resources.enter_context(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        store.reset_ready()
        store.init()
        values = policy_values({})
        values.update(GLOBAL_TASK_WORKERS=10, MAINTENANCE_CHECK_WORKERS=10)
        runtime_config.write_values({key: str(value) for key, value in values.items()}, activate=True, source="test")
        for name in ("maintenance_test", "maintenance_capacity_test", "maintenance_capacity_reject_test", "maintenance_deferred_test"):
            concurrency.register_admission_alias(name, "maintenance_check")
        original = task_gateway.admit_operation_run

        def admit(run, capacity_handler=None):
            implementation = task_gateway._operation()
            if isinstance(implementation, SimpleNamespace):
                run.update(self._native_candidate(run))
                implementation.claim_run = store.claim_run
            result = original(run, capacity_handler)
            if result.context:
                self.contexts.append(result.context)
                claimed = result.context.claimed_run
                ticket = result.context.settlement_ticket
                task = store.get_task(int(claimed["task_id"]))
                self.assertEqual(int(run["id"]), int(claimed["id"]))
                self.assertEqual(claimed["run_uuid"], ticket["run_uuid"])
                self.assertEqual(int(claimed["task_id"]), int(ticket["task_id"]))
                self.assertEqual(task["task_uuid"], ticket["task_uuid"])
            return result

        self.resources.enter_context(patch.object(task_gateway, "admit_operation_run", side_effect=admit))
        original_rollback = task_gateway.rollback_admission

        def rollback(execution, **kwargs):
            original_rollback(execution, **kwargs)
            self._wait_for_release(execution)

        self.resources.enter_context(patch.object(task_gateway, "rollback_admission", side_effect=rollback))
        install_native_settlement_fixture(self)


    def _native_candidate(self, projection):
        from core.storage.operations import store

        run_id = int(projection["id"])
        existing = store.get_run(run_id)
        if existing is not None:
            self.assertEqual(projection["task_type"], existing["task_type"])
            return existing
        # These IDs are the original scheduler assertions' public inputs. Only
        # this fresh test schema's sequence is positioned; repository creation
        # still generates the actual Task UUID, Run UUID and ownership links.
        self.assertTrue(self.schema.startswith("test_"))
        task = fixture.create_dispatch_candidate(projection)
        self.assertEqual(run_id, int(task["run"]["id"]))
        return store.get_run(run_id)


    def _wait_for_release(self, execution):
        deadline = time.monotonic() + 10
        while not execution.released and time.monotonic() < deadline:
            time.sleep(.01)
        self.assertTrue(execution.released, "original unstarted settlement did not release")


    def _close_test_resources(self):
        from core.operations import settlement, task_gateway

        for execution in self.contexts:
            if execution.released:
                continue
            item = settlement.responsibility(execution)
            if item is not None and item.intent is None and not item._callback_started:
                task_gateway.rollback_admission(execution, reason="unstarted_test_fixture_cleanup")
            self._wait_for_release(execution)
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        self.resources.close()


    def tearDown(self):
        from core.operations import task_gateway

        task_gateway.stop_dependency_dispatcher()
        task_gateway.stop_dispatcher()
        task_gateway.set_dependency_ready_handler(None)
        task_gateway.unregister_dispatch_handler("maintenance_test")
        task_gateway.release_dispatch(7001)
        self._close_test_resources()
