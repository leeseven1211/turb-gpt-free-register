"""存储归属的正反例及精确历史基线契约。"""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys

import pytest

from tools.ci.storage_access import scan
from tools.ci.storage_access.model import compare, payload, read_baseline

ROOT = Path(__file__).resolve().parents[2]
ENTRY = ROOT / "tools/ci/check_storage_access.py"


def write(root, text, name="core/service.py"):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


@pytest.mark.parametrize(("source", "rule"), [
    ("import psycopg as p\nalias: object = p\nalias.connect()", "database-internal"),
    ("import psycopg as driver\ndriver.connect('redacted')", "database-internal"),
    ("def run():\n from sqlalchemy.orm import Session as S\n return S()", "database-internal"),
    ("from core.storage import records as other\nother.list_rows(other.ACCOUNTS)", "generic-table-access"),
    ("from core.storage.records import list_rows as read\nread('accounts')", "generic-table-access"),
    ("from core.db import record_store as renamed\nrenamed.list_rows(renamed.ACCOUNTS)", "database-internal"),
    ("from core import record_store as renamed\nrenamed.list_rows('accounts')", "generic-table-access"),
    ("from core.storage.record_tables import ACCOUNTS as T\nrepo.read(T)", "database-internal"),
    ("def predicate(column):\n return f'{column} = %s'", "sql-text"),
    ("def predicate():\n return ('email = %s', ['redacted'])", "sql-text"),
    ("def run(where_sql):\n return repo.search(where_sql=where_sql)", "sql-capability"),
    ("def alias(conn):\n with conn.cursor() as hidden:\n  hidden.execute('SELECT 1')", "raw-db-handle"),
    ("def alias(conn):\n hidden = conn\n hidden.commit()", "raw-db-handle"),
    ("def callback(cursor):\n return cursor.execute('SELECT 1')", "raw-db-handle"),
    ("def run(conn):\n return repository.save('value', conn=conn)", "raw-db-handle"),
    ("import importlib as lib\nlib.import_module('psycopg').connect()", "database-internal"),
    ("import importlib\nimportlib.import_module(selected).connect()", "dynamic-db-access"),
    ("from core.storage import records\nf = records.list_rows\nf('accounts')", "generic-table-access"),
    ("from core.storage import records\ngetattr(records, selected)()", "dynamic-db-access"),
    ("from core.storage import records\ngetattr(records, 'list_rows')('accounts')", "generic-table-access"),
    ("import subprocess\nsubprocess.run(['python','-c','import psycopg; psycopg.connect()'])", "embedded-database"),
    ("from core.storage.accounts.repository import unknown_new_api\nunknown_new_api()", "storage-private-api"),
    ("from core.storage.orm.models import Account\nvalue = Account()", "database-internal"),
])
def test_illegal_python_forms(tmp_path, source, rule):
    write(tmp_path, source)
    findings = scan(tmp_path)
    assert rule in {item.rule for item in findings}
    assert all(len(item.fingerprint) == 64 and item.function for item in findings)


@pytest.mark.parametrize("source", [
    "from core.storage.accounts import get_account\nresult = get_account(1)",
    "class Task:\n def execute(self):\n  return 'done'\nTask().execute()",
    "def normalize(filters):\n return {k: v.strip() for k,v in filters.items()}",
    "def run(task):\n return task.execute()",
    "def page(cursor: dict | None):\n return service.page(cursor=cursor)",
    "def normalize(data):\n connection = data.get('connection')\n return isinstance(connection, dict)",
])
def test_legal_business_code(tmp_path, source):
    write(tmp_path, source)
    assert scan(tmp_path) == []


@pytest.mark.parametrize("path,source", [
    ("tools/data/nested.py", "import psycopg"),
    ("tools/deep/nested/check.sh", "python -c 'import psycopg; psycopg.connect()'"),
    (".github/workflows/query.yml", "run: psql --version"),
    ("tools/new.sql", "table_name_constraint;"),
    ("native/new/src/main.rs", "use rusqlite::Connection;"),
    ("tests/new/test_access.py", "import sqlite3"),
])
def test_tools_tests_and_foreign_sources_are_not_whitelisted(tmp_path, path, source):
    write(tmp_path, source, path)
    assert scan(tmp_path)


def test_storage_boundaries_only_allow_designated_implementation(tmp_path):
    for path in ("core/storage/example.py", "tests/storage_support/example.py"):
        write(tmp_path, "import psycopg", path)
    assert scan(tmp_path) == []
    write(tmp_path, "import psycopg", "tools/storage/example.py")
    assert scan(tmp_path)


