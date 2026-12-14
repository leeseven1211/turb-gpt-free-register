"""固定身份和字段的独立记录读取，不接受 SQL 或会话参数。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated

_UNSET = object()


def all_codex_credentials():
    require_isolated()
    return records.list_rows(records.CODEX_CREDENTIALS)


def count_codex_credentials():
    require_isolated()
    return records.count_rows(records.CODEX_CREDENTIALS)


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


def remove_accounts(identities):
    require_isolated()
    return records.delete_rows(records.ACCOUNTS, identities)


def remove_codex_credentials(identities):
    require_isolated()
    return records.delete_rows(records.CODEX_CREDENTIALS, identities)

def callback_receipt_count():
    require_isolated()
    return records.count_rows(records.CODEX_CALLBACK_RECEIPTS)


def set_callback_receipt_timestamps(receipt_id):
    require_isolated()
    return records.patch_row(records.CODEX_CALLBACK_RECEIPTS, receipt_id, {
        "created_at": "2026-01-01T00:00:00", "updated_at": "2026-01-01T00:00:00",
    })


def codex_credentials_by_filename(filenames=None):
    require_isolated()
    if filenames is None:
        return records.list_rows(records.CODEX_CREDENTIALS, order_by="filename")
    return records.list_rows(records.CODEX_CREDENTIALS, where="filename=ANY(%s)",
                             params=(filenames,), order_by="filename")
