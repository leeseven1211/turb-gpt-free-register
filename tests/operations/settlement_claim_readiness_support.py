"""测试共用替身与夹具；保留原隔离和断言语义。"""
from __future__ import annotations
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch
from flask import Flask
from core.operations import concurrency, run_log, settlement, task_gateway
from core.runtime import assembly, process, readiness
from core.runtime.composition import ComponentHooks, RuntimeController
from core.runtime.context import RuntimeContext
from core.runtime.manifest import COMPONENTS
from core.storage.operations import legacy_task_store, permits, settlements, store
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui.routes import health
from tests.storage_support import bulk_record_facts
from tests.storage_support import bulk_lifecycle_facts as lifecycle


class SettlementClaimReadinessCase(PostgresTestCase):
    def setUp(self):
        log_root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", log_root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        legacy_task_store.init()
        lifecycle.reset_operation_readiness()
        lifecycle.initialize_operation_store()
        lifecycle.initialize_execution_permits()
        self.account_ids = bulk_record_facts.seed_accounts( [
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

        with ExitStack() as boundaries, ThreadPoolExecutor(max_workers=1) as pool:
            # 只有指定逐项边界的故障用例回退，其他用例保留真实集合清理。
            if owner is settlements and method == "run_cleanup_once":
                boundaries.enter_context(patch.object(settlements, "cleanup_receipt_blocking", return_value=None))
            boundaries.enter_context(patch.object(owner, method, pause_once))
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
