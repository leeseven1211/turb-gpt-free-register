"""业务转发上下文与网络依赖对象不能被认作原始数据库能力。"""
import json
from pathlib import Path

from tests.architecture.test_storage_access import write
from tools.ci.storage_access import scan


def register(root):
    write(root, 'class Work:\n def save(self):\n  return 1\ndef scope():\n yield Work()\n', 'core/storage/sample.py')
    folder = root / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'public_api.json').write_text(json.dumps({'modules': {'core.storage.sample': ['scope']}}))


def test_network_dependency_dataclass_private_fields_are_not_storage_unit(tmp_path):
    source = 'from dataclasses import dataclass\nfrom typing import Any\n@dataclass\nclass Dependencies:\n _headers: Any\n session: Any\ndef run(_deps: Dependencies):\n headers = _deps._headers\n return _deps.session.get(url, headers=headers)\n'
    write(tmp_path, source)
    assert scan(tmp_path) == []
    write(tmp_path, 'import psycopg\nfrom dataclasses import dataclass\n@dataclass\nclass Dependencies:\n connection: object\ndef run():\n deps = Dependencies(psycopg.connect())\n return deps.connection.execute(statement)\n')
    assert scan(tmp_path)


def test_context_wrapper_in_another_domain_preserves_public_work_unit(tmp_path):
    register(tmp_path)
    write(tmp_path, 'from core.storage.sample import scope\ndef transaction():\n checkpoint()\n with scope() as work:\n  if cancelled():\n   raise ValueError()\n  yield work\n', 'core/business/jobs.py')
    write(tmp_path, 'from core.business import jobs\nwith jobs.transaction() as conn:\n service.save(conn=conn)\n')
    assert scan(tmp_path) == []
    write(tmp_path, 'import psycopg\ndef transaction():\n with psycopg.connect() as conn:\n  yield conn\n', 'core/business/jobs.py')
    assert scan(tmp_path)


def test_local_wrapper_with_function_import_preserves_scope_result(tmp_path):
    register(tmp_path)
    write(tmp_path, 'def _read():\n from core.storage.sample import scope\n return scope()\nwith _read() as conn:\n service.read(conn=conn)\n')
    assert scan(tmp_path) == []


def test_reexported_public_scope_is_same_identity_across_business_module(tmp_path):
    register(tmp_path)
    write(tmp_path, 'from core.storage.sample import scope as scope\n', 'core/business/aliases.py')
    write(tmp_path, 'from core.business.aliases import scope\nwith scope() as conn:\n service.read(conn=conn)\n')
    assert scan(tmp_path) == []


def test_branch_returning_raw_handle_cannot_hide_in_public_scope_wrapper(tmp_path):
    register(tmp_path)
    write(tmp_path, 'import psycopg\nfrom core.storage.sample import scope\ndef selection(flag):\n if flag:\n  return scope()\n return psycopg.connect()\nwith selection(flag) as hidden:\n hidden.execute(statement)\n')
    assert scan(tmp_path)


def test_latest_browser_kernel_and_sales_wrappers_have_source_evidence():
    import ast
    from tools.ci.storage_access.contracts import load_apis
    from tools.ci.storage_access.python_scan import Scanner
    from tools.ci.storage_access.symbols import PublicSymbols
    root = Path(__file__).resolve().parents[2]
    import gc
    enabled = gc.isenabled()
    gc.disable()
    try:
        apis = load_apis(root)
        public = PublicSymbols(root, apis)
        targets = ['core/kernels/browser/roxy/refresh_at.py', 'core/kernels/protocol/local/refresh_at/v2.py',
                   'core/sales/runtime_producer.py', 'core/teams/snapshots.py']
        for relative in targets:
            scanner = Scanner(relative, apis, root=root, public=public)
            scanner.visit(ast.parse((root / relative).read_text()))
            assert scanner.findings == [], relative
    finally:
        if enabled:
            gc.enable()


