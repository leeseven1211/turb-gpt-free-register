"""固定记录操作及谓词；测试继续持有断言、线程与替身作用域。"""

from core.storage import records as rs
from core.storage.records import OUTLOOK_POOL
from tests.storage_support.isolation import require_isolated


def history_table_without_identity_sequence_does_not_block_init_init_81():
    require_isolated()
    return rs.init()


def history_table_without_identity_sequence_does_not_block_init_get_row_82(value_1):
    require_isolated()
    return rs.get_row(OUTLOOK_POOL, value_1)
