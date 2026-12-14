"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from core.storage.records import ACCOUNTS, JOBS, OUTLOOK_POOL
from tests.storage_support.isolation import require_isolated


def setUp_init_1():
    require_isolated()
    return rs.init()


def account_and_mailbox_are_committed_together_insert_row_2(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)


def account_and_mailbox_are_committed_together_get_row_by_3():
    require_isolated()
    return rs.get_row_by(OUTLOOK_POOL, "email", "pair@example.test")


def mailbox_is_not_left_available_after_account_exists_insert_row_4(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)


def mailbox_is_not_left_available_after_account_exists_get_row_by_5():
    require_isolated()
    return rs.get_row_by(OUTLOOK_POOL, "email", "atomic@example.test")


def setUp_init_6():
    require_isolated()
    return rs.init()


def setUp_insert_row_7(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def stale_queue_entry_is_reclaimable_patch_row_8(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def unparseable_timestamp_does_not_wedge_the_account_patch_row_9(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def deactivated_account_is_not_claimable_for_live_check_patch_row_10(value_1, value_2):
    require_isolated()
    return rs.patch_row(ACCOUNTS, value_1, value_2)


def setUp_init_11():
    require_isolated()
    return rs.init()


def setUp_insert_row_12(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def legacy_promotion_json_is_backfilled_into_indexed_columns_insert_row_13(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def legacy_promotion_json_is_backfilled_into_indexed_columns_init_14():
    require_isolated()
    return rs.init()


def legacy_promotion_json_is_backfilled_into_indexed_columns_init_15():
    require_isolated()
    return rs.init()


def setUp_init_16():
    require_isolated()
    return rs.init()


def setUp_init_17():
    require_isolated()
    return rs.init()


def setUp_insert_row_18(payload):
    require_isolated()
    return rs.insert_row(JOBS, payload)


def setUp_insert_row_19(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def recovery_preserves_every_row_count_rows_20():
    require_isolated()
    return rs.count_rows(JOBS)


def recovery_preserves_every_row_count_rows_21():
    require_isolated()
    return rs.count_rows(ACCOUNTS)


def recovery_preserves_every_row_count_rows_22():
    require_isolated()
    return rs.count_rows(JOBS)


def recovery_preserves_every_row_count_rows_23():
    require_isolated()
    return rs.count_rows(ACCOUNTS)


def repeated_recovery_is_stable_count_rows_24():
    require_isolated()
    return rs.count_rows(JOBS)


def repeated_recovery_is_stable_count_rows_25():
    require_isolated()
    return rs.count_rows(ACCOUNTS)


def setUp_init_26():
    require_isolated()
    return rs.init()


def setUp_insert_row_27(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def setUp_insert_row_28(payload):
    require_isolated()
    return rs.insert_row(OUTLOOK_POOL, payload)


def secret_lands_on_both_account_and_mailbox_get_row_by_29():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")


def secret_lands_on_both_account_and_mailbox_get_row_by_30():
    require_isolated()
    return rs.get_row_by(OUTLOOK_POOL, "email", "totp@example.test")


def missing_mailbox_still_updates_the_account_insert_row_31(payload):
    require_isolated()
    return rs.insert_row(ACCOUNTS, payload)


def missing_mailbox_still_updates_the_account_get_row_by_32():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "lonely@example.test")


def setup_pending_flag_round_trips_through_extra_json_get_row_by_33():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")


def setup_pending_flag_round_trips_through_extra_json_get_row_by_34():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")


def successful_twofa_checkpoint_clears_previous_pending_flag_get_row_by_35():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")


def replacement_secret_stays_pending_until_activation_get_row_by_36():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")


def replacement_secret_stays_pending_until_activation_get_row_by_37():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")


def replacement_secret_stays_pending_until_activation_get_row_by_38():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")


def replacement_secret_stays_pending_until_activation_get_row_by_39():
    require_isolated()
    return rs.get_row_by(ACCOUNTS, "email", "totp@example.test")
