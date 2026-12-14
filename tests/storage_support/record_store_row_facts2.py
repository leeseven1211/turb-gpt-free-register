"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS, GENERIC_API_POOL, JOBS, OUTLOOK_POOL
from tests.storage_support.isolation import require_isolated


def setUp_init_41():
    require_isolated()
    return rs.init()


def setUp_insert_row_42(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def _claim_claim_row_43(value_1, changes):
    require_isolated()
    return rs.claim_row(
        ACCOUNTS,
        value_1,
        changes=changes,
        guard="deactivated = FALSE AND COALESCE(live_check_status,'') NOT IN ('queued','running')",
    )


def claim_is_released_when_status_cleared_patch_row_44(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def deactivated_account_cannot_be_claimed_patch_row_45(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def setUp_init_46():
    require_isolated()
    return rs.init()


def account_and_pool_commit_together_get_row_by_47():
    require_isolated()
    return rs.get_row_by(OUTLOOK_POOL, "email", "tx@example.test")


def account_and_pool_commit_together_get_row_by_48():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "tx@example.test")


def failure_rolls_back_both_tables_get_row_by_49():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "rollback@example.test")


def failure_rolls_back_both_tables_get_row_by_50():
    require_isolated()
    return rs.get_row_by(OUTLOOK_POOL, "email", "rollback@example.test")


def setUp_init_51():
    require_isolated()
    return rs.init()


def setUp_insert_row_52(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def archived_filter_and_default_ordering_list_rows_53(params):
    require_isolated()
    return rs.list_rows(ACCOUNTS, where="archived = %s", params=params)


def lookup_by_email_is_case_insensitive_get_row_by_54():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "Q1@EXAMPLE.TEST", lower=True)


def jsonb_substring_search_covers_sparse_fields_insert_row_55(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def jsonb_substring_search_covers_sparse_fields_list_rows_56(params):
    require_isolated()
    return rs.list_rows(ACCOUNTS, where="data::text ILIKE %s", params=params)


def sync_identity_keeps_migrated_ids_insert_row_57(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def sync_identity_keeps_migrated_ids_sync_identity_58():
    require_isolated()
    return rs.sync_identity(JOBS)


def sync_identity_keeps_migrated_ids_insert_row_59(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def init_repairs_identity_sequences_after_explicit_import_ids_insert_row_60(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)


def init_repairs_identity_sequences_after_explicit_import_ids_init_61():
    require_isolated()
    return rs.init()


def init_repairs_identity_sequences_after_explicit_import_ids_insert_row_62(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)


def pools_are_separate_tables_insert_row_63(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)


def pools_are_separate_tables_insert_row_64(payload):
    require_isolated()
    return rs.insert_row(GENERIC_API_POOL, payload)


def pools_are_separate_tables_get_row_by_65():
    require_isolated()
    return rs.get_row_by(OUTLOOK_POOL, "email", "same@example.test")


def pools_are_separate_tables_get_row_by_66():
    require_isolated()
    return rs.get_row_by(GENERIC_API_POOL, "email", "same@example.test")


def repeated_init_does_not_consume_synchronized_identity_init_67():
    require_isolated()
    return rs.init()


def repeated_init_does_not_consume_synchronized_identity_insert_row_68(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def repeated_init_does_not_consume_synchronized_identity_init_69():
    require_isolated()
    return rs.init()


def repeated_init_does_not_consume_synchronized_identity_init_70():
    require_isolated()
    return rs.init()


def repeated_init_does_not_consume_synchronized_identity_insert_row_71(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def empty_identity_table_starts_at_one_init_72():
    require_isolated()
    return rs.init()


def empty_identity_table_starts_at_one_insert_row_73(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)


def explicit_import_id_is_repaired_without_a_startup_gap_init_74():
    require_isolated()
    return rs.init()


def explicit_import_id_is_repaired_without_a_startup_gap_insert_row_75(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def explicit_import_id_is_repaired_without_a_startup_gap_init_76():
    require_isolated()
    return rs.init()


def explicit_import_id_is_repaired_without_a_startup_gap_init_77():
    require_isolated()
    return rs.init()


def explicit_import_id_is_repaired_without_a_startup_gap_insert_row_78(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def history_table_without_identity_sequence_does_not_block_init_init_79():
    require_isolated()
    return rs.init()


def history_table_without_identity_sequence_does_not_block_init_insert_row_80(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)
