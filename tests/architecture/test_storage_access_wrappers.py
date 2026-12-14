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


def test_storage_subject_can_run_against_mock_cursor_but_not_real_connection(tmp_path, monkeypatch):
    from dataclasses import asdict
    from tools.ci.storage_access.special_sql import operations
    source = 'def read_rows(cursor):\n cursor.execute("SELECT 1")\n return cursor.fetchall()\n'
    write(tmp_path, source, 'core/storage/sample.py')
    # 离线夹具的常量探针也逐操作登记，保留原来的execute/fetchall正反例。
    entry = {**asdict(operations('core/storage/sample.py', source)[0]),
             'category': 'postgres-capability', 'reason': '合成常量连通探针',
             'tables': '无实体表', 'transaction': '调用者连接',
             'regression': 'tests/architecture/test_storage_access_wrappers.py'}
    monkeypatch.setattr('tools.ci.storage_access.special_sql._registry', lambda path=None: [entry])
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


def test_lambda_parameter_has_its_own_finite_adapter_origin(tmp_path):
    source = 'class Work:\n def read(self):\n  return {}\ndef unit(value=None):\n return value if isinstance(value, Work) else Work()\n'
    write(tmp_path, source, 'core/storage/sample.py')
    folder = tmp_path / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'public_api.json').write_text(json.dumps({'modules': {'core.storage.sample': ['unit', 'Work']}}))
    write(tmp_path, 'from core.storage.sample import unit\ncallback = lambda conn: unit(conn).read()\n')
    assert scan(tmp_path) == []
    write(tmp_path, 'callback = lambda conn: conn.execute(statement)\n')
    assert scan(tmp_path)


def test_mock_side_effect_may_construct_error_or_read_pure_schema_but_not_connect(tmp_path):
    write(tmp_path, 'def schema_name():\n return "test_schema"\n', 'core/storage/sample.py')
    path = write(tmp_path, 'from unittest.mock import patch\nfrom core.storage import sample\nwith patch.object(sample, "schema_name", side_effect=sample.schema_name):\n pass\n', 'tests/test_subject.py')
    assert scan(tmp_path) == []
    path.write_text('from unittest.mock import Mock\nfrom psycopg.errors import OperationalError\nvalue = Mock(side_effect=OperationalError("closed"))\n')
    assert scan(tmp_path) == []
    path.write_text('from unittest.mock import Mock\nimport psycopg\nvalue = Mock(side_effect=psycopg.connect)\n')
    assert scan(tmp_path)


def test_finite_test_probe_commit_is_distinct_from_raw_commit(tmp_path):
    write(tmp_path, 'class Probe:\n def __init__(self, connection):\n  self.__connection = connection\n def commit(self):\n  self.__connection.commit()\ndef probe_scope():\n with pg.connect() as conn:\n  yield Probe(conn)\n', 'tests/storage_support/probe.py')
    path = write(tmp_path, 'from tests.storage_support.probe import probe_scope\nwith probe_scope() as conn:\n conn.commit()\n', 'tests/test_probe.py')
    assert scan(tmp_path) == []
    path.write_text('import psycopg\nwith psycopg.connect() as conn:\n conn.commit()\n')
    assert scan(tmp_path)


def test_callback_registration_of_cache_reset_is_value_not_raw_callable(tmp_path):
    write(tmp_path, 'READY = False\ndef reset_ready():\n global READY\n READY = False\n', 'core/storage/sample.py')
    write(tmp_path, 'from core.storage import sample\nself.addCleanup(sample.reset_ready)\n', 'tests/test_subject.py')
    assert scan(tmp_path) == []
    write(tmp_path, 'import psycopg\nself.addCleanup(psycopg.connect)\n', 'tests/test_subject.py')
    assert scan(tmp_path)


def test_private_method_dispatch_checks_every_explicit_public_choice(tmp_path):
    register(tmp_path)
    source = 'from core.storage import sample\nclass Context:\n def _dispatch(self, name):\n  return getattr(sample, name)()\n def begin(self):\n  return self._dispatch("scope")\n'
    path = write(tmp_path, source)
    assert scan(tmp_path) == []
    path.write_text(source + ' def dynamic(self, name):\n  return self._dispatch(name)\n')
    assert any(item.rule == 'dynamic-db-access' for item in scan(tmp_path))


def test_callback_parameter_follows_reviewed_consumer_actual_finite_argument(tmp_path):
    source = 'class Work:\n def read(self):\n  return {}\ndef consume(callback):\n with pg.connect() as conn:\n  work = Work()\n  return callback(work)\n'
    write(tmp_path, source, 'core/storage/sample.py')
    folder = tmp_path / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'public_api.json').write_text(json.dumps({'modules': {'core.storage.sample': ['consume', 'Work']}}))
    write(tmp_path, 'def start():\n from core.storage.sample import consume\n def callback(conn):\n  return service.run(conn=conn)\n return consume(callback)\n')
    assert scan(tmp_path) == []
    write(tmp_path, 'def start():\n from core.storage.sample import consume\n def callback(conn):\n  return conn.execute(statement)\n return consume(callback)\n')
    assert scan(tmp_path)


def test_callback_forwarding_through_fixed_consumer_keeps_finite_origin(tmp_path):
    source = 'class Work:\n def read(self):\n  return {}\ndef inner(callback):\n return callback(Work())\ndef consume(*, apply):\n return inner(apply)\n'
    write(tmp_path, source, 'core/storage/sample.py')
    folder = tmp_path / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'public_api.json').write_text(json.dumps({'modules': {'core.storage.sample': ['consume', 'Work']}}))
    write(tmp_path, 'from core.storage.sample import consume\ndef start():\n def apply(conn):\n  return service.run(conn=conn)\n return consume(apply=apply)\n')
    assert scan(tmp_path) == []


