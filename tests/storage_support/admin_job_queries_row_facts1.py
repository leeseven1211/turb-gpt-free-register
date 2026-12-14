"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def job_batch_view_skips_table_and_facets_but_counts_global_active_jobs_insert_row_1(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_table_view_projects_narrow_data_without_losing_retry_step_states_insert_row_2(payload):
    require_isolated()
    return rs.insert_row(rs.ACCOUNTS, payload)


def job_table_view_projects_narrow_data_without_losing_retry_step_states_insert_row_3(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_table_aggregates_status_and_email_source_from_same_candidates_insert_row_4(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_batch_summary_uses_latest_retry_even_when_older_slot_is_active_insert_row_5(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_batch_summary_uses_latest_retry_even_when_older_slot_is_active_insert_row_6(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_batch_candidates_preserve_legacy_root_batch_rules_and_order_insert_row_7(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_batch_catalog_limits_effective_batches_before_slot_counts_insert_row_8(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_batch_catalog_limits_effective_batches_before_slot_counts_insert_row_9(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_batch_catalog_limits_effective_batches_before_slot_counts_insert_row_10(payload):
    require_isolated()
    return rs.insert_row(rs.JOBS, payload)


def job_batch_view_returns_empty_for_missing_or_empty_batch_list_rows_11():
    require_isolated()
    return rs.list_rows(rs.JOBS)


def remove_all_batch_jobs(identities):
    require_isolated()
    return rs.delete_rows(rs.JOBS, identities)
