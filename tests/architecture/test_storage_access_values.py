"""实体映射值与原始ORM对象的边界回归。"""
from pathlib import Path

import pytest

from tests.architecture.test_storage_access import write
from tools.ci.storage_access.api_catalog import CatalogError, generate


def test_orm_helper_may_return_a_loaded_mapping_without_exporting_session(tmp_path):
    write(tmp_path, "def read(connection):\n return {'id': 1}\n", "core/storage/orm/commands.py")
    write(tmp_path, "from core.storage.orm.commands import read\ndef get_account():\n with pg.connect() as conn:\n  return read(conn)\n", "core/storage/sample.py")
    result, errors = generate(tmp_path, {"core.storage.sample": ["get_account"]})
    assert result == {"core.storage.sample": ["get_account"]}
    assert errors == []


@pytest.mark.parametrize("source", [
    "from sqlalchemy.orm import Session\ndef get_account():\n return Session()\n",
    "from core.storage.orm.models import Account\ndef get_account():\n return Account()\n",
    "from core.storage.orm.commands import connect\ndef get_account():\n return connect()\n",
])
def test_orm_model_or_raw_session_factory_still_cannot_escape(tmp_path, source):
    write(tmp_path, "class Account:\n pass\n", "core/storage/orm/models.py")
    write(tmp_path, "def connect():\n return pg.connect()\n", "core/storage/orm/commands.py")
    write(tmp_path, source, "core/storage/sample.py")
    with pytest.raises(CatalogError):
        generate(tmp_path, {"core.storage.sample": ["get_account"]})


def test_current_loaded_entity_readers_are_public_values():
    root = Path(__file__).resolve().parents[2]
    interfaces = {
        "core.storage.operations.sales_queries": ["list_sales_job_rows"],
        "core.storage.operations.sentinel_checks": ["active_check"],
        "core.storage.teams.member_actions": ["apply_member_role_receipt"],
        "core.storage.teams.join_snapshots": ["apply_sync_snapshot"],
        "core.storage.teams.workspace_writes": ["patch_team"],
        "core.storage.teams.auth_contexts": ["put_auth_context"],
        "core.storage.teams.join_invitations": ["start_invitation_execution"],
        "core.storage.teams.binding_probes": ["update_probe"],
    }
    generated, errors = generate(root, interfaces)
    assert generated == interfaces
    assert errors == []


def test_literal_frozenset_and_same_function_assignment_alias_are_exact(tmp_path):
    source = "def read_account():\n return {'id': 1}\nFIELDS = frozenset(('email', 'status'))\nalias = read_account\n"
    write(tmp_path, source, "core/storage/sample.py")
    catalog = {"core.storage.sample": ["FIELDS", "alias"]}
    assert generate(tmp_path, catalog)[0] == catalog
    write(tmp_path, "def connect():\n return pg.connect()\nalias = connect\n", "core/storage/sample.py")
    from tools.ci.storage_access.symbols import clear_caches
    clear_caches()
    with pytest.raises(CatalogError):
        generate(tmp_path, {"core.storage.sample": ["alias"]})


def test_shadowed_frozenset_and_sql_frozenset_are_not_values(tmp_path):
    for source in ("def frozenset(value):\n return pg.connect()\nFIELDS = frozenset(('name',))\n",
                   "FIELDS = frozenset(('SELECT id FROM accounts',))\n"):
        write(tmp_path, source, "core/storage/sample.py")
        from tools.ci.storage_access.symbols import clear_caches
        clear_caches()
        with pytest.raises(CatalogError):
            generate(tmp_path, {"core.storage.sample": ["FIELDS"]})


def test_explicit_module_attribute_alias_resolves_to_same_public_function(tmp_path):
    write(tmp_path, "def get_run():\n return {'id': 1}\n", "core/storage/runtime.py")
    write(tmp_path, "from core.storage import runtime as _runtime\nget_run = _runtime.get_run\n", "core/storage/sample.py")
    assert generate(tmp_path, {"core.storage.sample": ["get_run"]})[1] == []


def test_checked_finite_unit_branch_does_not_allow_raw_else_branch(tmp_path):
    source = "class Work:\n def __init__(self, connection):\n  self.__handle = connection\n def read(self):\n  return {}\ndef scope(cursor=None):\n if isinstance(cursor, Work):\n  yield cursor\n else:\n  yield Work(cursor)\n"
    write(tmp_path, source, "core/storage/sample.py")
    assert generate(tmp_path, {"core.storage.sample": ["scope"]})[1] == []
    write(tmp_path, source.replace("yield Work(cursor)", "yield cursor"), "core/storage/sample.py")
    from tools.ci.storage_access.symbols import clear_caches
    from tools.ci.storage_access.returns import raw_result
    clear_caches()
    raw_result.cache_clear()
    with pytest.raises(CatalogError):
        generate(tmp_path, {"core.storage.sample": ["scope"]})


def test_explicit_finite_adapter_accepts_legacy_parameter_without_raw_access(tmp_path):
    source = "class Work:\n def __init__(self, connection):\n  self.__handle = connection\n def read(self):\n  return {}\ndef publication_work(connection):\n return connection if isinstance(connection, Work) else Work(connection)\n"
    write(tmp_path, source, "core/storage/sample.py")
    assert generate(tmp_path, {"core.storage.sample": ["publication_work"]})[1] == []


def test_current_email_units_and_registration_value_helpers():
    root = Path(__file__).resolve().parents[2]
    catalog = {
        "core.storage.email.usage_work": ["usage_scope"],
        "core.storage.email.service_fact_work": ["publication_work"],
        "core.storage.registration.resume_context": ["save_browser_resume_context"],
        "core.storage.registration": ["route_preauth_authorized"],
    }
    assert generate(root, catalog)[1] == []


