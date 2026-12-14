"""统一任务诊断的迁移和原子终态写入。"""

import os
from unittest import TestCase
from unittest.mock import patch

from core.storage.operations import common, permits
from tests.support_pg import PostgresTestCase
from tests.storage_support import operation_diagnostics_scenario
from tests.storage.operation_diagnostics_diagnosticmigrationtests_cases1 import DiagnosticMigrationTestsCases1
from tests.storage.operation_diagnostics_terminaldiagnostictests_cases1 import TerminalDiagnosticTestsCases1
from tests.storage.operation_diagnostics_terminaldiagnostictests_cases2 import TerminalDiagnosticTestsCases2
from tests.storage.operation_diagnostics_migrationtargetguardtests_cases1 import MigrationTargetGuardTestsCases1
from tests.storage.operation_diagnostics_finalevidencesourcetests_cases1 import FinalEvidenceSourceTestsCases1


class DiagnosticMigrationTests(DiagnosticMigrationTestsCases1, PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        self.domain_id = permits._settlement_domain().domain_id
        self.runs = common._table("operation_runs")
        self.version_table = common._table("operation_schema_migrations")
        operation_diagnostics_scenario.setUp_database_5(self.domain_id)

    def versions(self):
        return operation_diagnostics_scenario.versions_database_1(self.domain_id)

    def diagnostic_columns(self):
        return operation_diagnostics_scenario.diagnostic_columns_database_1(self.schema)


class TerminalDiagnosticTests(TerminalDiagnosticTestsCases1, TerminalDiagnosticTestsCases2, PostgresTestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OPERATION_TASK_DB_SCHEMA": self.schema}))
        import tempfile
        from pathlib import Path
        from core import account_task_store, operation_task_store
        from core.operations import run_log

        self.store = operation_task_store
        log_root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", log_root))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", log_root / "tasks"))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        self.store.reset_ready()
        self.store.init()

    def claim(self):
        task = self.store.create_runtime_task(
            task_type="twofa_setup", account_id=None, email="diagnostic@example.test", trigger="test"
        )
        run_id = int(task["run"]["id"])
        self.store.claim_run(run_id, execution_id=f"execution-{run_id}", worker_pid=123)
        return run_id

    def finish(self, run_id, **kwargs):
        return self.store.finish_run(
            run_id,
            status="attention_required",
            error="原有业务错误",
            result_summary={"cause_code": "account_action_request_unknown"},
            execution_id=f"execution-{run_id}",
            **kwargs,
        )

    def observation(self, run_id):
        return {
            "primary": {
                "reason_code": "twofa_prior_activation_unconfirmed",
                "location": {"step_id": "set_twofa", "stage": "twofa", "operation": "twofa_candidate_check"},
                "evidence": {"source": "structured", "refs": [{"kind": "run_result", "run_id": str(run_id)}]},
            },
            "actions": [
                {
                    "operation": "mfa_activate",
                    "submission": "not_submitted",
                    "response": "not_applicable",
                    "business_result": "not_applicable",
                    "local_result": "not_attempted",
                }
            ],
        }


class MigrationTargetGuardTests(MigrationTargetGuardTestsCases1, TestCase):
    pass


class FinalEvidenceSourceTests(FinalEvidenceSourceTestsCases1, TestCase):
    pass
