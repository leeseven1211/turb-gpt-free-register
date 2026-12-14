"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def combined_account_search_uses_historical_method_and_country_insert_row_1(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def combined_account_search_uses_historical_method_and_country_insert_row_2(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_method_search_uses_latest_registration_attempt_insert_row_3(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_method_search_uses_latest_registration_attempt_insert_row_4(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_method_search_uses_latest_registration_attempt_insert_row_5(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_search_reuses_full_scope_for_total_and_facets_on_empty_page_insert_row_6(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def combined_account_search_keeps_pagination_archive_and_column_filters_insert_row_7(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def combined_account_search_keeps_pagination_archive_and_column_filters_insert_row_8(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def scoped_account_search_preserves_literal_text_and_field_boundaries_insert_row_9(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def scoped_account_search_preserves_literal_text_and_field_boundaries_insert_row_10(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def registration_query_uses_latest_registration_attempt_driver_insert_row_11(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def registration_query_uses_latest_registration_attempt_driver_insert_row_12(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def registration_query_uses_latest_registration_attempt_driver_insert_row_13(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_list_does_not_return_full_chatgpt_session_insert_row_14(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def compact_status_bounds_payload_and_clears_removed_state_patch_row_15(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.ACCOUNTS, value_1, value_2)


def compact_status_bounds_payload_and_clears_removed_state_insert_row_16(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_promotions_are_returned_by_list_and_status_projection_insert_row_17(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def status_projection_keeps_explicitly_empty_promotions_insert_row_18(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def accounts_can_filter_and_report_account_status_insert_row_19(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)
