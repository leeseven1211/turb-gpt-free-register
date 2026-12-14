"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def setUp_init_1():
    require_isolated()
    return rs.init()


def read_projection_and_predicates_are_mapped_without_extra_queries_list_rows_2(params):
    require_isolated()
    return rs.list_rows(
        rs.ACCOUNTS,
        where="lower(email) = lower(%s)",
        params=params,
        include_version=True,
        data_exclude=("large",),
        exclude_columns=("chatgpt_session",),
    )


def read_projection_and_predicates_are_mapped_without_extra_queries_get_row_by_3():
    require_isolated()
    return rs.get_row_by(rs.ACCOUNTS, "email", "synthetic@example.test", lower=True)


def read_projection_and_predicates_are_mapped_without_extra_queries_count_rows_4(params):
    require_isolated()
    return rs.count_rows(rs.ACCOUNTS, where="id = ANY(%s)", params=params)


def simple_writes_are_one_mapped_command_and_preserve_defaults_patch_row_5(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.ACCOUNTS, value_1, value_2, remove_data_keys=("remove",))


def simple_writes_are_one_mapped_command_and_preserve_defaults_delete_rows_6(value_1):
    require_isolated()
    return rs.delete_rows(rs.ACCOUNTS, value_1)


def batch_mutations_are_mapped_without_reading_each_row_patch_rows_where_returning_7(changes, params):
    require_isolated()
    return rs.patch_rows_where_returning(
        rs.ACCOUNTS, changes=changes, where="id = ANY(%s)", params=params, id_only=True
    )


def batch_mutations_are_mapped_without_reading_each_row_patch_rows_where_returning_8(changes, params):
    require_isolated()
    return rs.patch_rows_where_returning(rs.ACCOUNTS, changes=changes, where="id = %s", params=params)


def batch_mutations_are_mapped_without_reading_each_row_delete_rows_where_returning_9(params):
    require_isolated()
    return rs.delete_rows_where_returning(rs.ACCOUNTS, where="id = ANY(%s)", params=params)


def batch_mutations_are_mapped_without_reading_each_row_patch_rows_where_10(changes, params):
    require_isolated()
    return rs.patch_rows_where(rs.ACCOUNTS, changes=changes, where="id = ANY(%s)", params=params)


def batch_mutations_are_mapped_without_reading_each_row_claim_row_11(value_1, changes, guard_params):
    require_isolated()
    return rs.claim_row(rs.ACCOUNTS, value_1, changes=changes, guard="data->>'note' = %s", guard_params=guard_params)


def trusted_predicates_preserve_percent_casts_and_literal_colons_list_rows_12(params):
    require_isolated()
    return rs.list_rows(
        rs.ACCOUNTS,
        where="email LIKE 'literal%%'::text AND data->>'url' = 'scheme:literal' AND id = %s::bigint",
        params=params,
    )


def json_text_in_promoted_column_keeps_database_json_semantics_get_row_by_13():
    require_isolated()
    return rs.get_row_by(rs.ACCOUNTS, "chatgpt_session", '{"synthetic": {"value": 1}}')


def json_text_in_promoted_column_keeps_database_json_semantics_count_rows_14():
    require_isolated()
    return rs.count_rows(rs.ACCOUNTS, where="chatgpt_session IS NULL")


def json_text_in_promoted_column_keeps_database_json_semantics_count_rows_15():
    require_isolated()
    return rs.count_rows(rs.ACCOUNTS, where="chatgpt_session IS NULL")


def json_text_in_promoted_column_keeps_database_json_semantics_count_rows_16():
    require_isolated()
    return rs.count_rows(rs.ACCOUNTS, where="chatgpt_session = 'null'::jsonb")


def guard_or_does_not_claim_a_different_row_claim_row_17(value_1, changes, guard_params):
    require_isolated()
    return rs.claim_row(
        rs.ACCOUNTS,
        value_1,
        changes=changes,
        guard="data->>'note' = %s OR data->>'note' = %s",
        guard_params=guard_params,
    )


def boolean_inputs_keep_database_casting_and_error_types_get_row_by_18():
    require_isolated()
    return rs.get_row_by(rs.ACCOUNTS, "archived", "false")


def xmin_guard_preserves_stale_snapshot_rejection_in_one_command_patch_row_if_version_19(value_1, value_2, value_3):
    require_isolated()
    return rs.patch_row_if_version(rs.ACCOUNTS, value_1, value_2, value_3)


def xmin_guard_preserves_stale_snapshot_rejection_in_one_command_patch_row_if_version_20(value_1, value_2):
    require_isolated()
    return rs.patch_row_if_version(rs.ACCOUNTS, value_1, value_2, None)


def xmin_guard_preserves_stale_snapshot_rejection_in_one_command_patch_row_if_version_21(value_1, value_2, value_3):
    require_isolated()
    return rs.patch_row_if_version(rs.ACCOUNTS, value_1, value_2, value_3)
