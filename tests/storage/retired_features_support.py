"""退役测试共用的旧版业务表、样本及文件清理环境。"""

from __future__ import annotations

import importlib
import os
from pathlib import Path
import tempfile
from unittest.mock import patch


from tests.support_pg import PostgresTestCase
from tests.storage_support import retired_features_support_legacy_facts1
from tests.storage_support import retired_features_support_transaction_facts1


class RetiredFeaturesFixture(PostgresTestCase):
    def migration(self):
        try:
            return importlib.import_module("core.storage.retired_features")
        except ImportError:
            self.fail("缺少已授权退役模块的精准清理迁移")

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.addCleanup(patch.stopall)
        patch.dict(
            os.environ,
            {
                "TASK_RUN_LOG_ROOT": str(self.root),
                "TURB_LEGACY_LOG_ROOTS": "[]",
                "OPERATION_TASK_DB_SCHEMA": self.schema,
                "ACCOUNT_TASK_DB_SCHEMA": self.schema,
            },
        ).start()
        retired_features_support_legacy_facts1.setUp_statement_1()
        self.retired_log = self.root / "retired.jsonl"
        self.keep_log = self.root / "keep.jsonl"
        self.retired_log.write_text("待删日志", encoding="utf-8")
        self.keep_log.write_text("保留日志", encoding="utf-8")
        retired_features_support_legacy_facts1.setUp_statement_2()
        retired_features_support_legacy_facts1.setUp_statement_3((str(self.retired_log),))
        retired_features_support_legacy_facts1.setUp_statement_4((str(self.keep_log),))

    def apply(self):
        retired_features_support_transaction_facts1.apply_facts_1()
