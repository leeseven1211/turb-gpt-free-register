"""协议改密闭环的固定合成事实、筛选观测与写入故障注入。"""
from contextlib import contextmanager
from unittest.mock import patch

from core.storage import postgres, records
from core.storage.accounts.query_fields import _ACCOUNT_TOKEN_STATE
from tests.storage_support.isolation import require_isolated


def seed_failed_liveness(account_id):
    require_isolated()
    previous = {
        'live_check_status': 'failed', 'live_check_ok': False,
        'live_check_http_status': 401, 'live_check_error': 'credential_expired',
        'live_checked_at': '2026-01-01T00:00:00+00:00',
    }
    records.patch_row(records.ACCOUNTS, account_id, {
        **previous, 'token_expired': True, 'token_expires_at': '2000-01-01T00:00:00Z',
    })
    return previous


def seed_unrelated_failures(account_id):
    require_isolated()
    records.patch_row(records.ACCOUNTS, account_id, {
        'plan_check_error': 'fixture_plan_failure', 'codex_error': 'fixture_codex_failure',
    })


def token_filter_state(account_id):
    require_isolated()
    with postgres.connect() as connection, connection.cursor() as cursor:
        cursor.execute(
            f"SELECT {_ACCOUNT_TOKEN_STATE} FROM {postgres.qualified('registered_accounts')} a WHERE id=%s",
            (account_id,),
        )
        return cursor.fetchone()[0]


@contextmanager
def failed_live_state_write(*, raises):
    require_isolated()
    original = records.patch_row

    def fail(table, account_id, changes, **kwargs):
        if changes.get('live_check_status') == 'live':
            if raises:
                raise RuntimeError('fixture_live_state_write_failed')
            return False
        return original(table, account_id, changes, **kwargs)

    with patch.object(records, 'patch_row', side_effect=fail):
        yield
