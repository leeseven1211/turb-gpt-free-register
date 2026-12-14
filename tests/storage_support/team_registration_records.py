"""固定身份的合成记录夹具，保留历史实现与动态替换点。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated

_UNSET = object()


def create_account(payload):
    require_isolated()
    return records.insert_row(records.ACCOUNTS, payload)


def create_generic_api_mailbox(payload):
    require_isolated()
    return records.insert_row(records.GENERIC_API_POOL, payload)


def create_icloud_mailbox(payload):
    require_isolated()
    return records.insert_row(records.ICLOUD_HIDE_POOL, payload)


def create_outlook_mailbox(payload):
    require_isolated()
    return records.insert_row(records.OUTLOOK_POOL, payload)


def create_registration_job(payload):
    require_isolated()
    return records.insert_row(records.JOBS, payload)


def seed_accounts(payloads):
    require_isolated()
    records.reset_ready()
    records.init()
    return [records.insert_row(records.ACCOUNTS, dict(payload)) for payload in payloads]


def snapshot_account(row_id, *, include_version=_UNSET):
    require_isolated()
    if include_version is _UNSET:
        return records.get_row(records.ACCOUNTS, row_id)
    return records.get_row(records.ACCOUNTS, row_id, include_version=include_version)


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


def update_registration_job(row_id, changes):
    require_isolated()
    return records.patch_row(records.JOBS, row_id, changes)
