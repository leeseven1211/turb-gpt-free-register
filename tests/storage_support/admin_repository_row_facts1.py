"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def status_poll_preserves_separate_local_and_remote_password_facts_insert_row_1(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_query_matches_registration_driver_and_safe_display_fields_insert_row_2(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_query_matches_registration_driver_and_safe_display_fields_insert_row_3(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_query_matches_registration_driver_and_safe_display_fields_insert_row_4(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_query_matches_registration_driver_and_safe_display_fields_insert_row_5(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_query_matches_registration_driver_and_safe_display_fields_insert_row_6(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_query_matches_registration_driver_and_safe_display_fields_insert_row_7(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_query_matches_registration_driver_and_safe_display_fields_insert_row_8(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_registration_driver_projects_metadata_then_latest_registration_job_insert_row_9(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def account_registration_driver_projects_metadata_then_latest_registration_job_insert_row_10(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_registration_driver_projects_metadata_then_latest_registration_job_insert_row_11(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def account_query_does_not_scan_arbitrary_json_or_credentials_insert_row_12(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)
