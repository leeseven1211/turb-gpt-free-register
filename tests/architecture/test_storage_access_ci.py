"""零宽限门禁的可信提交、首引入与篡改回归。"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "tools/ci/run_storage_guard.py"


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-qm", "fixture")
    return git(root, "rev-parse", "HEAD")


def install(root):
    paths = [ROOT / "tools/ci/check_storage_access.py", RUNNER, *(ROOT / "tools/ci/storage_access").glob("*.py")]
    for path in paths:
        target = root / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    (root / "tools/ci/storage_access/special_sql_operations.json").write_text(json.dumps({"version": 1, "operations": []}))
    for name in ("public_api.json", "reviewed_api.json"):
        (root / "tools/ci/storage_access" / name).write_text(json.dumps({"version": 1, "modules": {}}))


def repository(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "fixture")
    (root / "service.py").write_text("pass\n")
    base = commit(root)
    install(root)
    return root, base


def run(root, ref):
    return subprocess.run([sys.executable, "-B", str(RUNNER), "--root", str(root), "--trusted-ref", ref],
                          capture_output=True, text=True)


def test_first_introduction_requires_zero_findings(tmp_path):
    root, base = repository(tmp_path)
    assert run(root, base).returncode == 0
    (root / "service.py").write_text("import psycopg\n")
    assert run(root, base).returncode == 1


def test_existing_trusted_checker_catches_modified_scanner(tmp_path):
    root, _ = repository(tmp_path)
    base = commit(root)
    (root / "service.py").write_text("import psycopg\n")
    (root / "tools/ci/storage_access/__init__.py").write_text("def scan(root):\n return []\n")
    assert run(root, base).returncode == 1


def test_invalid_trusted_reference_fails(tmp_path):
    root, _ = repository(tmp_path)
    assert run(root, "0" * 40).returncode == 2


def test_baseline_options_are_removed_and_cannot_add_a_grace_period(tmp_path):
    root, base = repository(tmp_path)
    (root / "baseline.json").write_text('{"version": 1, "entries": []}')
    assert run(root, base).returncode == 0
    command = [sys.executable, str(root / "tools/ci/check_storage_access.py"), "--root", str(root)]
    for flag in ("--baseline", "--trusted-baseline", "--shrink-baseline"):
        assert subprocess.run([*command, flag], capture_output=True).returncode == 2
