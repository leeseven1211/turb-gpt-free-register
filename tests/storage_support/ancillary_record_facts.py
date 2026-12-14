"""固定表身份与筛选的隔离合成记录，不透传 SQL 或连接。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated


def create_accounts(payload):
    require_isolated()
    return records.insert_row(records.ACCOUNTS, payload)


def create_generic_api_pool(payload):
    require_isolated()
    return records.insert_row(records.GENERIC_API_POOL, payload)


def create_icloud_hide_pool(payload):
    require_isolated()
    return records.insert_row(records.ICLOUD_HIDE_POOL, payload)


def create_outlook_pool(payload):
    require_isolated()
    return records.insert_row(records.OUTLOOK_POOL, payload)


def find_browser_traffic_by_summary_key(value):
    require_isolated()
    return records.get_row_by(records.BROWSER_TRAFFIC, 'summary_key', value)


def find_codex_credentials_by_filename(value):
    require_isolated()
    return records.get_row_by(records.CODEX_CREDENTIALS, 'filename', value)


def seed_accounts(payloads):
    require_isolated()
    records.reset_ready()
    records.init()
    return [records.insert_row(records.ACCOUNTS, dict(payload)) for payload in payloads]


def seed_jobs(payloads):
    require_isolated()
    records.reset_ready()
    records.init()
    return [records.insert_row(records.JOBS, dict(payload)) for payload in payloads]


def seed_outlook_pool(payloads):
    require_isolated()
    records.reset_ready()
    records.init()
    return [records.insert_row(records.OUTLOOK_POOL, dict(payload)) for payload in payloads]


def update_codex_credentials(row_id, changes):
    require_isolated()
    return records.patch_row(records.CODEX_CREDENTIALS, row_id, changes)


def update_email_otp_requests(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_OTP_REQUESTS, row_id, changes)


def update_generic_api_pool(row_id, changes):
    require_isolated()
    return records.patch_row(records.GENERIC_API_POOL, row_id, changes)


def initialize_records():
    require_isolated()
    records.init()


def seed_dashboard_available_mailboxes(local_hme):
    require_isolated()
    for spec, count in ((records.OUTLOOK_POOL, 4), (records.GENERIC_API_POOL, 2),
                        (records.DOMAIN_POOL, 2), (records.ICLOUD_HIDE_POOL, 3)):
        for index in range(count):
            email = f'{spec.name}-{index}@example.test'
            row = local_hme(email) if spec == records.ICLOUD_HIDE_POOL else {'email': email, 'status': 'available'}
            records.insert_row(spec, row)
