"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def new_schema_creates_nonunique_expression_index_and_analyzes_once_init_1():
    require_isolated()
    return rs.init()


def setUp_init_2():
    require_isolated()
    return rs.init()


def legacy_rows_are_preserved_and_expression_statistics_are_created_init_3():
    require_isolated()
    return rs.init()


def reinitialization_keeps_oid_and_does_not_reanalyze_init_4():
    require_isolated()
    return rs.init()


def reinitialization_keeps_oid_and_does_not_reanalyze_init_5():
    require_isolated()
    return rs.init()


def correct_precreated_index_is_reused_without_analyze_init_6():
    require_isolated()
    return rs.init()


def normalized_duplicates_and_nullable_legacy_emails_remain_insertable_init_7():
    require_isolated()
    return rs.init()


def same_named_wrong_index_is_rejected_without_replacement_init_8():
    require_isolated()
    return rs.init()


def same_named_unique_index_is_rejected_without_replacement_init_9():
    require_isolated()
    return rs.init()


def same_named_invalid_nonunique_index_is_rejected_without_replacement_init_10():
    require_isolated()
    return rs.init()
