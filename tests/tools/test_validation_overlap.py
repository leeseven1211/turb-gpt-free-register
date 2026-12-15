"""重复启动只是待核对的线索，任何一次都必须实际执行。"""
from dataclasses import replace
import json
import os
import subprocess

import pytest

from tools.local_validation import overlap, timing

A = "tests/unit/test_sample.py"
B = "tests/unit/test_other.py"
NODE = A + "::TestSample::test_case"
SHA = "a" * 40


def summary(index, args=(A,), **changes):
    scopes, filters = timing.fingerprint(args)
    item = timing.RunSummary(
        run_id=f"{index:032x}", profile="all", status="completed", exit_code=0,
        started_ms=index * 100, ended_ms=index * 100 + 80, revision=SHA,
        dirty=False, scopes=scopes, filters=filters,
    )
    return replace(item, **changes)


def reasons(*items):
    return [c.reason for c in overlap.find_candidates(items)]


def test_order_profile_and_filters_must_match():
    first = summary(1, (A, B))
    assert reasons(first, summary(2, (B, A))) == ["scope_overlap"]
    assert reasons(first, summary(2, (A, B), profile="default")) == []
    assert reasons(first, summary(2, (A, B, "-k", "changed"))) == []
    assert reasons(first, summary(2, ("--", "./" + A, B, "-q"))) == ["repeat"]
    assert reasons(summary(1, (A, "-k", "one")), summary(2, (A, "-k", "two"))) == []


def test_only_ancestor_or_matching_node_overlaps():
    assert reasons(summary(1), summary(2, (NODE,))) == ["scope_overlap"]
    assert reasons(summary(1, (NODE,)), summary(2, (NODE + "_second",))) == []
    assert reasons(summary(1), summary(2, (B,))) == []


@pytest.mark.parametrize("fields", [
    {"revision": "b" * 40}, {"revision": None}, {"dirty": True}, {"dirty": None},
    {"exit_code": 5, "status": "pytest_error"}, {"exit_code": 130, "status": "interrupted"},
    {"exit_code": 2, "status": "pytest_error"}, {"status": "dry_run"}, {"ended_ms": None},
])
def test_changed_unknown_or_incomplete_never_count_as_repeat(fields):
    assert reasons(summary(1), summary(2, **fields)) == []


@pytest.mark.parametrize("args", [(), ("tests/",), (A, "-p", "extra"), (A, "--collect-only"), ("../a.py",)])
def test_unsupported_arguments_are_unknown(args):
    assert reasons(summary(1, args), summary(2, args)) == []


def test_failure_and_retry_are_separate_from_repeats():
    failed = summary(2, status="pytest_error", exit_code=1)
    assert reasons(summary(3), failed, summary(1)) == ["green_then_red", "retry"]
    assert reasons(summary(1, ended_ms=210), failed) == ["concurrent"]


def test_interval_union_never_multiplies_overlapping_starts():
    rows = [summary(1, ended_ms=420), summary(2, ended_ms=370), summary(3, ended_ms=430)]
    report = overlap.aggregate(rows + [rows[0]])
    assert report["starts"] == 3 and report["concurrent_ms"] == 220
    assert report["counts"]["concurrent"] == 2
    assert report["blocking_ms"] is None


def test_worktrees_and_legacy_receipts(tmp_path, monkeypatch):
    monkeypatch.setattr(timing, "snapshot", lambda root: (SHA, False))
    for name in ("one", "two"):
        clock = timing.RunTiming(tmp_path / name, "all", True, [NODE, "-k", "private_value"])
        with clock.phase("pytest_process_ms"):
            pass
        clock.finish(0, "completed")
    directories = list(tmp_path.glob("*/logs/run/diagnostics/validation"))
    assert len(directories) == 2
    raw = next(directories[0].glob("*.json")).read_text()
    assert "private_value" not in raw and "test_sample" not in raw and "test_case" not in raw
    legacy = dict(version=1, run_id="f" * 32, profile="all", status="completed",
                  exit_code=0, pytest_process_ms=20)
    (directories[0] / "legacy.json").write_text(json.dumps(legacy))
    (directories[0] / "broken.json").write_text("{")
    report = overlap.read_report(directories + directories)
    assert report["starts"] == 3 and report["unknown"] == 1
    assert report["counts"] == {"repeat": 1}
    assert report["invalid"] == 1


def test_git_detects_dirty_fixture_and_different_commit(tmp_path):
    def git(*args):
        env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
        return subprocess.check_output(
            ["git", "-C", str(tmp_path), "-c", f"core.hooksPath={tmp_path / 'no-hooks'}", *args],
            stderr=subprocess.DEVNULL, env=env,
        )

    git("init", "-q")
    fixture = tmp_path / "conftest.py"
    fixture.write_text("# 初始")
    git("add", "conftest.py")
    commit = ("-c", "user.name=Example", "-c", "user.email=example@example.test",
              "-c", "commit.gpgsign=false", "commit", "-qm", "test: fixture")
    git(*commit)
    first, dirty = timing.snapshot(tmp_path)
    assert first and dirty is False
    fixture.write_text("# 修改")
    assert timing.snapshot(tmp_path) == (first, True)
    git("add", "conftest.py")
    git(*commit)
    assert timing.snapshot(tmp_path)[0] != first


def test_snapshot_changes_during_run_are_unknown(tmp_path, monkeypatch):
    snapshots = iter([(SHA, False), ("b" * 40, False)])
    monkeypatch.setattr(timing, "snapshot", lambda root: next(snapshots))
    clock = timing.RunTiming(tmp_path, "all", True, [A])
    clock.finish(0, "completed")
    assert json.loads(next(clock.directory.glob("*.json")).read_text())["revision"] is None


def test_real_pytest_still_runs_after_success(tmp_path, monkeypatch):
    from tools import test_isolated as runner

    monkeypatch.setattr(runner, "__file__", str(tmp_path / "tools/test_isolated.py"))
    monkeypatch.setattr(runner, "_probe_database", lambda env: None)
    monkeypatch.setattr(timing, "snapshot", lambda root: (SHA, False))
    path = tmp_path / A
    path.parent.mkdir(parents=True)
    path.write_text('from pathlib import Path\ndef test_check():\n    assert not Path("fail").exists()\n')
    args = ["--timing", "--profile", "all", "--", A, "-q"]
    assert runner.main(args) == 0
    (tmp_path / "fail").touch()
    assert runner.main(args) == 1
    report = overlap.read_report([tmp_path / "logs/run/diagnostics/validation"])
    assert report["starts"] == 2 and report["counts"] == {"green_then_red": 1}


def test_settlement_collection_switch_changes_selection(monkeypatch):
    monkeypatch.delenv("SETTLEMENT_DB_TESTS", raising=False)
    first = summary(1)
    monkeypatch.setenv("SETTLEMENT_DB_TESTS", "1")
    assert reasons(first, summary(2)) == []
