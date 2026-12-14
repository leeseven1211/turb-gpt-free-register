"""严格零命中门禁的来源类型证据与真实绕行。"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.architecture.test_storage_access import write
from tools.ci.storage_access import scan
from tools.ci.storage_access.api_catalog import CatalogError, generate


def register(root, source, names):
    write(root, source, "core/storage/sample.py")
    folder = root / "tools/ci/storage_access"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "public_api.json").write_text(json.dumps({"version": 1, "modules": {"core.storage.sample": names}}))


@pytest.mark.parametrize("body", ["apply(conn=conn)", "apply(conn)", "hidden = conn\n  apply(conn=hidden)"])
def test_keyword_and_positional_callback_raw_handle_are_rejected(tmp_path, body):
    write(tmp_path, "def launch(apply):\n with pg.connect() as conn:\n  " + body + "\n", "core/storage/sample.py")
    with pytest.raises(CatalogError, match="回调"):
        generate(tmp_path, {"core.storage.sample": ["launch"]})


def test_callback_may_receive_a_finite_work_unit_even_named_conn(tmp_path):
    source = "class Work:\n def save(self, values):\n  return len(values)\ndef scope():\n yield Work()\ndef launch(apply):\n with scope() as conn:\n  apply(conn=conn)\n"
    register(tmp_path, source, ["scope", "launch"])
    write(tmp_path, "from core.storage.sample import scope\nwith scope() as conn:\n conn.save([])\n service.run(conn=conn)\n")
    assert scan(tmp_path) == []


@pytest.mark.parametrize("member", [
    "def execute(self, sql):\n  return self.handle.execute(sql)",
    "def __getattr__(self, name):\n  return getattr(self.handle, name)",
    "@property\n def raw(self):\n  return self.handle",
])
def test_factory_cannot_return_disguised_raw_wrapper(tmp_path, member):
    source = "class Carrier:\n def __init__(self, value):\n  self.handle = value\n " + member.replace("\n", "\n ") + "\ndef scope():\n with pg.connect() as conn:\n  return Carrier(conn)\n"
    write(tmp_path, source, "core/storage/sample.py")
    with pytest.raises(CatalogError):
        generate(tmp_path, {"core.storage.sample": ["scope"]})


def test_mock_patch_is_local_and_never_exempts_real_driver_execution(tmp_path):
    source = "from unittest import mock\nimport psycopg\nwith mock.patch('psycopg.connect'):\n conn = psycopg.connect()\n conn.execute('SELECT 1')\n"
    path = write(tmp_path, source, "tests/test_subject.py")
    assert scan(tmp_path) == []
    path.write_text(source + "psycopg.connect()\n")
    assert scan(tmp_path)
    path.write_text("from unittest import mock\nimport psycopg\nwith mock.patch('anything', side_effect=psycopg.connect):\n pass\n")
    assert scan(tmp_path)


def test_fake_method_same_name_is_offline_but_real_method_is_not(tmp_path):
    write(tmp_path, "class MemoryRows:\n def __init__(self):\n  self.rows = []\n def execute(self, value):\n  self.rows.append(value)\n", "tests/support_rows.py")
    path = write(tmp_path, "from tests.support_rows import MemoryRows\nclass Case:\n def setUp(self):\n  self.conn = MemoryRows()\n def test_rows(self):\n  self.conn.execute('expected SQL data')\n", "tests/test_rows.py")
    assert scan(tmp_path) == []
    path.write_text("import psycopg\nconn = psycopg.connect()\nconn.execute('SELECT 1')\n")
    assert scan(tmp_path)


def test_test_exception_and_offline_assertions_do_not_grant_connection_access(tmp_path):
    write(tmp_path, "from psycopg.errors import UniqueViolation\nerror = UniqueViolation('SELECT expected FROM fixture')\nassert 'SELECT' in str(error)\n", "tests/test_errors.py")
    assert scan(tmp_path) == []
    write(tmp_path, "import psycopg\npsycopg.connect()\n", "tests/other.py")
    assert scan(tmp_path)


def test_parent_package_is_not_a_private_attribute_pass(tmp_path):
    register(tmp_path, "def find_account(account_id):\n return {'id': account_id}\n", ["find_account"])
    write(tmp_path, "import core.storage.sample\ncore.storage.sample.find_account(1)\n")
    assert scan(tmp_path) == []
    write(tmp_path, "import core.storage.sample\ncore.storage.sample._connect()\n")
    assert scan(tmp_path)


def test_compatibility_only_maps_the_same_reviewed_function(tmp_path):
    register(tmp_path, "def find_account(account_id):\n return {'id': account_id}\n", ["find_account"])
    write(tmp_path, "from core.storage.sample import find_account\n", "core/storage/db_legacy.py")
    write(tmp_path, "import sys\nfrom core.storage import db_legacy as _implementation\nsys.modules[__name__] = _implementation\n", "core/db.py")
    consumer = write(tmp_path, "from core import db\ndb.find_account(1)\n")
    assert scan(tmp_path) == []
    consumer.write_text("from core import db\ndb._connect()\n")
    assert scan(tmp_path)


def test_public_wrapper_cannot_hide_a_raw_factory_behind_another_function(tmp_path):
    source = "def internal():\n return pg.connect()\ndef scope():\n return internal()\n"
    write(tmp_path, source, "core/storage/sample.py")
    with pytest.raises(CatalogError, match="返回原始句柄"):
        generate(tmp_path, {"core.storage.sample": ["scope"]})


def test_test_support_is_not_a_backdoor_for_returning_raw_connection(tmp_path):
    write(tmp_path, "import psycopg\ndef open_connection():\n return psycopg.connect()\n", "tests/storage_support/sample.py")
    write(tmp_path, "from tests.storage_support.sample import open_connection\nwith open_connection() as renamed:\n renamed.execute('SELECT 1')\n", "tests/test_escape.py")
    assert {row.rule for row in scan(tmp_path)} & {"database-internal", "raw-db-handle"}


def test_finite_public_dispatch_is_checked_but_unknown_selector_is_not_allowed(tmp_path):
    register(tmp_path, "def read():\n return {}\ndef count():\n return 0\n", ["read", "count"])
    source = "import pytest\nfrom core.storage import sample\nENTRIES = ('read', 'count')\ndef helper(entry):\n return getattr(sample, entry)()\n@pytest.mark.parametrize('entry', ENTRIES)\ndef test_it(entry):\n assert helper(entry) is not None\n"
    path = write(tmp_path, source, "tests/test_select.py")
    assert scan(tmp_path) == []
    path.write_text("from core.storage import sample\ndef helper(entry):\n return getattr(sample, entry)()\n")
    assert any(row.rule == "dynamic-db-access" for row in scan(tmp_path))


def test_monkeypatch_callback_is_offline_but_a_prepatch_call_is_still_real(tmp_path):
    source = "import psycopg\ndef test_it(monkeypatch):\n def connect():\n  yield object()\n def callback():\n  return psycopg.connect()\n monkeypatch.setattr(psycopg, 'connect', connect)\n callback()\n"
    path = write(tmp_path, source, "tests/test_patch.py")
    assert scan(tmp_path) == []
    path.write_text(source.replace(" monkeypatch.setattr", " callback()\n monkeypatch.setattr"))
    assert scan(tmp_path)


def test_low_level_table_type_cannot_be_registered_as_metadata(tmp_path):
    write(tmp_path, "from dataclasses import dataclass\n@dataclass\nclass Table:\n name: str\n", "core/storage/record_tables/spec.py")
    with pytest.raises(CatalogError):
        generate(tmp_path, {"core.storage.record_tables.spec": ["Table"]})


def test_prepatch_alias_is_real_even_inside_mock_scope(tmp_path):
    write(tmp_path, "from unittest import mock\nimport psycopg\nreal = psycopg.connect\nwith mock.patch('psycopg.connect'):\n real()\n", "tests/test_alias.py")
    assert scan(tmp_path)


def test_offline_calculation_allowed_but_unregistered_sql_builder_is_not(tmp_path):
    write(tmp_path, "def normalize(value):\n return str(value).strip()\ndef hidden_sql():\n return 'SELECT id FROM accounts'\n", "core/storage/sample.py")
    path = write(tmp_path, "from core.storage.sample import normalize\nassert normalize(' a ') == 'a'\n", "tests/test_subject.py")
    assert scan(tmp_path) == []
    path.write_text("from core.storage.sample import hidden_sql\nhidden_sql()\n")
    assert scan(tmp_path)


def test_named_connection_parameter_with_finite_adapter_is_not_bare_connection(tmp_path):
    source = "class Work:\n def save(self):\n  return 1\ndef unit(value=None):\n return value if isinstance(value, Work) else Work()\n"
    register(tmp_path, source, ["unit"])
    write(tmp_path, "from core.storage.sample import unit\ndef action(conn):\n value = unit(conn).save()\n return value\n")
    assert scan(tmp_path) == []
    write(tmp_path, "from core.storage.sample import unit\ndef action(conn):\n unit(conn).save()\n conn.execute('SELECT 1')\n")
    assert any(row.rule == "raw-db-handle" for row in scan(tmp_path))


def test_fake_class_cannot_proxy_a_real_driver(tmp_path):
    write(tmp_path, "import psycopg\nclass Pretend:\n def __getattr__(self, name):\n  return getattr(psycopg, name)\n", "tests/support_proxy.py")
    write(tmp_path, "from tests.support_proxy import Pretend\nconn = Pretend()\nconn.connect()\n", "tests/test_proxy.py")
    assert scan(tmp_path)


def test_mock_side_effect_cannot_delegate_to_real_database(tmp_path):
    write(tmp_path, "from unittest.mock import Mock\nimport psycopg\nproxy = Mock(side_effect=psycopg.connect)\nproxy()\n", "tests/test_effect.py")
    assert any(row.rule == "raw-db-handle" for row in scan(tmp_path))


def test_scanner_preserves_gc_policy_on_success_and_catalog_error(tmp_path):
    import gc
    enabled = gc.isenabled()
    try:
        gc.disable()
        write(tmp_path, 'import psycopg\n')
        assert scan(tmp_path)
        assert not gc.isenabled()
        gc.enable()
        folder = tmp_path / 'tools/ci/storage_access'
        folder.mkdir(parents=True)
        (folder / 'public_api.json').write_text('{"modules": {"invalid": []}}')
        with pytest.raises(CatalogError):
            scan(tmp_path)
        assert gc.isenabled()
    finally:
        gc.enable() if enabled else gc.disable()