def test_synthetic_database_observation_return_is_not_raw_connection(tmp_path):
    write(tmp_path, 'class Memory:\n def execute(self, query):\n  return None\ndef observe():\n result = {"ok": True}\n database = Memory()\n return result, database\n', 'tests/storage_support/probe.py')
    write(tmp_path, 'from tests.storage_support.probe import observe\ndef run():\n return observe()\n', 'tests/test_probe.py')
    assert scan(tmp_path) == []
    write(tmp_path, 'import psycopg\ndef observe():\n return {"database": psycopg.connect()}\n', 'tests/storage_support/probe.py')
    assert scan(tmp_path)


def test_synthetic_database_cannot_inherit_real_driver_connection(tmp_path):
    write(tmp_path, 'import psycopg\nclass Memory(psycopg.Connection):\n pass\ndef observe():\n return Memory()\n', 'tests/storage_support/probe.py')
    write(tmp_path, 'from tests.storage_support.probe import observe\ndef run():\n return observe()\n', 'tests/test_probe.py')
    assert scan(tmp_path)


def test_adapter_guard_resolves_function_local_import(tmp_path):
    from tools.ci.storage_access.catalog_flow import unit_adapter
    write(tmp_path, 'class Work:\n def save(self):\n  return True\nclass Chunk:\n @property\n def work(self):\n  return Work()\n', 'core/storage/units.py')
    write(tmp_path, 'from core.storage.units import Work\ndef adapt(value):\n from core.storage.units import Chunk\n if isinstance(value, Chunk):\n  return value.work\n return value if isinstance(value, Work) else Work(value)\n', 'core/storage/adapters.py')
    assert unit_adapter(tmp_path, 'core.storage.adapters.adapt')
    write(tmp_path, 'class Work:\n def execute(self, sql):\n  return self.connection.execute(sql)\nclass Chunk:\n @property\n def work(self):\n  return self.connection\n', 'core/storage/unsafe.py')
    write(tmp_path, 'from core.storage.unsafe import Work\ndef adapt(value):\n from core.storage.unsafe import Chunk\n if isinstance(value, Chunk):\n  return value.work\n return value if isinstance(value, Work) else Work(value)\n', 'core/storage/unsafe_adapter.py')
    assert not unit_adapter(tmp_path, 'core.storage.unsafe_adapter.adapt')


def test_finite_parameter_forwarding_resolves_function_local_import(tmp_path):
    register(tmp_path)
    write(tmp_path, 'class Work:\n def save(self):\n  return 1\ndef adapt(value):\n return value if isinstance(value, Work) else Work(value)\ndef save(*, conn):\n return adapt(conn).save()\n', 'core/storage/sample.py')
    path = tmp_path / 'tools/ci/storage_access/public_api.json'
    path.write_text(json.dumps({'modules': {'core.storage.sample': ['adapt', 'Work']}}))
    write(tmp_path, 'def relay(conn):\n from core.storage import sample\n return sample.adapt(conn).save()\ndef run(conn):\n return relay(conn)\n')
    assert scan(tmp_path) == []
    write(tmp_path, 'def relay(conn):\n import psycopg\n return psycopg.connect(conn)\ndef run(conn):\n return relay(conn)\n')
    assert scan(tmp_path)


def test_support_context_tuple_preserves_finite_model_member_origin(tmp_path):
    write(tmp_path, 'from contextlib import contextmanager\nclass Probe:\n def commit(self):\n  self.__connection.commit()\n@contextmanager\ndef session():\n probe = Probe()\n yield probe, 7\n', 'tests/storage_support/probe.py')
    write(tmp_path, 'from contextlib import contextmanager\nfrom tests.storage_support import probe\nclass Cases:\n @contextmanager\n def session(self):\n  with probe.session() as pair:\n   yield pair\n def run(self):\n  with self.session() as (conn, pid):\n   conn.commit()\n', 'tests/test_probe.py')
    assert scan(tmp_path) == []
    write(tmp_path, 'from tests.storage_support.probe import session\nwith session() as (conn, pid):\n conn.execute(statement)\n', 'tests/test_probe.py')
    assert scan(tmp_path)
    write(tmp_path, 'import psycopg\nfrom contextlib import contextmanager\n@contextmanager\ndef session():\n yield psycopg.connect(), 7\n', 'tests/storage_support/probe.py')
    assert scan(tmp_path)


def test_support_context_protocol_does_not_allow_raw_or_private_access(tmp_path):
    write(tmp_path, 'from contextlib import contextmanager\n@contextmanager\ndef scope():\n yield None\n', 'tests/storage_support/probe.py')
    write(tmp_path, 'from tests.storage_support.probe import scope\nmanager = scope()\nmanager.__enter__()\nmanager.__exit__(None, None, None)\n', 'tests/test_probe.py')
    assert scan(tmp_path) == []
    write(tmp_path, 'from tests.storage_support.probe import scope\nmanager = scope()\nmanager._connection.commit()\n', 'tests/test_probe.py')
    assert scan(tmp_path)


def test_support_finite_model_cannot_return_driver_from_public_method(tmp_path):
    from tools.ci.storage_access.support_results import finite_model
    write(tmp_path, 'import psycopg\nclass Probe:\n def commit(self):\n  return psycopg.connect()\n', 'tests/storage_support/probe.py')
    assert not finite_model(tmp_path, 'tests.storage_support.probe.Probe')
