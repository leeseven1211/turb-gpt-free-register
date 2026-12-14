"""独立审查 fix1：真实绕行、公开目录和默认分支可信来源。"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from tests.architecture.test_storage_access import invoke, write
from tests.architecture.test_storage_access_ci import commit, git, install, repository, run
from tests.tools.test_ci_workflow import run_script, step_script
from tools.ci.storage_access import scan
from tools.ci.storage_access.api_catalog import CatalogError, generate

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize("source,rule", [
    ("from ..storage.records import list_rows\nlist_rows('accounts')", "database-internal"),
    ("from tests.storage_support import fixtures\nfixtures.prepare()", "test-storage-in-production"),
    ("from core import db\ndb.get_account(1)", "compatibility-api"),
    ("from core.db import get_account as read\nread(1)", "compatibility-api"),
    ("from core.storage.accounts.bulk_submission import submission_transaction as scope\nwith scope() as tx:\n tx.execute('SELECT 1')", "raw-db-handle"),
    ("import subprocess\nscript = 'import psycopg; psycopg.connect()'\ncommand = ['python', '-c', script]\nsubprocess.run(command)", "embedded-database"),
    ("from core.storage import records\noperation = getattr(records, action)\noperation()", "dynamic-db-access"),
])
def test_independent_review_bypasses(tmp_path, source, rule):
    write(tmp_path, source, "core/accounts/service.py")
    assert rule in {item.rule for item in scan(tmp_path)}


@pytest.mark.parametrize("source", [
    "def page(cursor=None):\n return service.list_page(cursor=cursor)",
    "def page(cursor=None):\n return service.list_page(cursor)",
    "import importlib\ndef load(module_name):\n return getattr(importlib.import_module(module_name), 'business_handler')",
    "from importlib import import_module\nmod = import_module('core.kernels.sample')\nmod.run()",
])
def test_business_cursor_and_dynamic_plugins_have_no_database_capability(tmp_path, source):
    write(tmp_path, source)
    assert scan(tmp_path) == []


def test_raw_yield_cannot_be_registered_or_disguised_as_reexport(tmp_path):
    write(tmp_path, "from contextlib import contextmanager\n@contextmanager\ndef scope():\n with other._connect() as hidden:\n  yield hidden\n", "core/storage/sample.py")
    write(tmp_path, "from .sample import scope as renamed\n", "core/storage/exports.py")
    for module, name in (("core.storage.sample", "scope"), ("core.storage.exports", "renamed")):
        with pytest.raises(CatalogError, match="返回原始句柄"):
            generate(tmp_path, {module: [name]})


def test_maintenance_reproduces_reviewed_catalog_and_reports_missing_symbol(tmp_path):
    folder = tmp_path / "tools/ci/storage_access"
    folder.mkdir(parents=True)
    write(tmp_path, "def find_account(account_id):\n return {'id': account_id}\n", "core/storage/accounts/example.py")
    manifest = {"version": 1, "modules": {"core.storage.accounts.example": ["find_account"]}}
    (folder / "reviewed_api.json").write_text(json.dumps(manifest))
    entry = ROOT / "tools/ci/generate_storage_api.py"
    command = [sys.executable, "-B", str(entry), "--root", str(tmp_path)]
    assert subprocess.run([*command, "--write"], capture_output=True).returncode == 0
    before = (folder / "public_api.json").read_bytes()
    assert subprocess.run(command, capture_output=True).returncode == 0
    assert (folder / "public_api.json").read_bytes() == before
    write(tmp_path, "def changed():\n return None\n", "core/storage/accounts/example.py")
    result = invoke(tmp_path, "--strict")
    assert result.returncode == 2
    assert "core.storage.accounts.example.find_account" in result.stderr
    assert "符号不存在" in result.stderr


@pytest.mark.parametrize("event,before", [("push", "0" * 40), ("workflow_dispatch", "")])
def test_workflow_first_branch_push_and_manual_use_default_branch(tmp_path, event, before):
    root, _ = repository(tmp_path)
    # 默认分支 runner 是可信回执桩；功能分支的 runner 故意失败。
    trusted_runner = root / "tools/ci/run_storage_guard.py"
    trusted_runner.write_text("from pathlib import Path\nimport sys\nPath('trusted-capture').write_text(sys.argv[-1])\n")
    default = commit(root)
    git(root, "update-ref", "refs/remotes/origin/main", default)
    trusted_runner.write_text("raise SystemExit(99)\n")
    feature = commit(root)
    script = step_script("plan", "storage")
    result = run_script(script, root, EVENT_NAME=event, BEFORE_SHA=before, BASE_SHA="", DEFAULT_BRANCH="main")
    assert result.returncode == 0, result.stderr
    assert (root / "trusted-capture").read_text() == default
    assert default != feature


def test_first_introduction_can_be_strict_without_historical_baseline(tmp_path):
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-q")
    git(root, "config", "user.email", "fixture@example.invalid")
    git(root, "config", "user.name", "fixture")
    (root / "service.py").write_text("pass\n")
    base = commit(root)
    install(root)
    (root / "tools/ci/storage_access/baseline.json").unlink()
    assert run(root, base).returncode == 0
    (root / "service.py").write_text("import psycopg\n")
    assert run(root, base).returncode == 1


def test_isolated_launcher_probe_is_an_exact_capability_not_a_module_exception(tmp_path):
    allowed = "from tests.storage_support.isolated_probe import probe_database as probe\nprobe()\n"
    launcher = write(tmp_path, allowed, "tools/test_isolated.py")
    assert scan(tmp_path) == []
    launcher.write_text(allowed + "from tests.storage_support import other\nother.prepare()\n")
    assert "test-storage-in-production" in {row.rule for row in scan(tmp_path)}
    launcher.unlink()
    for source in (allowed, "from tools.test_isolated import _probe_database\n_probe_database()\n"):
        write(tmp_path, source, "tools/other.py")
        assert "test-storage-in-production" in {row.rule for row in scan(tmp_path)}


def test_optional_private_connection_parameter_does_not_hide_returned_handle(tmp_path):
    write(tmp_path, "def scope(*, conn=None):\n return conn\n", "core/storage/sample.py")
    with pytest.raises(CatalogError, match="返回原始句柄"):
        generate(tmp_path, {"core.storage.sample": ["scope"]})


def test_direct_return_of_factory_cannot_be_public(tmp_path):
    write(tmp_path, "def scope():\n return pg.connect()\n", "core/storage/sample.py")
    with pytest.raises(CatalogError, match="返回原始句柄"):
        generate(tmp_path, {"core.storage.sample": ["scope"]})


@pytest.mark.parametrize("source", [
    "def with_cursor(callback):\n with pg.connect() as conn:\n  callback(conn)\n",
    "from sqlalchemy.orm import Session as S\ndef open_session():\n return S()\n",
    "from core.storage.orm.models import Account\ndef read_account():\n return Account()\n",
])
def test_public_facade_cannot_return_session_model_or_hand_raw_handle_to_callback(tmp_path, source):
    write(tmp_path, source, "core/storage/sample.py")
    import ast
    name = next(node.name for node in ast.parse(source).body if isinstance(node, ast.FunctionDef))
    with pytest.raises(CatalogError):
        generate(tmp_path, {"core.storage.sample": [name]})


def test_trusted_nonempty_history_can_be_removed_only_when_current_tree_is_strictly_clean(tmp_path):
    root, _ = repository(tmp_path)
    base = commit(root)
    (root / "service.py").write_text("pass\n")
    (root / "tools/ci/storage_access/baseline.json").unlink()
    assert run(root, base).returncode == 0
    (root / "service.py").write_text("import psycopg\n")
    assert run(root, base).returncode == 1


def test_benchmark_can_reuse_pure_isolation_validation(tmp_path):
    write(tmp_path, "from tools.test_isolated import validate_test_database_url\nvalidate_test_database_url(candidate)\n", "tools/benchmarks/sample.py")
    assert scan(tmp_path) == []