def test_precise_baseline_blocks_copy_move_rewrite_and_regression(tmp_path):
    path = write(tmp_path, "def run():\n import psycopg\n")
    old = scan(tmp_path)
    baseline = {tuple(item[name] for name in ("path", "function", "rule", "fingerprint")): item["count"]
                for item in payload(old)["entries"]}
    assert compare(old, baseline) == ([], set())
    path.write_text("\n\ndef run():\n import psycopg\n")
    assert compare(scan(tmp_path), baseline) == ([], set())
    path.write_text("def run():\n import psycopg\n import psycopg\n")
    assert compare(scan(tmp_path), baseline)[0]
    path.write_text("def moved():\n import psycopg\n")
    assert compare(scan(tmp_path), baseline)[0]
    path.write_text("def run():\n import psycopg as alias\n")
    assert compare(scan(tmp_path), baseline)[0]
    path.unlink()
    assert compare(scan(tmp_path), baseline)[1]
    write(tmp_path, "def run():\n import psycopg\n", "core/copied.py")
    assert compare(scan(tmp_path), baseline)[0]
    assert compare(old, {})[0], "清零后的历史命中不得复发"


def invoke(root, *args):
    return subprocess.run([sys.executable, "-B", str(ENTRY), "--root", str(root), *args],
                          capture_output=True, text=True)


def test_cli_requires_baseline_and_shrinks_without_adding(tmp_path):
    assert invoke(tmp_path).returncode == 2
    path = write(tmp_path, "import psycopg\n")
    baseline = tmp_path / "tools/ci/storage_access/baseline.json"
    baseline.parent.mkdir(parents=True)
    baseline.write_text(json.dumps(payload(scan(tmp_path))))
    assert invoke(tmp_path).returncode == 0
    path.unlink()
    assert invoke(tmp_path).returncode == 1
    assert invoke(tmp_path, "--shrink-baseline").returncode == 0
    assert read_baseline(baseline) == {}
    write(tmp_path, "import psycopg\n")
    result = invoke(tmp_path, "--shrink-baseline")
    assert result.returncode == 1
    assert read_baseline(baseline) == {}
    assert "psycopg" not in result.stdout
    assert "fingerprint" in result.stdout


def test_baseline_cannot_grow_against_trusted_revision(tmp_path):
    write(tmp_path, "import psycopg\n")
    baseline = tmp_path / "baseline.json"
    baseline.write_text(json.dumps(payload(scan(tmp_path))))
    trusted = tmp_path / "trusted.json"
    trusted.write_text(json.dumps({"version": 1, "entries": []}))
    assert invoke(tmp_path, "--baseline", str(baseline), "--trusted-baseline", str(trusted)).returncode == 2


def test_explicit_strict_mode_supports_final_baseline_retirement(tmp_path):
    assert invoke(tmp_path, "--strict").returncode == 0
    write(tmp_path, "import psycopg\n")
    assert invoke(tmp_path, "--strict").returncode == 1


@pytest.mark.parametrize("module,names,source", [
    ("core.storage.records", ["list_rows"], "def list_rows(table):\n return []\n"),
    ("core.storage.accounts.example", ["missing"], "def other():\n return None\n"),
    ("core.storage.accounts.example", ["renamed"], "from core.storage.records import list_rows as renamed\n"),
])
def test_public_registration_cannot_expose_low_level_or_missing_symbols(tmp_path, module, names, source):
    write(tmp_path, source, module.replace(".", "/") + ".py")
    registry = tmp_path / "tools/ci/storage_access/public_api.json"
    registry.parent.mkdir(parents=True)
    registry.write_text(json.dumps({"version": 1, "modules": {module: names}}))
    with pytest.raises(ValueError):
        scan(tmp_path)


def test_compound_header_fingerprint_survives_independent_body_cleanup(tmp_path):
    path = write(tmp_path, "def run(conn):\n with conn.cursor() as cur:\n  cur.execute('SELECT a FROM things')\n  cur.execute('SELECT b FROM things')\n")
    old = scan(tmp_path)
    historical = {tuple(row[name] for name in ("path", "function", "rule", "fingerprint")): row["count"]
                  for row in payload(old)["entries"]}
    path.write_text("def run(conn):\n with conn.cursor() as cur:\n  cur.execute('SELECT a FROM things')\n")
    excess, stale = compare(scan(tmp_path), historical)
    assert excess == []
    assert stale
