"""统一观察测试的隔离日志与历史任务schema装配。"""
from pathlib import Path
import tempfile
from unittest.mock import patch
from core import operation_task_store
from core.operations import run_log as task_run_log
from core.storage.operations import legacy_task_store
from tests.support_pg import PostgresTestCase


class TaskObservationFixture(PostgresTestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        root = Path(self.directory.name)
        self.patches = [
            patch.object(task_run_log, "_LOG_ROOT", root),
            patch.object(task_run_log, "_TASK_LOG_ROOT", root / "tasks"),
            patch.object(legacy_task_store, "_SCHEMA", self.schema),
        ]
        for item in self.patches:
            item.start()
        legacy_task_store.init()
        operation_task_store.reset_ready()
        operation_task_store.init()


    def tearDown(self):
        fixture = getattr(self, "settlement_fixture", None)
        if fixture is not None:
            fixture.close()
        task_run_log.clear_current_context()
        for item in reversed(self.patches):
            item.stop()
        self.directory.cleanup()
