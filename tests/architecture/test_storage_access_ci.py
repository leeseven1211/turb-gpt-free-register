"""可信 Git 基线的引导、收缩和扫描器篡改回归。"""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import sys

from tools.ci.storage_access import scan
from tools.ci.storage_access.model import payload

ROOT = Path(__file__).resolve().parents[2]
RUNNER = ROOT / "tools/ci/run_storage_guard.py"
BASELINE = "tools/ci/storage_access/baseline.json"


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()


def commit(root):
    git(root, "add", "-A")
    git(root, "commit", "-qm", "fixture")
    return git(root, "rev-parse", "HEAD")


def install(root):
    for path in [ROOT / "tools/ci/check_storage_access.py", RUNNER,
                 *(ROOT / "tools/ci/storage_access").glob("*.py"),
                 ROOT / "tools/ci/storage_access/public_api.json"]:
        target = root / path.relative_to(ROOT)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    (root / "tools/ci/storage_access/public_api.json").write_text(json.dumps({"version": 1, "modules": {}}))
    (root / BASELINE).write_text(json.dumps(payload(scan(root))))


def repository(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "fixture")
    (root / "service.py").write_text("import psycopg\n")
    base = commit(root)
    install(root)
    return root, base


def run(root, ref):
    return subprocess.run([sys.executable, "-B", str(RUNNER), "--root", str(root), "--trusted-ref", ref],
                          capture_output=True, text=True)


def test_bootstrap_uses_git_object_and_does_not_accept_worktree_as_history(tmp_path):
    root, base = repository(tmp_path)
    assert run(root, base).returncode == 0
    (root / "service.py").write_text("import psycopg\nimport sqlite3\n")
    (root / BASELINE).write_text(json.dumps(payload(scan(root))))
    assert run(root, base).returncode != 0


def test_existing_trusted_checker_catches_modified_scanner_and_allows_only_shrink(tmp_path):
    root, _ = repository(tmp_path)
    base = commit(root)
    (root / "service.py").write_text("pass\n")
    (root / BASELINE).write_text(json.dumps(payload(scan(root))))
    assert run(root, base).returncode == 0
    reduced = commit(root)
    (root / "service.py").write_text("import psycopg\n")
    (root / "tools/ci/storage_access/__init__.py").write_text("def scan(root):\n return []\n")
    assert run(root, reduced).returncode != 0


def test_invalid_trusted_ref_and_missing_current_baseline_fail(tmp_path):
    root, base = repository(tmp_path)
    assert run(root, "0" * 40).returncode != 0
    (root / BASELINE).unlink()
    assert run(root, base).returncode == 1


def test_final_empty_trusted_baseline_can_be_removed(tmp_path):
    root, _ = repository(tmp_path)
    (root / "service.py").write_text("pass\n")
    (root / BASELINE).write_text(json.dumps(payload(scan(root))))
    base = commit(root)
    (root / BASELINE).unlink()
    assert run(root, base).returncode == 0
    (root / "service.py").write_text("import psycopg\n")
    assert run(root, base).returncode != 0
