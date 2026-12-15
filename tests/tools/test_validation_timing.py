"""隔离入口的计时不改变输出、退出码与拒绝连接的先后顺序。"""
import json
import os
import subprocess

import pytest

from tools import test_isolated as runner


@pytest.fixture
def reports(tmp_path, monkeypatch):
    monkeypatch.setattr(runner, "__file__", str(tmp_path / "tools/test_isolated.py"))
    monkeypatch.setenv("DATABASE_URL", "postgresql://local:secret@127.0.0.1/turb_test")
    monkeypatch.setenv("TURB_DB_SCHEMA", "test_clock")
    return tmp_path / "logs/run/diagnostics/validation"


def report(reports):
    path, = reports.glob("*.json")
    raw = path.read_text()
    assert "secret" not in raw and "test_clock" not in raw and "turb_test" not in raw
    data = json.loads(raw)
    assert path.stem == data["run_id"]
    assert data["version"] == 1 and data["queue_ms"] == 0
    assert data["total_ms"] >= 0
    if os.name == "posix":
        assert path.stat().st_mode & 0o077 == 0
    return data


def test_dry_run_has_one_json_and_no_probe(reports, capsys):
    assert runner.main(["--dry-run"]) == 0
    baseline = json.loads(capsys.readouterr().out)
    assert baseline["ok"] and not reports.exists()
    assert runner.main(["--timing", "--dry-run"]) == 0
    assert json.loads(capsys.readouterr().out) == baseline
    data = report(reports)
    assert data["status"] == "dry_run" and data["exit_code"] == 0
    assert data["scan_ms"] >= 0 and data["probe_ms"] is data["pytest_process_ms"] is None


def test_rejected_target_is_not_probed(reports):
    assert runner.main(["--timing", "--schema", "public"]) == 2
    data = report(reports)
    assert data["status"] == "environment_error" and data["exit_code"] == 2
    assert data["scan_ms"] is data["probe_ms"] is data["pytest_process_ms"] is None


def test_probe_failure_never_runs_pytest(reports, monkeypatch):
    def unavailable(env):
        raise runner.TestEnvironmentError("探库失败")

    monkeypatch.setattr(runner, "_probe_database", unavailable)
    assert runner.main(["--timing"]) == 2
    data = report(reports)
    assert data["status"] == "probe_error" and data["probe_ms"] >= 0
    assert data["pytest_process_ms"] is None


@pytest.mark.parametrize("rc", [0, 1, 5])
def test_child_result_and_args_preserved(reports, monkeypatch, capsys, rc):
    monkeypatch.setattr(runner, "_probe_database", lambda env: None)
    seen = []

    def complete(cmd, **kwargs):
        seen.append(cmd[3:])
        return subprocess.CompletedProcess(cmd, rc)

    monkeypatch.setattr(subprocess, "run", complete)
    args = ["--profile", "all", "--", "tests/demo.py::test_secret", "-k", "secret"]
    for flags in ([], ["--timing"]):
        assert runner.main(flags + args) == rc
        result = json.loads(capsys.readouterr().out)
        assert result.pop("elapsed_seconds") >= 0
        assert result == {"returncode": rc, "profile": "all"}
    assert seen == [args[3:], args[3:]]
    data = report(reports)
    assert data["exit_code"] == rc and data["profile"] == "all"
    assert data["pytest_process_ms"] >= 0


def test_cancel_propagates_and_records_interruption(reports, monkeypatch):
    def cancel(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(runner, "_probe_database", lambda env: None)
    monkeypatch.setattr(subprocess, "run", cancel)
    with pytest.raises(KeyboardInterrupt):
        runner.main(["--timing"])
    data = report(reports)
    assert data["status"] == "interrupted" and data["exit_code"] == 130


def test_write_error_keeps_original_failure(reports, capsys):
    reports.parent.mkdir(parents=True)
    reports.write_text("已有文件")
    assert runner.main(["--timing", "--schema", "public"]) == 2
    assert "计时" in capsys.readouterr().err
    assert reports.read_text() == "已有文件"


def test_failed_report_publish_cleans_staging_file(reports, monkeypatch):
    def reject(*args):
        raise OSError("无法发布")

    monkeypatch.setattr(os, "replace", reject)
    assert runner.main(["--timing", "--dry-run"]) == 0
    assert not list(reports.iterdir())
