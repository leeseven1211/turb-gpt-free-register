"""固定身份的合成记录夹具，保留历史实现与动态替换点。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated

_UNSET = object()


def create_account(payload):
    require_isolated()
    return records.insert_row(records.ACCOUNTS, payload)


def create_butler_claim_intent(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_BUTLER_CLAIM_INTENTS, payload)


def create_butler_mailbox(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_BUTLER_POOL, payload)


def create_codex_credential(payload):
    require_isolated()
    return records.insert_row(records.CODEX_CREDENTIALS, payload)


def create_domain_mailbox(payload):
    require_isolated()
    return records.insert_row(records.DOMAIN_POOL, payload)


def create_email_address_allocation(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_ADDRESS_ALLOCATIONS, payload)


def create_email_inbox_profile(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_INBOX_PROFILES, payload)


def create_email_otp_request(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_OTP_REQUESTS, payload)


def create_email_service_sync(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_SERVICE_SYNC, payload)


def create_email_usage_report(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_USAGE_REPORTS, payload)


def create_generic_api_mailbox(payload):
    require_isolated()
    return records.insert_row(records.GENERIC_API_POOL, payload)


def create_icloud_mailbox(payload):
    require_isolated()
    return records.insert_row(records.ICLOUD_HIDE_POOL, payload)


def create_local_email_claim(payload):
    require_isolated()
    return records.insert_row(records.LOCAL_EMAIL_CLAIMS, payload)


def create_outlook_mailbox(payload):
    require_isolated()
    return records.insert_row(records.OUTLOOK_POOL, payload)


def create_registration_batch_email_claim(payload):
    require_isolated()
    return records.insert_row(records.REGISTRATION_BATCH_EMAIL_CLAIMS, payload)


def create_registration_job(payload):
    require_isolated()
    return records.insert_row(records.JOBS, payload)


def seed_accounts(payloads):
    require_isolated()
    records.reset_ready()
    records.init()
    return [records.insert_row(records.ACCOUNTS, dict(payload)) for payload in payloads]


def seed_codex_credentials(payloads):
    require_isolated()
    records.reset_ready()
    records.init()
    return [records.insert_row(records.CODEX_CREDENTIALS, dict(payload)) for payload in payloads]


def seed_icloud_mailboxes(payloads):
    require_isolated()
    records.reset_ready()
    records.init()
    return [records.insert_row(records.ICLOUD_HIDE_POOL, dict(payload)) for payload in payloads]


def snapshot_account(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.ACCOUNTS, row_id)
    return records.get_row(records.ACCOUNTS, row_id, include_version=include_version)


def snapshot_butler_mailbox(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.EMAIL_BUTLER_POOL, row_id)
    return records.get_row(records.EMAIL_BUTLER_POOL, row_id, include_version=include_version)


def snapshot_codex_credential(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.CODEX_CREDENTIALS, row_id)
    return records.get_row(records.CODEX_CREDENTIALS, row_id, include_version=include_version)


def snapshot_email_address_allocation(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.EMAIL_ADDRESS_ALLOCATIONS, row_id)
    return records.get_row(records.EMAIL_ADDRESS_ALLOCATIONS, row_id, include_version=include_version)


def snapshot_email_inbox_profile(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.EMAIL_INBOX_PROFILES, row_id)
    return records.get_row(records.EMAIL_INBOX_PROFILES, row_id, include_version=include_version)


def snapshot_email_service_sync(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.EMAIL_SERVICE_SYNC, row_id)
    return records.get_row(records.EMAIL_SERVICE_SYNC, row_id, include_version=include_version)


def snapshot_email_usage_report(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.EMAIL_USAGE_REPORTS, row_id)
    return records.get_row(records.EMAIL_USAGE_REPORTS, row_id, include_version=include_version)


def snapshot_generic_api_mailbox(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.GENERIC_API_POOL, row_id)
    return records.get_row(records.GENERIC_API_POOL, row_id, include_version=include_version)


def snapshot_icloud_mailbox(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.ICLOUD_HIDE_POOL, row_id)
    return records.get_row(records.ICLOUD_HIDE_POOL, row_id, include_version=include_version)


def snapshot_local_email_claim(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.LOCAL_EMAIL_CLAIMS, row_id)
    return records.get_row(records.LOCAL_EMAIL_CLAIMS, row_id, include_version=include_version)


def snapshot_outlook_mailbox(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.OUTLOOK_POOL, row_id)
    return records.get_row(records.OUTLOOK_POOL, row_id, include_version=include_version)


def snapshot_registration_job(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.JOBS, row_id)
    return records.get_row(records.JOBS, row_id, include_version=include_version)


def update_account(row_id, changes):
    require_isolated()
    return records.patch_row(records.ACCOUNTS, row_id, changes)


def update_butler_claim_intent(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_BUTLER_CLAIM_INTENTS, row_id, changes)


def update_butler_mailbox(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_BUTLER_POOL, row_id, changes)


def update_codex_credential(row_id, changes):
    require_isolated()
    return records.patch_row(records.CODEX_CREDENTIALS, row_id, changes)


def update_email_otp_request(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_OTP_REQUESTS, row_id, changes)


def update_email_service_sync(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_SERVICE_SYNC, row_id, changes)


def update_email_usage_report(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_USAGE_REPORTS, row_id, changes)


def update_generic_api_mailbox(row_id, changes):
    require_isolated()
    return records.patch_row(records.GENERIC_API_POOL, row_id, changes)


def update_icloud_mailbox(row_id, changes):
    require_isolated()
    return records.patch_row(records.ICLOUD_HIDE_POOL, row_id, changes)


def update_outlook_mailbox(row_id, changes):
    require_isolated()
    return records.patch_row(records.OUTLOOK_POOL, row_id, changes)


def update_registration_job(row_id, changes):
    require_isolated()
    return records.patch_row(records.JOBS, row_id, changes)
