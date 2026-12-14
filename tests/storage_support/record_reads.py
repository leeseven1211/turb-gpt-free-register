"""固定身份和字段的独立记录读取，不接受 SQL 或会话参数。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated

_UNSET = object()


def all_codex_credentials():
    require_isolated()
    return records.list_rows(records.CODEX_CREDENTIALS)


def count_accounts():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def count_outlook_mailboxes():
    require_isolated()
    return records.count_rows(records.OUTLOOK_POOL)


def count_registration_jobs():
    require_isolated()
    return records.count_rows(records.JOBS)


def find_account_by_email(value, *, lower=_UNSET):
    require_isolated()
    if lower is _UNSET:
        return records.get_row_by(records.ACCOUNTS, 'email', value)
    return records.get_row_by(records.ACCOUNTS, 'email', value, lower=lower)


def find_codex_credential_by_filename(value, *, lower=_UNSET):
    require_isolated()
    if lower is _UNSET:
        return records.get_row_by(records.CODEX_CREDENTIALS, 'filename', value)
    return records.get_row_by(records.CODEX_CREDENTIALS, 'filename', value, lower=lower)


def find_outlook_mailbox_by_email(value, *, lower=_UNSET):
    require_isolated()
    if lower is _UNSET:
        return records.get_row_by(records.OUTLOOK_POOL, 'email', value)
    return records.get_row_by(records.OUTLOOK_POOL, 'email', value, lower=lower)
