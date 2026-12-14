"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records
from tests.storage_support.isolation import require_isolated


def imports_valid_material_into_public_account_and_encrypted_private_row_get_row_by_1():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "one@example.test", lower=True)


def _legacy_account_get_row_by_2():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "legacy@example.test")


def imported_account_without_token_supports_note_archive_and_restore_get_row_by_3(value_2):
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", value_2)


def duplicate_archived_and_same_batch_rows_keep_line_numbers_count_rows_4():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def invalid_rows_do_not_stop_later_rows_get_row_by_5():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "broken@example.test", lower=True)


def invalid_rows_do_not_stop_later_rows_count_rows_6():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def empty_lines_keep_original_line_numbers_and_password_whitespace_get_row_by_7():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "space@example.test", lower=True)


def non_email_and_extra_fields_do_not_block_later_valid_same_email_count_rows_8():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def unicode_duplicate_after_commit_preserves_materials_and_imports_later_rows_get_row_by_9(value_2):
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", value_2)


def unicode_database_case_variants_share_duplicate_and_concurrent_lock_scope_count_rows_10():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def duplicate_preserves_existing_credentials_and_plus_addresses_stay_distinct_count_rows_11():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def unicode_import_preserves_existing_allocation_invalid_fact_get_row_by_12():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "İ@example.test")


def missing_code_url_imports_account_and_records_email_invalid_fact_get_row_by_13():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "missing-url@example.test", lower=True)


def read_import_materials_is_bound_to_account_id_and_returns_empty_optional_url_get_row_by_14():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "bound@example.test", lower=True)


def decryption_failure_returns_stable_storage_error_without_material_get_row_by_15():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "error@example.test", lower=True)


def existing_email_invalid_fact_is_inherited_without_leaking_reason_in_receipt_get_row_by_16():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "known-invalid@example.test", lower=True)


def encryption_failure_rolls_back_all_accounts_and_private_materials_count_rows_17():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def two_reverse_order_import_transactions_both_commit_count_rows_18():
    require_isolated()
    return records.count_rows(records.ACCOUNTS)


def corrupt_private_payload_returns_stable_error_get_row_by_19():
    require_isolated()
    return records.get_row_by(records.ACCOUNTS, "email", "corrupt@example.test", lower=True)
