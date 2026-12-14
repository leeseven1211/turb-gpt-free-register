"""Butler 人工导入及历史绑定的固定记录准备与查询。"""
from core.storage import records
from tests.storage_support.isolation import require_isolated


def import_items(batch_id):
    require_isolated()
    return records.list_rows(records.EMAIL_BUTLER_IMPORT_ITEMS,
                             where='batch_id=%s', params=(batch_id,), order_by='position ASC')


def update_import_item(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_BUTLER_IMPORT_ITEMS, row_id, changes)


def update_import_batch(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_BUTLER_IMPORT_BATCHES, row_id, changes)


def update_import_preview(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_BUTLER_IMPORT_PREVIEWS, row_id, changes)


def update_lease_binding(row_id, changes):
    require_isolated()
    return records.patch_row(records.EMAIL_BUTLER_LEASE_BINDINGS, row_id, changes)


def create_generation_request(payload):
    require_isolated()
    return records.insert_row(records.EMAIL_ADDRESS_GENERATION_REQUESTS, payload)


def usage_reports_for_address(address):
    require_isolated()
    return records.list_rows(records.EMAIL_USAGE_REPORTS, where='address_norm = %s', params=(address,))


def otp_receipts_for_message(message_key):
    require_isolated()
    return records.list_rows(records.EMAIL_OTP_REQUESTS,
                             where='candidate_message_key = %s', params=(message_key,))


def registration_claims_for_batch(batch_id):
    require_isolated()
    return records.list_rows(records.REGISTRATION_BATCH_EMAIL_CLAIMS,
                             where='"batch_id" = %s', params=(batch_id,))


def generation_requests():
    require_isolated()
    return records.list_rows(records.EMAIL_ADDRESS_GENERATION_REQUESTS)


def delete_generation_requests(row_ids):
    require_isolated()
    return records.delete_rows(records.EMAIL_ADDRESS_GENERATION_REQUESTS, row_ids)


def import_batch(batch_id):
    require_isolated()
    return records.get_row_by(records.EMAIL_BUTLER_IMPORT_BATCHES, 'batch_id', batch_id)


def import_preview(preview_token):
    require_isolated()
    return records.get_row_by(records.EMAIL_BUTLER_IMPORT_PREVIEWS, 'preview_token', preview_token)
