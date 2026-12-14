"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from tests.storage_support.isolation import require_isolated


def revision_changes_when_state_changes_inside_same_second_patch_row_1(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.ACCOUNTS, value_1, value_2)


def revision_changes_when_state_changes_inside_same_second_patch_row_2(value_1, value_2):
    require_isolated()
    return rs.patch_row(rs.JOBS, value_1, value_2)


def dashboard_skips_email_status_sql_only_when_requested_count_rows_3(params):
    require_isolated()
    return rs.count_rows(rs.OUTLOOK_POOL, where="status=%s", params=params)
