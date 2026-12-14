"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS
from tests.storage_support.isolation import require_isolated


def setUp_init_1():
    require_isolated()
    return rs.init()


def promoted_and_jsonb_fields_round_trip_as_one_flat_dict_insert_row_2(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def promoted_and_jsonb_fields_round_trip_as_one_flat_dict_get_row_3(value_1):
    require_isolated()
    return rs.get_row(ACCOUNTS, value_1)


def sparse_field_is_not_materialised_as_column_insert_row_4(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def derived_column_tracks_account_status_insert_row_5(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def derived_column_tracks_account_status_patch_row_6(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def derived_column_tracks_account_status_patch_row_7(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def derived_column_tracks_account_status_count_rows_8():
    require_isolated()
    return rs.count_rows(ACCOUNTS, where="deactivated")


def derived_column_tracks_account_status_count_rows_9():
    require_isolated()
    return rs.count_rows(ACCOUNTS, where="deactivated")


def derived_column_tracks_account_status_count_rows_10():
    require_isolated()
    return rs.count_rows(ACCOUNTS, where="deactivated")


def generated_account_facets_follow_json_updates_insert_row_11(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def generated_account_facets_follow_json_updates_patch_row_12(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def new_process_reuses_completed_migration_without_schema_lock_init_13():
    require_isolated()
    return rs.init()


def new_process_reuses_completed_migration_without_schema_lock_init_14():
    require_isolated()
    return rs.init()


def migration_failure_leaves_no_completed_version_init_15():
    require_isolated()
    return rs.init()


def migration_failure_leaves_no_completed_version_init_16():
    require_isolated()
    return rs.init()


def second_initializer_rechecks_version_after_waiting_for_schema_lock_init_17():
    require_isolated()
    return rs.init()


def second_initializer_rechecks_version_after_waiting_for_schema_lock_init_18():
    require_isolated()
    return rs.init()


def v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_init_19():
    require_isolated()
    return rs.init()


def v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_init_20():
    require_isolated()
    return rs.init()


def v3_backfill_failure_rolls_back_projection_and_keeps_older_versions_init_21():
    require_isolated()
    return rs.init()


def registration_jobs_have_normalized_email_index_init_22():
    require_isolated()
    return rs.init()


def v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_init_23():
    require_isolated()
    return rs.init()


def v4_upgrades_existing_v3_tables_with_ui_query_columns_and_region_index_init_24():
    require_isolated()
    return rs.init()


def v5_upgrades_existing_v4_tables_with_job_attempt_index_init_25():
    require_isolated()
    return rs.init()


def v5_upgrades_existing_v4_tables_with_job_attempt_index_init_26():
    require_isolated()
    return rs.init()


def v6_upgrades_existing_v5_tables_with_created_date_snapshot_presence_and_cover_indexes_init_27():
    require_isolated()
    return rs.init()


def v6_upgrades_existing_v5_tables_with_created_date_snapshot_presence_and_cover_indexes_init_28():
    require_isolated()
    return rs.init()


def setUp_init_29():
    require_isolated()
    return rs.init()


def setUp_insert_row_30(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def patch_touches_only_named_fields_patch_row_31(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def patch_touches_only_named_fields_get_row_32(value_1):
    require_isolated()
    return rs.get_row(ACCOUNTS, value_1)


def patch_returning_ids_only_preserves_guard_without_merging_sparse_data_insert_row_33(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def patch_returning_ids_only_preserves_guard_without_merging_sparse_data_get_row_34(value_1):
    require_isolated()
    return rs.get_row(ACCOUNTS, value_1)


def patch_returning_ids_only_preserves_guard_without_merging_sparse_data_get_row_35(value_1):
    require_isolated()
    return rs.get_row(ACCOUNTS, value_1)


def patch_returning_ids_only_preserves_guard_without_merging_sparse_data_patch_rows_where_returning_36(changes, params):
    require_isolated()
    return rs.patch_rows_where_returning(
        ACCOUNTS,
        changes=changes,
        where="id=ANY(%s) AND COALESCE(plan_check_status, '') <> %s",
        params=params,
        id_only=True,
    )


def patch_returning_defaults_to_full_merged_business_rows_patch_rows_where_returning_37(changes, params):
    require_isolated()
    return rs.patch_rows_where_returning(ACCOUNTS, changes=changes, where="id = %s", params=params)


def patch_returning_borrowed_connection_rolls_back_in_both_modes_get_row_38(value_1):
    require_isolated()
    return rs.get_row(ACCOUNTS, value_1)


def concurrent_patches_of_distinct_fields_both_survive_get_row_39(value_1):
    require_isolated()
    return rs.get_row(ACCOUNTS, value_1)


def concurrent_patches_of_distinct_fields_both_survive_patch_row_40(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)
