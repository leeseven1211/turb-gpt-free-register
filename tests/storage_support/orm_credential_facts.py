"""当前凭据schema、映射和小量基准种子的固定隔离观测。"""
from contextlib import contextmanager
from unittest.mock import patch
from core.storage import postgres, records
from core.storage.accounts import credentials
from core.storage.credential_fields import LIFECYCLE_COLUMNS
from core.storage.orm.record_entities import record_model
from tests.storage_support.isolation import require_isolated


def lifecycle_schema():
    require_isolated()
    records.init()
    model = record_model(records.ACCOUNTS)
    expected = {name: declaration.split()[0] for name, declaration in LIFECYCLE_COLUMNS.items()}
    mapped = {name: str(model.__table__.c[name].type) for name in expected}
    with records.transaction() as connection, connection.cursor() as cursor:
        cursor.execute('SELECT column_name, data_type, is_nullable, column_default FROM information_schema.columns '
                       "WHERE table_schema=%s AND table_name='registered_accounts' AND column_name=ANY(%s)",
                       (postgres.schema_name(), list(expected)))
        physical = {row['column_name']: dict(row) for row in cursor.fetchall()}
    return expected, mapped, physical


def synthetic_token(expiry, marker):
    import base64
    import json
    payload = base64.urlsafe_b64encode(json.dumps({'exp': expiry, 'fixture': marker}).encode()).decode().rstrip('=')
    return f'e30.{payload}.fixture'


class CredentialAccount:
    def __init__(self):
        require_isolated()
        self.id = records.insert_row(records.ACCOUNTS, {'email': 'credential-orm@example.test'})

    def save(self, token):
        require_isolated()
        return credentials.save_session(self.id, token, session_info={'accessToken': token, 'fixture': '中文'})

    def reference(self):
        require_isolated()
        return credentials.current_reference(self.id)

    def verify(self, reference):
        require_isolated()
        return credentials.record_verification(reference, outcome='verified', http_status=200, source='fixture')

    def snapshot(self):
        require_isolated()
        return records.get_row(records.ACCOUNTS, self.id)

    def forbidden_metadata_patch(self):
        require_isolated()
        return records.patch_row(records.ACCOUNTS, self.id, {'token_metadata_revision': 99})


def benchmark_seed_pair():
    require_isolated()
    from core.storage.benchmarks import bulk
    ids = bulk.seed_accounts(2)
    rows = [records.get_row(records.ACCOUNTS, identity) for identity in ids]
    return ids, rows


def benchmark_account_count():
    require_isolated()
    return records.count_rows(records.ACCOUNTS, where="email LIKE 'bulk-benchmark-%%@example.test'")


@contextmanager
def fail_second_benchmark_credential():
    require_isolated()
    original = credentials.save_session
    called = 0

    def save(*args, **kwargs):
        nonlocal called
        called += 1
        return original(*args, **kwargs) if called == 1 else {}

    with patch.object(credentials, 'save_session', side_effect=save):
        yield
