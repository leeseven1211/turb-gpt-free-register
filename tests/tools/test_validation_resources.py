"""资源分级保守处理不明确的测试范围。"""
import json

import pytest

from tools import test_isolated as runner


OFFLINE = "tests/storage_support/test_isolation.py"
NORMAL = "tests/storage/test_record_store.py::QueryTests"
HEAVY = "tests/storage/test_orm_transactions.py"


@pytest.mark.parametrize("args, expected", [
    ([OFFLINE], "offline"),
    (["--", "./" + NORMAL, "-k", "lookup", "-q"], "normal"),
    ([NORMAL + "::test_archived_filter_and_default_ordering"], "normal"),
    (["tests/storage/test_record_store.py::PartialUpdateTests"], "normal"),
    ([OFFLINE, NORMAL, HEAVY], "heavy"),
    ([HEAVY, "tests/storage/test_email_inventory_indexes.py"], "exclusive"),
    (["tests/operations/test_settlement_recovery_postgres.py"], "exclusive"),
    (["tests/storage/test_record_store.py", "-k", "QueryTests"], "exclusive"),
    ([NORMAL, "-p", "any_plugin"], "exclusive"),
    ([NORMAL, "tests/"], "exclusive"),
    ([], "exclusive"),
])
def test_resource_class(args, expected):
    from tools.local_validation.resources import classify_targets
    assert classify_targets(args) == expected


def test_scheduled_dry_run_is_not_queued(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setattr(runner, "__file__", str(tmp_path / "tools/test_isolated.py"))
    monkeypatch.setenv("TURB_VALIDATION_PARENT", "1")
    assert runner.main(["--local-schedule", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out)["ok"]
    assert not (tmp_path / ".turb-validation-locks").exists()


def test_nested_execution_rejected_before_probe(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "__file__", str(tmp_path / "tools/test_isolated.py"))
    monkeypatch.setenv("TURB_VALIDATION_PARENT", "1")
    monkeypatch.setattr(runner, "_probe_database", lambda env: pytest.fail("不应探库"))
    assert runner.main(["--local-schedule", "--", NORMAL]) == 2
