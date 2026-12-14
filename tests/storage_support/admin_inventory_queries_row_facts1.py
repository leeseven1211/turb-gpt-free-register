"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def email_pool_exposes_usage_and_resource_metadata_without_account_token_insert_row_1(payload):
    require_isolated()
    return rs.insert_row(rs.OUTLOOK_POOL, payload)


def email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_2(payload):
    require_isolated()
    return rs.insert_row(rs.OUTLOOK_POOL, payload)


def email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_3(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_4(payload):
    require_isolated()
    return rs.insert_row(rs.OUTLOOK_POOL, payload)


def email_pool_bound_filter_follows_account_identity_in_any_pool_status_insert_row_5(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def email_pool_can_filter_replaced_mailboxes_insert_row_6(payload):
    require_isolated()
    return rs.insert_row(rs.OUTLOOK_POOL, payload)


def codex_list_shows_deactivated_account_over_token_expiry_insert_row_7(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def codex_list_exposes_and_filters_sub2api_id_from_account_metadata_patch_row_8(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.ACCOUNTS, value_1, value_2)


def codex_list_exposes_and_filters_sub2api_id_from_account_metadata_patch_row_9(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.ACCOUNTS, value_1, value_2)


def codex_list_treats_sub2api_link_as_exported_without_local_download_patch_row_10(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.ACCOUNTS, value_1, value_2)


def dashboard_codex_summary_counts_sub2api_link_as_exported_patch_row_11(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.ACCOUNTS, value_1, value_2)
