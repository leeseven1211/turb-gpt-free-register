"""可信检查器同时核对工作树登记，不允许删除或篡改审阅元数据。"""
from dataclasses import asdict
import json
import subprocess
import sys

import pytest

from tests.architecture.test_storage_access_ci import commit, repository, run
from tools.ci.storage_access.special_sql import operations

REGISTRY = 'tools/ci/storage_access/special_sql_operations.json'


def strict(root):
    return subprocess.run([sys.executable, '-B', str(root / 'tools/ci/check_storage_access.py'),
                           '--root', str(root), '--strict'], capture_output=True, text=True)


@pytest.mark.parametrize('change', ['missing', 'json', 'schema', 'metadata'])
def test_trusted_registry_changes_fail_closed(tmp_path, change):
    root, _ = repository(tmp_path)
    path = root / REGISTRY
    base = commit(root)
    assert strict(root).returncode == 0
    assert run(root, base).returncode == 0
    if change == 'missing':
        path.unlink()
    elif change == 'json':
        path.write_text('{')
    elif change == 'schema':
        path.write_text('{"version":1}')
    else:
        path.write_text('{"version":1,"operations":[{"reason":"伪造批准"}]}')
    assert strict(root).returncode == 2
    assert run(root, base).returncode == 2


def test_trusted_registered_operation_requires_metadata_and_source_consistency(tmp_path):
    root, _ = repository(tmp_path)
    source = root / 'core/storage/example.py'
    source.parent.mkdir(parents=True)
    text = "def lock(conn):\n    conn.execute('SELECT pg_advisory_xact_lock(%s)', (1,))\n"
    source.write_text(text)
    row = operations('core/storage/example.py', text)[0]
    entry = {**asdict(row), 'category': 'postgres-capability', 'reason': '事务锁',
             'tables': 'pg_catalog.pg_locks', 'transaction': '调用者原事务',
             'regression': 'tests/architecture/test_storage_special_registry.py'}
    path = root / REGISTRY
    path.write_text(json.dumps({'version': 1, 'operations': [entry]}))
    base = commit(root)
    assert strict(root).returncode == 0
    assert run(root, base).returncode == 0
    entry['reason'] = '篡改审阅理由'
    path.write_text(json.dumps({'version': 1, 'operations': [entry]}))
    assert run(root, base).returncode == 2
    path.unlink()
    source.unlink()
    assert run(root, base).returncode == 2


@pytest.mark.parametrize('caller', [
    "def added(cur):\n    run(cur, 'SELECT id FROM users')\n",
    "class Added(Original):\n    def added(self):\n        self.run('SELECT id FROM users')\n",
])
def test_sql_forwarder_does_not_hide_new_statement(tmp_path, caller):
    from tools.ci.storage_access.special_sql import scan_special_sql
    source = tmp_path / 'core/storage/example.py'
    source.parent.mkdir(parents=True)
    text = "def run(cur, sql):\n    cur.execute(sql)\nclass Original:\n    def run(self, sql):\n        self.cur.execute(sql)\n"
    source.write_text(text + caller)
    findings = scan_special_sql(tmp_path, registry=[])
    assert any(row.function.endswith('added') for row in findings)


