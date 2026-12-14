"""存储拆分辅助模块首次导入时仍能绑定唯一兼容门面。"""
import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize("module", [
    "postgres_connections", "postgres_guards", "legacy_snapshots",
    "legacy_job_projection", "legacy_domain_exports", "accounts.manual_import_materials",
    "registration.bulk_retry_commands", "registration.retry_followup_queries",
    "registration.retry_followup_candidates", "registration.retry_followup_commands",
    "retired_files", "retired_commands", "retired_relations",
    "retired_archive_stream", "retired_archive_paths", "retired_archive_index",
])
def test_storage_helper_can_be_imported_first(module):
    result = subprocess.run(
        [sys.executable, "-B", "-c", (
            "import importlib; importlib.import_module('core.storage.' + "
            "__import__('sys').argv[1]); from core import db; "
            "from core.storage import db_legacy; assert db is db_legacy"
        ), module],
        env={**os.environ, "PYTHON_DOTENV_DISABLED": "1"},
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, result.stderr
