"""共享行表 ORM 的固定场景，表身份仅取已注册枚举或专用显式夹具。"""

from core.storage import records
from tests.storage_support.isolation import require_isolated
from tests.storage_support.orm_rows import (
    assert_row_lock_held,
    create_explicit_spec_table,
    create_json_spec_table,
    query_count,
)


def _registered(name):
    return {spec.name: spec for spec in records.ALL_TABLES}[name]


def registered_roundtrip(name, payload):
    require_isolated()
    spec = _registered(name)
    identity = records.insert_row(spec, payload)
    return identity, records.get_row(spec, identity)


def _conflict_identity(name):
    return {
        records.ACCOUNTS.name: (records.ACCOUNTS, "email"),
        records.CODEX_CREDENTIALS.name: (records.CODEX_CREDENTIALS, "filename"),
    }[name]


def upsert_conflict_record(name, payload):
    require_isolated()
    spec, key = _conflict_identity(name)
    return records.upsert_row_by(spec, key, payload)


def absent_conflict_record(name, payload):
    require_isolated()
    spec, key = _conflict_identity(name)
    return records.insert_row_if_absent(spec, key, payload)


def conflict_record_snapshot(name, identity):
    require_isolated()
    spec, _key = _conflict_identity(name)
    return records.get_row(spec, identity)


def claim_two_queued_jobs():
    require_isolated()
    with records.transaction() as first, records.transaction() as second:
        with query_count() as count:
            claimed = records.claim_next_row(
                records.JOBS,
                changes={"status": "running"},
                where="status = %s",
                params=("queued",),
                conn=first,
            )
            other = records.claim_next_row(
                records.JOBS,
                changes={"status": "running"},
                where="status = %s",
                params=("queued",),
                conn=second,
            )
        return claimed, other, count.count


def assert_account_lock_held(test, identity):
    require_isolated()
    return assert_row_lock_held(test, records.ACCOUNTS, identity)


class ExplicitRecordFixture:
    def __init__(self):
        require_isolated()
        self._spec = create_explicit_spec_table()
        self.name = self._spec.name

    def create(self, payload):
        require_isolated()
        return records.insert_row(self._spec, payload)

    def snapshot(self, identity):
        require_isolated()
        return records.get_row(self._spec, identity)

    def update(self, identity, changes):
        require_isolated()
        return records.patch_row(self._spec, identity, changes)

    def remove(self, identities):
        require_isolated()
        return records.delete_rows(self._spec, identities)


class JSONRecordFixture:
    def __init__(self):
        require_isolated()
        self._spec = create_json_spec_table()

    def create(self, document):
        require_isolated()
        return records.insert_row(self._spec, {'document': document})

    def snapshot(self, identity):
        require_isolated()
        return records.get_row(self._spec, identity)

    def lookup(self, document):
        require_isolated()
        return records.get_row_by(self._spec, 'document', document)

    def update(self, identity, document):
        require_isolated()
        return records.patch_row(self._spec, identity, {'document': document})

    def sql_null_count(self):
        require_isolated()
        return records.count_rows(self._spec, where='document IS NULL')

    def json_null_count(self):
        require_isolated()
        return records.count_rows(self._spec, where="document = 'null'::jsonb")
