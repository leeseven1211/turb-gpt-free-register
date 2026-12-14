"""MigrationTargetGuardTests 的分组测试；原测试类保留收集身份和生命周期。"""

import os
from unittest.mock import patch
from core.storage.operations import common


class MigrationTargetGuardTestsCases1:
    def test_test_process_rejects_foreign_operation_schema_before_connect(self):
        from tools.migrations.migrate_operation_diagnostics import migrate

        for operation_schema in ("public", "other_workspace"):
            with (
                self.subTest(operation_schema=operation_schema),
                patch.dict(
                    os.environ,
                    {
                        "TURB_DB_SCHEMA": "test_synthetic_scope",
                        "OPERATION_TASK_DB_SCHEMA": operation_schema,
                    },
                ),
                patch.object(common, "_connect", side_effect=AssertionError("测试不得打开此连接")),
            ):
                with self.assertRaisesRegex(RuntimeError, "OPERATION_TASK_DB_SCHEMA"):
                    migrate("apply")
