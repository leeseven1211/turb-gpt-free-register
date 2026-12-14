"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records
from tests.storage_support.isolation import require_isolated


def setUp_init_1():
    require_isolated()
    return records.init()


def workspace_members_do_not_overwrite_each_other_for_known_plan_sources_list_rows_2(params):
    require_isolated()
    return records.list_rows(records.CODEX_CREDENTIALS, where="account_id = %s", params=params)


def personal_account_reauthorization_keeps_existing_rename_identity_list_rows_3(params):
    require_isolated()
    return records.list_rows(records.CODEX_CREDENTIALS, where="account_id = %s", params=params)
