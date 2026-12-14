"""账号测试的固定实体操作；不向调用方暴露表身份、SQL 或连接。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated


def reset_record_schema_cache():
    require_isolated()
    return records.reset_ready()


def initialize_record_schema():
    require_isolated()
    return records.init()


def create_account(value1):
    require_isolated()
    return records.insert_row(records.ACCOUNTS, value1)


def account_snapshot(value1):
    require_isolated()
    return records.get_row(records.ACCOUNTS, value1)


def account_count():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def codex_snapshots_by_id():
    require_isolated()
    return records.list_rows(records.CODEX_CREDENTIALS, order_by='id')


def account_snapshots():
    require_isolated()
    return records.list_rows(records.ACCOUNTS)


def upsert_account_by_email(value1):
    require_isolated()
    return records.upsert_row_by(records.ACCOUNTS, 'email', value1)


def delete_registration_jobs(value1):
    require_isolated()
    return records.delete_rows(records.JOBS, value1)


def deactivated_account_count():
    require_isolated()
    return records.count_rows(records.ACCOUNTS, where='deactivated')


def synchronize_job_identity():
    require_isolated()
    return records.sync_identity(records.JOBS)


def locked_account_by_email(value1):
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, 'email', value1, for_update=True)


def codex_snapshot_by_filename(value1):
    require_isolated()
    return records.get_row_by(records.CODEX_CREDENTIALS, 'filename', value1)


def outlook_snapshot_by_email(value1):
    require_isolated()
    return records.get_row_by(records.OUTLOOK_POOL, 'email', value1, lower=True)


def proxy_lease_snapshot(value1):
    require_isolated()
    return records.get_row_by(records.PROXY_LEASES, 'lease_id', value1)


def proxy_lease_snapshots():
    require_isolated()
    return records.list_rows(records.PROXY_LEASES)


def delete_accounts(value1):
    require_isolated()
    return records.delete_rows(records.ACCOUNTS, value1)


def update_account_if_version(value1, value2, value3):
    require_isolated()
    return records.patch_row_if_version(records.ACCOUNTS, value1, value2, value3)