def test_current_immutable_value_catalog_entries():
    root = Path(__file__).resolve().parents[2]
    catalog = {
        'core.storage.accounts.auth': ['STABLE_PROFILE_FIELDS'],
        'core.storage.email.address_allocations': ['ALLOCATION_STATES'],
        'core.storage.registration': ['TERMINAL_RUN_STATUSES'],
    }
    assert generate(root, catalog)[1] == []


def test_private_mangled_handle_on_public_unit_is_not_an_escape(tmp_path):
    import json
    from tools.ci.storage_access import scan
    write(tmp_path, 'class Work:\n def read(self):\n  return {}\ndef scope():\n yield Work()\n', 'core/storage/sample.py')
    folder = tmp_path / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'public_api.json').write_text(json.dumps({'modules': {'core.storage.sample': ['scope']}}))
    write(tmp_path, 'from core.storage.sample import scope\nwith scope() as work:\n work._Work__connection.execute(statement)\n')
    assert any(item.rule == 'raw-db-handle' for item in scan(tmp_path))


def test_raw_property_chain_on_returned_wrapper_remains_forbidden(tmp_path):
    source = 'class Wrapped:\n def __init__(self, connection):\n  self.__hidden = connection\n @property\n def _handle(self):\n  return self.__hidden\n def expose(self):\n  return self._handle\ndef scope():\n with pg.connect() as conn:\n  return Wrapped(conn)\n'
    write(tmp_path, source, 'core/storage/sample.py')
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['scope']})


def test_public_class_cannot_reexport_raw_cursor_property(tmp_path):
    write(tmp_path, 'class Wrapped:\n def __init__(self, connection):\n  self._cursor = connection.cursor()\n @property\n def handle(self):\n  return self._cursor\n', 'core/storage/sample.py')
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['Wrapped']})


def test_explicit_finite_business_commit_is_not_generic_commit(tmp_path):
    import json
    from tools.ci.storage_access import scan
    source = 'class Archive:\n def commit(self, days):\n  return {"days": days}\ndef piece():\n return Archive()\n'
    write(tmp_path, source, 'core/storage/sample.py')
    folder = tmp_path / 'tools/ci/storage_access'
    folder.mkdir(parents=True)
    (folder / 'public_api.json').write_text(json.dumps({'modules': {'core.storage.sample': ['piece']}}))
    write(tmp_path, 'from core.storage.sample import piece\nartifact = piece()\nartifact.commit(7)\n')
    assert scan(tmp_path) == []


def test_explicit_error_identity_and_error_tuple_are_values_not_driver_access(tmp_path):
    source = 'from psycopg.errors import SerializationFailure as Conflict, DeadlockDetected\nRetryWaveConflict = Conflict\nRETRYABLE = (Conflict, DeadlockDetected)\n'
    write(tmp_path, source, 'core/storage/sample.py')
    catalog = {'core.storage.sample': ['RetryWaveConflict', 'RETRYABLE']}
    assert generate(tmp_path, catalog)[1] == []
    write(tmp_path, 'from psycopg.errors import lookup\nLOOKUP = lookup\n', 'core/storage/sample.py')
    from tools.ci.storage_access.symbols import clear_caches
    clear_caches()
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['LOOKUP']})


def test_current_retry_error_aliases_are_values():
    root = Path(__file__).resolve().parents[2]
    assert generate(root, {'core.storage.operations.retry_work': ['RetryWaveConflict'],
                           'core.storage.operations.errors': ['RETRYABLE_ROLLBACKS']})[1] == []


def test_annotated_finite_work_is_distinct_from_raw_connection_parameter(tmp_path):
    source = 'class Work:\n def __init__(self, connection):\n  self.__handle = connection\n def lock_admission(self, schema=None):\n  return None\ndef admission_lock(conn: Work, *, schema=None):\n conn.lock_admission(schema=schema)\n'
    write(tmp_path, source, 'core/storage/sample.py')
    assert generate(tmp_path, {'core.storage.sample': ['admission_lock']})[1] == []
    write(tmp_path, source.replace('conn: Work', 'conn'), 'core/storage/sample.py')
    from tools.ci.storage_access.symbols import clear_caches
    clear_caches()
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['admission_lock']})


def test_typed_work_with_generic_raw_base_does_not_gain_finite_annotation(tmp_path):
    source = 'class Base:\n def execute(self, sql):\n  return sql\nclass Work(Base):\n pass\ndef admission_lock(conn: Work):\n conn.execute(statement)\n'
    write(tmp_path, source, 'core/storage/sample.py')
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['admission_lock']})


def test_finite_guard_cannot_hide_generic_database_capability_in_parent(tmp_path):
    source = 'class Raw:\n def execute(self, sql):\n  return sql\nclass Work(Raw):\n pass\ndef scope(cursor=None):\n if isinstance(cursor, Work):\n  yield cursor\n'
    write(tmp_path, source, 'core/storage/sample.py')
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['scope']})
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['Work']})


def test_nonstandard_method_name_does_not_hide_caller_sql_passthrough(tmp_path):
    source = 'class Work:\n def __init__(self, connection):\n  self.__handle = connection\n def run(self, expression):\n  return self.__handle.execute(expression)\ndef scope():\n with pg.connect() as conn:\n  return Work(conn)\n'
    write(tmp_path, source, 'core/storage/sample.py')
    with pytest.raises(CatalogError):
        generate(tmp_path, {'core.storage.sample': ['scope']})
