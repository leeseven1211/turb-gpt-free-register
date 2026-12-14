"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as record_store
from tests.storage_support.isolation import require_isolated


def setUp_init_1():
    require_isolated()
    return record_store.init()


def codex_save_merges_email_case_variant_for_same_account_list_rows_2(params):
    require_isolated()
    return record_store.list_rows(record_store.CODEX_CREDENTIALS, where="account_id = %s", params=params)
