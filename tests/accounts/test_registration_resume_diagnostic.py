"""旧注册续跑包装的实际 handler、结算与公开读取保持同一份诊断。"""
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from flask import Flask

from core import account_task_store, operation_task_store
from core.accounts import operation_handlers
from core.operations import run_log, task_gateway
from core.registration import service
from core.storage.operations import common
from tests.support_pg import PostgresTestCase
from tests.support_settlement import install_native_settlement_fixture
from webui import runtime as web_runtime
from webui.routes import operations


class RegistrationResumeDiagnosticRoundTripTests(PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(self.schema, common._schema_name())
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        account_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        self.addCleanup(run_log.clear_current_context)
        app = Flask(__name__)
        app.register_blueprint(operations.create_operations_blueprint(
            web_runtime.WebUIContext(app, logging.getLogger(__name__)),
        ))
        self.client = app.test_client()

    def test_all_wrapper_exits_persist_current_reason_without_claiming_child_success(self):
        fixture = install_native_settlement_fixture(self)
        self.enterContext(patch.dict(task_gateway._OPERATION_HANDLERS, {
            "registration_resume": operation_handlers.handle_native_registration_resume,
        }))
        for mode, expected_status, expected_reason in (
            ("missing", "failed", "registration_resume_source_missing"),
            ("exception", "failed", "registration_resume_dispatch_failed"),
            ("rejected", "failed", "future_dispatch_rejection"),
            ("accepted", "partial_success", "registration_resume_handoff_pending"),
        ):
            with self.subTest(mode=mode):
                task = operation_task_store.create_runtime_task(
                    task_type="registration_resume", account_id=None, email="", trigger="test",
                    data={} if mode == "missing" else {"source_job_id": 91},
                )
                run_id = task["run"]["id"]
                response = ({"ok": False, "error_code": "future_dispatch_rejection", "error": "合成入队拒绝"}
                            if mode == "rejected" else {"ok": True, "job": {"id": 92}, "created": True})
                with patch.object(service, "retry_job", return_value=response,
                                  side_effect=RuntimeError("合成异常") if mode == "exception" else None) as retry:
                    task_gateway._execute_operation_handler("registration_resume", run_id)
                    fixture.wait_for_run_released(run_id)
                self.assertEqual(0 if mode == "missing" else 1, retry.call_count)
                row = operation_task_store.get_run(run_id)
                self.assertEqual(expected_status, row["status"])
                self.assertEqual(1, row["diagnostic_revision"])
                self.assertEqual(expected_reason, row["diagnostic"]["primary"]["reason_code"])
                self.assertEqual(str(run_id), row["diagnostic"]["scope"]["run_id"])
                public = self.client.get(f"/api/operations/{task['id']}")
                self.assertEqual(200, public.status_code)
                current = next(item for item in public.get_json()["task"]["runs"] if str(item["id"]) == str(run_id))
                self.assertEqual("ready", current["diagnostic_state"])
                self.assertEqual(row["diagnostic"], current["diagnostic"])
                if mode == "accepted":
                    self.assertTrue(row["result_summary"]["child_result_authoritative"])
                    self.assertEqual(1, row["diagnostic"]["aggregate"]["counts"]["pending"])
                    self.assertEqual(0, row["diagnostic"]["aggregate"]["counts"]["succeeded"])
