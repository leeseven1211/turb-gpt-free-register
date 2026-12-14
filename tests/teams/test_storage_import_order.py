"""单独加载 Team 加入仓储时保持原兼容入口可用。"""
import subprocess
import sys

import pytest


@pytest.mark.parametrize("module", [
    "joins",
    "join_invitations",
    "join_members",
    "join_receipts",
    "join_requests",
    "join_snapshots",
    "work_unit",
    "unit_reads",
    "unit_writes",
    "unit_tasks",
    "snapshots",
    "errors",
    "schema_tables",
    "schema_workflow",
    "schema_indexes",
])
def test_join_storage_can_be_imported_first(module):
    command = (
        "import importlib, sys;"
        "package = 'core.storage.teams.';"
        "importlib.import_module(package + sys.argv[1]);"
        "repository = importlib.import_module(package + 'repository');"
        "joins = importlib.import_module(package + 'joins');"
        "assert repository.get_join_request is joins.get_join_request"
    )
    result = subprocess.run(
        [sys.executable, "-c", command, module],
        capture_output=True, text=True, timeout=15,
    )
    assert result.returncode == 0, result.stderr
