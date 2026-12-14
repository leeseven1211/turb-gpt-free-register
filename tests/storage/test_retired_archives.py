"""退役任务的离线归档按精确关系清理，测试只使用临时目录和隔离 schema。"""

from __future__ import annotations
from tests.storage_support import retired_state_facts as retired_state

import gzip
import importlib
import json
import os
from pathlib import Path
import tempfile
from unittest.mock import patch

from tests.support_pg import PostgresTestCase
from tests.storage_support import retired_archives_transaction_facts1
from tests.storage.retired_archives_retiredarchivestests_cases1 import RetiredArchivesTestsCases1
from tests.storage.retired_archives_retiredarchivestests_cases2 import RetiredArchivesTestsCases2
from tests.storage.retired_archives_retiredarchivestests_cases3 import RetiredArchivesTestsCases3
from tests.storage.retired_archives_retiredarchivestests_cases4 import RetiredArchivesTestsCases4


class RetiredArchivesTests(
    RetiredArchivesTestsCases1,
    RetiredArchivesTestsCases2,
    RetiredArchivesTestsCases3,
    RetiredArchivesTestsCases4,
    PostgresTestCase,
):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()
        self.archive_root = self.root / "task-center-archives"
        self.archive_root.mkdir()
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {"TASK_RUN_LOG_ROOT": str(self.root), "TURB_LEGACY_LOG_ROOTS": "[]"}).start()

    def module(self):
        try:
            return importlib.import_module("core.storage.retired_archives")
        except ImportError:
            self.fail("缺少退役任务的离线归档清理实现")

    def archive(self, body, serial=1):
        path = self.archive_root / f"task-center-20261210T010203Z-{serial:08x}.json.gz"
        value = dict(version=1, created_at="2026-12-10T01:02:03Z", cutoff="2026-11-10", retention_days=30)
        value.update(body)
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, separators=(",", ":"))
        return path

    def read(self, path):
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)

    def schedule(self):
        return retired_archives_transaction_facts1.schedule_facts_1()

    def pending(self):
        return retired_state.archive_pending()
