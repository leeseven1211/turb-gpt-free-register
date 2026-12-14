"""真实底层实现的受限 mock 观测，不返回可执行的替换对象。"""

from contextlib import contextmanager
from unittest.mock import patch

from core.storage import records
from core.storage import retired_features
from tests.storage_support.isolation import require_isolated


class PatchObservation:
    def __init__(self, observed):
        self._observed = observed

    @property
    def call_count(self):
        return self._observed.call_count

    def assert_not_called(self):
        self._observed.assert_not_called()

    def assert_called_once(self):
        self._observed.assert_called_once()


@contextmanager
def _observe(owner, name):
    require_isolated()
    with patch.object(owner, name, wraps=getattr(owner, name)) as observed:
        yield PatchObservation(observed)


def schema_lock():
    return _observe(records, "advisory_xact_lock")


def identity_repair():
    return _observe(records, "_sync_identity_cursor")


def initial_schema():
    return _observe(records, "_apply_record_schema")


def collection_schema():
    return _observe(records.postgres_store, "ensure_collection_schema")


def ui_query_columns():
    return _observe(records, "_ensure_ui_query_columns")


def ui_query_indexes():
    return _observe(records, "_ensure_ui_query_indexes_r2")


def retirement():
    return _observe(retired_features, "apply_retirement")