def test_tuple_module_assignment_keeps_exact_public_scope_origin(tmp_path):
    register(tmp_path)
    write(tmp_path, 'def repository():\n from core.storage import sample\n return sample\nstore, flag = repository(), True\nwith store.scope() as conn:\n service.save(conn=conn)\n')
    assert scan(tmp_path) == []


def test_structural_finite_parameter_does_not_allow_generic_execution(tmp_path):
    register(tmp_path)
    path = tmp_path / 'tools/ci/storage_access/public_api.json'
    path.write_text(json.dumps({'modules': {'core.storage.sample': ['scope', 'Work']}}))
    write(tmp_path, 'def use(conn):\n conn.save()\n downstream(conn=conn)\n')
    assert scan(tmp_path) == []
    write(tmp_path, 'def use(conn):\n conn.save()\n conn.execute(statement)\n')
    assert scan(tmp_path)


def test_storage_subject_can_run_against_mock_cursor_but_not_real_connection(tmp_path):
    write(tmp_path, 'def read_rows(cursor):\n cursor.execute("SELECT 1")\n return cursor.fetchall()\n', 'core/storage/sample.py')
    path = write(tmp_path, 'from unittest.mock import Mock\nfrom core.storage.sample import read_rows\ncur = Mock()\nassert read_rows(cur) == cur.fetchall()\n', 'tests/test_subject.py')
    assert scan(tmp_path) == []
    path.write_text('import psycopg\nfrom core.storage.sample import read_rows\nwith psycopg.connect() as real:\n read_rows(real)\n')
    assert scan(tmp_path)


def test_offline_subject_does_not_exempt_unknown_callback_or_sql_execution(tmp_path):
    write(tmp_path, 'def dispatch(callback):\n return callback()\n', 'core/storage/sample.py')
    write(tmp_path, 'import psycopg\nfrom core.storage.sample import dispatch\ndispatch(psycopg.connect)\n', 'tests/test_subject.py')
    assert scan(tmp_path)


def test_private_storage_sql_builder_may_be_asserted_offline(tmp_path):
    write(tmp_path, 'def sql_fragment(name):\n return "SELECT id FROM " + name\n', 'core/storage/sample.py')
    write(tmp_path, 'from core.storage.sample import sql_fragment\nassert "SELECT" in sql_fragment("accounts")\n', 'tests/test_subject.py')
    assert scan(tmp_path) == []
    write(tmp_path, 'from core.storage.sample import sql_fragment\nservice.query(where_sql=sql_fragment("accounts"))\n', 'tests/test_subject.py')
    assert scan(tmp_path)


def test_pure_memory_registry_clear_is_offline_but_unknown_clear_is_not_widened(tmp_path):
    write(tmp_path, '_DIRTY = set()\n', 'core/storage/sample.py')
    write(tmp_path, 'from core.storage import sample\nsample._DIRTY.clear()\n', 'tests/test_subject.py')
    assert scan(tmp_path) == []
    write(tmp_path, 'from core.storage import sample\nsample._connection.clear()\n', 'tests/test_subject.py')
    assert scan(tmp_path)


def test_recursive_offline_subject_still_rejects_any_raw_database_branch(tmp_path):
    source = 'def first(value):\n return second(value)\ndef second(value):\n if value:\n  return first(False)\n return 1\n'
    write(tmp_path, source, 'core/storage/sample.py')
    path = write(tmp_path, 'from core.storage.sample import first\nassert first(False) == 1\n', 'tests/test_subject.py')
    assert scan(tmp_path) == []
    write(tmp_path, source.replace('return 1', 'return pg.connect()'), 'core/storage/sample.py')
    assert scan(tmp_path)


def test_unmodelled_storage_constructor_and_local_helper_are_not_test_exemptions(tmp_path):
    cases = [
        'class Writer:\n def __init__(self):\n  pg.connect().execute(statement)\ndef subject():\n return Writer()\n',
        'def subject():\n def hidden():\n  return pg.connect()\n return hidden()\n',
    ]
    for source in cases:
        write(tmp_path, source, 'core/storage/sample.py')
        write(tmp_path, 'from core.storage.sample import subject\nsubject()\n', 'tests/test_subject.py')
        assert scan(tmp_path)
