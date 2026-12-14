"""批量终止的HTTP、原生目标和执行上下文装配。"""
from __future__ import annotations
import importlib
import logging
import uuid
from unittest.mock import patch
from flask import Flask
from core.operations import task_gateway
from core.storage.operations import bulk_mutations as commands, legacy_task_store, runtime, schema
from tests.support_pg import PostgresTestCase
from tests.storage_support import operations_account_facts as account_fixture
from webui.routes.operations import create_operations_blueprint
from webui.runtime import WebUIContext
from tests.storage_support import record_fixtures


class BulkTerminateFixture(PostgresTestCase):
    def setUp(self):
        account_fixture.initialize_records()
        self.enterContext(patch.object(legacy_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(legacy_task_store, "_READY_KEY", ""))
        legacy_task_store.init()
        schema.init_operation_schema()
        commands.init()
        self.enterContext(patch.object(task_gateway, "notify_dispatch"))
        task_gateway.register_operation_actions(
            "fixture_terminate", terminate_handler=task_gateway.default_operation_terminate,
            source_systems=("native_operations",),
        )
        app = Flask(__name__)
        app.register_blueprint(create_operations_blueprint(WebUIContext(app, logging.getLogger(__name__))))
        self.client = app.test_client()


    @staticmethod
    def service():
        return importlib.import_module("core.operations.bulk_terminate_command")


    def target(
        self, *, remote_unknown=False, parent_task_id=None, task_type="fixture_terminate",
        source_system="native_operations",
    ):
        account_id = record_fixtures.create_account( {"email": f"target-{uuid.uuid4().hex}@example.test"})
        task = runtime.create_runtime_task(
            task_type=task_type, account_id=account_id, email="fixture@example.test",
            parent_task_id=parent_task_id, source_system=source_system,
            data={"remote_intent": {"kind": "remote_write", "receipt_state": "started"}} if remote_unknown else {},
        )
        run = runtime.claim_run(task["run"]["id"], execution_id=f"target-{task['id']}", worker_pid=123)
        self.assertEqual("running", run["status"])
        return task


    def submit(self, ids, key="terminate-request"):
        response = self.client.post(
            "/api/operations/bulk", json={"action": "terminate", "task_ids": ids},
            headers={"Idempotency-Key": key},
        )
        self.assertEqual(202, response.status_code)
        return response.get_json()


    def claim(self, accepted, name="bulk-worker"):
        service = self.service()
        service.register_worker()
        run = runtime.claim_run(int(accepted["run_id"]), execution_id=name, worker_pid=456)
        return task_gateway.OperationHandlerContext(run, execution_id=name)