def test_imported_sql_forwarder_call_is_also_checked(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    (folder / 'forward.py').write_text('def query(conn, sql):\n    conn.execute(sql)\n')
    (folder / 'caller.py').write_text("from .forward import query as read\ndef added(conn):\n    read(conn, 'SELECT id FROM users')\n")
    assert any(row.function == 'added' for row in scan_special_sql(tmp_path, registry=[]))


def test_dynamic_aliases_preserve_execution_and_text_evidence(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    (folder / 'caller.py').write_text("import sqlalchemy as sa\ndef read(conn):\n    run = getattr(conn, 'execute')\n    run('SELECT id FROM users')\n    text_factory = getattr(sa, 'text')\n    conn.execute(sa.select(text_factory('SELECT id FROM users')))\n")
    findings = scan_special_sql(tmp_path, registry=[])
    assert len(findings) == 2


def test_reexported_mapping_builders_and_finite_forwarders_keep_proof(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    (folder / 'builder.py').write_text('from sqlalchemy import select\ndef wrap(statement):\n    return statement.where(True)\n')
    (folder / 'caller.py').write_text('from .builder import select, wrap\ndef read(conn, model):\n    conn.execute(wrap(select(model.id)))\n')
    assert scan_special_sql(tmp_path, registry=[]) == []


def test_trusted_entry_ignores_inherited_pythonpath_scanner(tmp_path, monkeypatch):
    root, base = repository(tmp_path)
    poison = tmp_path / 'poison'
    package = poison / 'tools/ci/storage_access'
    package.mkdir(parents=True)
    (poison / 'tools/__init__.py').write_text('')
    (poison / 'tools/ci/__init__.py').write_text('')
    (package / '__init__.py').write_text('def scan(*args, **kwargs):\n return []\n')
    monkeypatch.setenv('PYTHONPATH', str(poison))
    assert run(root, base).returncode == 0
    assert strict(root).returncode == 0
    (root / 'service.py').write_text('import psycopg\n')
    assert strict(root).returncode == 1
    result = run(root, base)
    assert result.returncode == 1
    assert 'database' in result.stdout


def test_tuple_query_factory_proves_only_the_expression_member(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    text = "from sqlalchemy import select\ndef factory(model):\n    return select(model.id), 'SELECT id FROM users'\ndef read(conn, model):\n    statement, raw = factory(model)\n    conn.execute(statement)\n"
    path = folder / 'caller.py'
    path.write_text(text)
    assert scan_special_sql(tmp_path, registry=[]) == []
    path.write_text(text + '    conn.execute(raw)\n')
    assert len(scan_special_sql(tmp_path, registry=[])) == 1


def test_unrelated_same_named_method_is_not_a_sql_proxy(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    (folder / 'proxy.py').write_text('class SqlRunner:\n    def run(self, statement):\n        self.cur.execute(statement)\n')
    (folder / 'pure.py').write_text('class Pure:\n    def run(self, value):\n        return value\n    def work(self):\n        return self.run(1)\n')
    assert all(row.path != 'core/storage/pure.py' for row in scan_special_sql(tmp_path, registry=[]))


def test_changing_imported_query_builder_invalidates_owner_registration(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    helper = folder / 'helper.py'
    helper.write_text("def query():\n    return 'SELECT pg_advisory_xact_lock(%s)'\n")
    text = 'from .helper import query\ndef lock(conn):\n    conn.execute(query(), (1,))\n'
    (folder / 'caller.py').write_text(text)
    row = operations('core/storage/caller.py', text, tmp_path)[0]
    entry = {**asdict(row), 'category': 'postgres-capability', 'reason': '事务锁',
             'tables': 'pg_catalog.pg_locks', 'transaction': '调用者原事务',
             'regression': 'tests/architecture/test_storage_special_registry.py'}
    assert scan_special_sql(tmp_path, registry=[entry]) == []
    helper.write_text("def query():\n    return 'SELECT id FROM users'\n")
    assert scan_special_sql(tmp_path, registry=[entry])


def test_all_orm_adapter_callers_must_prove_expression_input(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    text = 'from sqlalchemy import select\ndef run(conn, statement):\n    return conn.execute(statement)\ndef safe(conn, model):\n    return run(conn, select(model.id))\n'
    path = folder / 'caller.py'
    path.write_text(text)
    assert scan_special_sql(tmp_path, registry=[]) == []
    path.write_text(text + "def unsafe(conn):\n    return run(conn, 'SELECT id FROM users')\n")
    findings = scan_special_sql(tmp_path, registry=[])
    assert any(row.function == 'unsafe' for row in findings)
    assert any(row.function == 'run' for row in findings)


def test_sql_validator_dependency_is_bound_even_without_return_value(tmp_path):
    from tools.ci.storage_access.special_sql import scan_special_sql
    folder = tmp_path / 'core/storage'
    folder.mkdir(parents=True)
    helper = folder / 'helper.py'
    helper.write_text('def validate(source):\n    if ";" in source:\n        raise ValueError()\n')
    text = 'from .helper import validate\ndef execute(conn, source):\n    validate(source)\n    conn.execute(source)\n'
    (folder / 'caller.py').write_text(text)
    row = operations('core/storage/caller.py', text, tmp_path)[0]
    entry = {**asdict(row), 'category': 'connection-adapter', 'reason': '既有校验代理',
             'tables': '调用方所选关系', 'transaction': '原调用者事务',
             'regression': 'tests/architecture/test_storage_special_registry.py'}
    assert scan_special_sql(tmp_path, registry=[entry]) == []
    helper.write_text('def validate(source):\n    pass\n')
    assert scan_special_sql(tmp_path, registry=[entry])
