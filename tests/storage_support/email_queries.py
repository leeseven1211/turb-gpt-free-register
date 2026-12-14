"""邮箱领域的固定身份观测；保留原始 records 读模型而不透传查询。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated


def all_butler_lease_bindings():
    require_isolated()
    return records.list_rows(records.EMAIL_BUTLER_LEASE_BINDINGS)


def all_butler_mailboxs():
    require_isolated()
    return records.list_rows(records.EMAIL_BUTLER_POOL)


def all_email_address_generation_requests():
    require_isolated()
    return records.list_rows(records.EMAIL_ADDRESS_GENERATION_REQUESTS)


def all_email_usage_reports():
    require_isolated()
    return records.list_rows(records.EMAIL_USAGE_REPORTS)


def all_registration_batch_email_claims():
    require_isolated()
    return records.list_rows(records.REGISTRATION_BATCH_EMAIL_CLAIMS)


def butler_mailbox_by_email(value):
    require_isolated()
    return records.get_row_by(records.EMAIL_BUTLER_POOL, 'email', value)


def count_butler_lease_bindings():
    require_isolated()
    return records.count_rows(records.EMAIL_BUTLER_LEASE_BINDINGS)


def count_butler_mailboxs():
    require_isolated()
    return records.count_rows(records.EMAIL_BUTLER_POOL)


def count_email_address_generation_requests():
    require_isolated()
    return records.count_rows(records.EMAIL_ADDRESS_GENERATION_REQUESTS)


def count_email_inbox_profiles():
    require_isolated()
    return records.count_rows(records.EMAIL_INBOX_PROFILES)


def count_generic_api_mailboxs():
    require_isolated()
    return records.count_rows(records.GENERIC_API_POOL)


def count_icloud_mailboxs():
    require_isolated()
    return records.count_rows(records.ICLOUD_HIDE_POOL)


def count_local_email_claims():
    require_isolated()
    return records.count_rows(records.LOCAL_EMAIL_CLAIMS)


def count_outlook_mailboxs():
    require_isolated()
    return records.count_rows(records.OUTLOOK_POOL)


def email_service_sync_by_event_key(value):
    require_isolated()
    return records.get_row_by(records.EMAIL_SERVICE_SYNC, 'event_key', value)


def generic_api_mailbox_by_email(value):
    require_isolated()
    return records.get_row_by(records.GENERIC_API_POOL, 'email', value)


def local_email_claim_by_address_norm(value):
    require_isolated()
    return records.get_row_by(records.LOCAL_EMAIL_CLAIMS, 'address_norm', value)


def account_by_email(value):
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, 'email', value)


def all_email_service_syncs():
    require_isolated()
    return records.list_rows(records.EMAIL_SERVICE_SYNC)


def all_email_service_syncs_id():
    require_isolated()
    return records.list_rows(records.EMAIL_SERVICE_SYNC, order_by='id')


def all_email_usage_reports_id():
    require_isolated()
    return records.list_rows(records.EMAIL_USAGE_REPORTS, order_by='id')


def all_generic_api_mailboxes():
    require_isolated()
    return records.list_rows(records.GENERIC_API_POOL)


def count_accounts():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def count_email_address_allocations():
    require_isolated()
    return records.count_rows(records.EMAIL_ADDRESS_ALLOCATIONS)


def count_email_service_syncs():
    require_isolated()
    return records.count_rows(records.EMAIL_SERVICE_SYNC)


def count_email_usage_reports():
    require_isolated()
    return records.count_rows(records.EMAIL_USAGE_REPORTS)


def count_generic_api_mailboxes():
    require_isolated()
    return records.count_rows(records.GENERIC_API_POOL)


def domain_mailbox_by_email(value):
    require_isolated()
    return records.get_row_by(records.DOMAIN_POOL, 'email', value)


def outlook_mailbox_by_email(value):
    require_isolated()
    return records.get_row_by(records.OUTLOOK_POOL, 'email', value)


def registration_batch_email_claim_by_claim_key(value):
    require_isolated()
    return records.get_row_by(records.REGISTRATION_BATCH_EMAIL_CLAIMS, 'claim_key', value)


def count_butler_claim_intents():
    require_isolated()
    return records.count_rows(records.EMAIL_BUTLER_CLAIM_INTENTS)


def count_butler_import_batches():
    require_isolated()
    return records.count_rows(records.EMAIL_BUTLER_IMPORT_BATCHES)
