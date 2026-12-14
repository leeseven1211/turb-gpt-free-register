"""历史清单只读预览、审批内容校验及原批量任务的崩溃恢复。"""

import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase
from tests.storage_support import diagnostic_legacy_sources as legacy_sources
from tests.storage_support import diagnostic_manifest_execution_scenario
from tests.storage.diagnostic_manifest_execution_diagnosticmanifestexecutiontests_cases1 import (
    DiagnosticManifestExecutionTestsCases1,
)
from tests.storage.diagnostic_manifest_execution_diagnosticmanifestexecutiontests_cases2 import (
    DiagnosticManifestExecutionTestsCases2,
)


class DiagnosticManifestExecutionTests(
    DiagnosticManifestExecutionTestsCases1, DiagnosticManifestExecutionTestsCases2, PostgresTestCase
):
    def setUp(self):
        from core import account_task_store
        from core.operations import bulk_mutation_worker as worker, task_gateway, run_log, concurrency

        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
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

    def seed(self, count=1):
        return diagnostic_manifest_execution_scenario.seed_database_1(count)

    def count(self, table):
        return legacy_sources.count_diagnostic_records(table)

    @contextmanager
    def without_legacy_sources(self):
        self.assertEqual(common._schema_name(), self.schema)
        with legacy_sources.hidden_legacy_sources() as sources:
            yield
            for relation in sources.relation_names():
                self.assertIsNone(relation)
