"""已保存诊断回归的日志、schema和原生存储装配。"""
from core.storage.operations import common, store
from tests.support_pg import PostgresTestCase


class DiagnosticReadFixture(PostgresTestCase):
    def setUp(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        from unittest.mock import patch
        from core import account_task_store
        from core.operations import run_log

        import os
        self.enterContext(patch.dict(os.environ, {'OPERATION_TASK_DB_SCHEMA': self.schema}))
        self.assertEqual(self.schema, common._schema_name())
        temp = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.object(run_log, "_LOG_ROOT", temp))
        self.enterContext(patch.object(run_log, "_TASK_LOG_ROOT", temp / "tasks"))
        self.enterContext(patch.object(account_task_store, "_SCHEMA", self.schema))
        self.enterContext(patch.object(account_task_store, "_READY_KEY", ""))
        store.reset_ready()
        store.init()
