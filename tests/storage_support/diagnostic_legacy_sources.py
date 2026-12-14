"""诊断维护的旧表缺失夹具，表集合固定且目标严格隔离。"""

from contextlib import contextmanager

from core.storage.operations import common
from tests.storage_support.isolation import require_isolated

_LEGACY_SOURCES = ("account_action_tasks", "registration_jobs")
_COUNTS = {
    "operation_diagnostic_manifests": "operation_diagnostic_manifests",
    "operation_diagnostic_revisions": "operation_diagnostic_revisions",
}


def count_diagnostic_records(kind):
    require_isolated()
    table = _COUNTS[kind]
    with common._connect() as connection, connection.cursor() as cursor:
        cursor.execute(f"SELECT count(*) AS n FROM {common._table(table)}")
        return cursor.fetchone()["n"]


class HiddenLegacySources:
    def relation_names(self):
        require_isolated()
        with common._connect() as connection, connection.cursor() as cursor:
            names = []
            for table in _LEGACY_SOURCES:
                cursor.execute("SELECT to_regclass(%s) AS relation", (common._table(table),))
                names.append(cursor.fetchone()["relation"])
            return names


@contextmanager
def hidden_legacy_sources():
    require_isolated()
    with common._connect() as connection, connection.cursor() as cursor:
        for table in _LEGACY_SOURCES:
            cursor.execute(f"ALTER TABLE {common._table(table)} RENAME TO diagnostic_hidden_{table}")
    try:
        yield HiddenLegacySources()
    finally:
        with common._connect() as connection, connection.cursor() as cursor:
            for table in _LEGACY_SOURCES:
                cursor.execute(f"ALTER TABLE {common._table('diagnostic_hidden_' + table)} RENAME TO {table}")
