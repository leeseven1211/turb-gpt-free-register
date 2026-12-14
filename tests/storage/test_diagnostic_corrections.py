"""历史更正、撤销与来源变化的真实事务回归。"""

from __future__ import annotations

import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import diagnostic_corrections_transaction_facts1
from tests.storage.diagnostic_corrections_diagnosticcorrectionstoretests_cases1 import (
    DiagnosticCorrectionStoreTestsCases1,
)
from tests.storage.diagnostic_corrections_diagnosticcorrectionstoretests_cases2 import (
    DiagnosticCorrectionStoreTestsCases2,
)


MESSAGE = "原 Authenticator 激活结果尚未确认，已保留原密钥"


class DiagnosticCorrectionStoreTests(
    DiagnosticCorrectionStoreTestsCases1, DiagnosticCorrectionStoreTestsCases2, PostgresTestCase
):
    def setUp(self):
        from core import account_task_store
        from core.operations import bulk_mutation_worker as worker, task_gateway, run_log, concurrency

        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.assertEqual(common._schema_name(), self.schema)
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        for name in ("_DEFINITIONS", "_HANDLERS"):
            self.enterContext(patch.dict(getattr(worker, name)))
        for name in (
            "_DISPATCH_HANDLERS",
            "_DISPATCH_CAPACITY_HANDLERS",
            "_OPERATION_HANDLERS",
            "_OPERATION_ACTIONS",
            "_OPERATION_ACTION_SOURCES",
            "_OPERATION_HANDLER_ALLOWLISTS",
        ):
            self.enterContext(patch.dict(getattr(task_gateway, name)))
        self.enterContext(patch.dict(concurrency._ALIASES))
        self.enterContext(patch.object(worker, "_RUNTIME_REGISTERED", worker._RUNTIME_REGISTERED))
        root = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", root / "tasks"))
        store.reset_ready()
        store.init()

    def seed(self, *, diagnostic=None):
        task = store.create_runtime_task(
            task_type="twofa_setup", account_id=None, email="correction@example.test", trigger="test"
        )
        run_id = int(task["run"]["id"])
        store.claim_run(run_id, execution_id=f"execution-{run_id}", worker_pid=123)
        store.finish_run(
            run_id,
            status="failed",
            error=MESSAGE,
            result_summary={
                "cause_code": "account_action_request_unknown",
                "mutation_submitted": False,
                "remote_receipt_state": "unknown",
                "message": MESSAGE,
            },
            diagnostic=diagnostic,
            execution_id=f"execution-{run_id}",
        )
        return run_id

    def proposal(self, run_id):
        return diagnostic_corrections_transaction_facts1.proposal_facts_1(run_id)

    def apply(self, proposal, key):
        return diagnostic_corrections_transaction_facts1.apply_facts_2(key, proposal)

    def execute_manifest(self, manifest, key):
        from core.operations import diagnostic_maintenance as maintenance, bulk_mutation_worker as worker, task_gateway

        with patch.object(task_gateway, "notify_dispatch"):
            submitted = maintenance.apply_manifest(manifest, idempotency_key=key)
        execution = "test-" + key
        run = store.claim_run(submitted["run_id"], execution_id=execution, worker_pid=123)
        return worker._handle_claimed_bulk_mutation(task_gateway.OperationHandlerContext(run, execution_id=execution))
